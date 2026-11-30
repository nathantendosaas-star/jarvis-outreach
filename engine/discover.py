"""OpenStreetMap discovery. This module does no LLM work and never logs lead data."""
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
from difflib import SequenceMatcher
from math import asin, cos, radians, sin, sqrt
from typing import Any

import httpx
import phonenumbers
from phonenumbers import PhoneNumberType
import yaml


KAMPALA_BBOX = (0.0, 32.40, 0.55, 32.85)  # south, west, north, east
CACHE_TTL = timedelta(days=7)
CLOSED_KEYS = ("disused", "abandoned", "was:")
SOCIAL_KEYS = ("facebook", "contact:facebook", "instagram", "contact:instagram")


@dataclass(frozen=True)
class NicheMatch:
    name: str
    queries: list[dict[str, Any]]
    low_tag_confidence: bool


@dataclass(frozen=True)
class Candidate:
    lead_id: str
    name: str
    area: str
    phone: str | None
    phone_type: str | None
    wa_possible: bool
    website: str | None
    social: str | None
    osm_id: str
    osm_last_edit: str | None
    source: str
    latitude: float | None
    longitude: float | None
    priority: int

    def sheet_row(self, run_id: str) -> list[str]:
        return [
            run_id, self.lead_id, self.name, self.area, self.phone or "", self.website or "",
            self.social or "", self.osm_id, self.osm_last_edit or "", self.source,
        ]


def load_niches(path: Path | None = None) -> dict[str, Any]:
    source = path or Path(__file__).with_name("niches.yaml")
    return yaml.safe_load(source.read_text(encoding="utf-8"))


def resolve_niche(niche: str, mapping: dict[str, Any] | None = None) -> NicheMatch:
    mapping = mapping or load_niches()
    normalized = re.sub(r"[^\w]+", " ", niche.casefold()).strip()
    for name, definition in mapping.items():
        aliases = [name, *definition.get("aliases", [])]
        for alias in aliases:
            normalized_alias = re.sub(r"[^\w]+", " ", alias.casefold()).strip()
            if normalized_alias and re.search(
                rf"(?<!\w){re.escape(normalized_alias)}(?!\w)", normalized
            ):
                return NicheMatch(name=name, queries=definition["queries"], low_tag_confidence=False)
    words = [re.escape(word) for word in re.findall(r"[\w'-]+", niche) if len(word) > 1]
    if not words:
        raise ValueError("niche must include at least one searchable word")
    return NicheMatch(name=niche, queries=[{"key": "name", "regex": "|".join(words)}], low_tag_confidence=True)


def build_overpass_query(niche: NicheMatch, bbox: tuple[float, float, float, float]) -> str:
    south, west, north, east = bbox
    clauses: list[str] = []
    for query in niche.queries:
        key = query["key"]
        if "regex" in query:
            clauses.append(f'nwr["{key}"~"{query["regex"]}",i]({south},{west},{north},{east});')
        else:
            for value in query["values"]:
                selector = f'["{key}"]' if value == "*" else f'["{key}"="{value}"]'
                clauses.append(f"nwr{selector}({south},{west},{north},{east});")
    return "[out:json][timeout:60];(\n" + "\n".join(clauses) + "\n);out center tags;"


def normalize_phone(value: str | None) -> tuple[str | None, str | None, bool]:
    if not value:
        return None, None, False
    first = re.split(r"[;,/]", value)[0].strip()
    try:
        parsed = phonenumbers.parse(first, "UG")
    except phonenumbers.NumberParseException:
        return None, None, False
    if not phonenumbers.is_possible_number(parsed) or not phonenumbers.is_valid_number(parsed):
        return None, None, False
    kind = phonenumbers.number_type(parsed)
    mobile = kind in {PhoneNumberType.MOBILE, PhoneNumberType.FIXED_LINE_OR_MOBILE}
    phone_type = "mobile" if mobile else "landline" if kind == PhoneNumberType.FIXED_LINE else "other"
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164), phone_type, mobile


def element_coordinates(element: dict[str, Any]) -> tuple[float | None, float | None]:
    if "lat" in element and "lon" in element:
        return float(element["lat"]), float(element["lon"])
    center = element.get("center", {})
    if "lat" in center and "lon" in center:
        return float(center["lat"]), float(center["lon"])
    return None, None


def _website(tags: dict[str, str]) -> str | None:
    return tags.get("website") or tags.get("contact:website") or tags.get("url")


def _social(tags: dict[str, str]) -> str | None:
    return next((tags[key] for key in SOCIAL_KEYS if tags.get(key)), None)


def _closed(tags: dict[str, str]) -> bool:
    return any(key.startswith(CLOSED_KEYS) or value.casefold() in {"closed", "disused", "abandoned"} for key, value in tags.items())


def _distance_metres(a: Candidate, b: Candidate) -> float | None:
    if None in {a.latitude, a.longitude, b.latitude, b.longitude}:
        return None
    lat1, lon1, lat2, lon2 = map(radians, [a.latitude, a.longitude, b.latitude, b.longitude])
    delta_lat, delta_lon = lat2 - lat1, lon2 - lon1
    value = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    return 6_371_000 * 2 * asin(sqrt(value))


def _is_duplicate(candidate: Candidate, accepted: list[Candidate], seen_phones: set[str], crm_phones: set[str], crm_names: set[str]) -> bool:
    if candidate.phone and (candidate.phone in seen_phones or candidate.phone in crm_phones):
        return True
    if candidate.name.casefold() in crm_names:
        return True
    for other in accepted:
        similar = SequenceMatcher(None, candidate.name.casefold(), other.name.casefold()).ratio() >= 0.88
        distance = _distance_metres(candidate, other)
        if similar and distance is not None and distance <= 100:
            return True
    return False


def filter_elements(
    elements: list[dict[str, Any]],
    *,
    crm_phones: set[str] | None = None,
    crm_names: set[str] | None = None,
    now: datetime | None = None,
) -> list[Candidate]:
    """Keep contactable, open candidates and deduplicate them without external calls."""
    crm_phones, crm_names = crm_phones or set(), {name.casefold() for name in (crm_names or set())}
    now = now or datetime.now(UTC)
    accepted: list[Candidate] = []
    seen_phones: set[str] = set()
    for element in elements:
        tags = element.get("tags") or {}
        name = str(tags.get("name", "")).strip()
        website, social = _website(tags), _social(tags)
        phone, phone_type, wa_possible = normalize_phone(tags.get("phone") or tags.get("contact:phone"))
        if not name or _closed(tags) or not (phone or website or social):
            continue
        latitude, longitude = element_coordinates(element)
        last_edit = element.get("timestamp")
        old = False
        if last_edit:
            try:
                old = datetime.fromisoformat(last_edit.replace("Z", "+00:00")) < now - timedelta(days=730)
            except ValueError:
                last_edit = None
        priority = (3 if website else 0) + (1 if phone else 0) + (1 if tags.get("brand") or tags.get("operator") else 0) - (2 if old else 0)
        candidate = Candidate(
            lead_id="", name=name, area=str(tags.get("addr:city") or tags.get("addr:suburb") or ""),
            phone=phone, phone_type=phone_type, wa_possible=wa_possible, website=website, social=social,
            osm_id=f'{element.get("type", "node")}/{element.get("id", "")}', osm_last_edit=last_edit,
            source="OSM", latitude=latitude, longitude=longitude, priority=priority,
        )
        if _is_duplicate(candidate, accepted, seen_phones, crm_phones, crm_names):
            continue
        accepted.append(candidate)
        if phone:
            seen_phones.add(phone)
    accepted.sort(key=lambda item: (-item.priority, item.name.casefold(), item.osm_id))
    return [Candidate(lead_id=f"L{index:03d}", **{key: value for key, value in asdict(candidate).items() if key != "lead_id"}) for index, candidate in enumerate(accepted, 1)]


class OSMDiscovery:
    def __init__(self, *, user_agent: str, overpass_urls: list[str], nominatim_url: str, cache_dir: Path = Path("work/cache")):
        if not user_agent or "@" not in user_agent:
            raise ValueError("BOT_CONTACT must be an identifying contact email")
        self.headers = {"User-Agent": f"jarvis-outreach/0.1 ({user_agent})"}
        self.overpass_urls = overpass_urls
        self.nominatim_url = nominatim_url
        self.cache_dir = cache_dir

    async def geocode(self, area: str) -> tuple[float, float, float, float]:
        async with httpx.AsyncClient(headers=self.headers, timeout=20) as client:
            response = await client.get(self.nominatim_url, params={"q": area, "format": "jsonv2", "limit": 1})
            response.raise_for_status()
        payload = response.json()
        if not payload or len(payload[0].get("boundingbox", [])) != 4:
            return KAMPALA_BBOX
        south, north, west, east = map(float, payload[0]["boundingbox"])
        return south, west, north, east

    def _cache_path(self, niche: str, bbox: tuple[float, float, float, float]) -> Path:
        digest = hashlib.sha256(f"{niche}|{bbox}".encode()).hexdigest()
        return self.cache_dir / f"osm-{digest}.json"

    async def fetch_elements(self, niche: NicheMatch, bbox: tuple[float, float, float, float]) -> list[dict[str, Any]]:
        path = self._cache_path(niche.name, bbox)
        if path.exists() and datetime.fromtimestamp(path.stat().st_mtime, UTC) >= datetime.now(UTC) - CACHE_TTL:
            return json.loads(path.read_text(encoding="utf-8")).get("elements", [])
        query = build_overpass_query(niche, bbox)
        last_error: Exception | None = None
        async with httpx.AsyncClient(headers=self.headers, timeout=75) as client:
            for url in self.overpass_urls:
                for attempt in range(3):
                    try:
                        response = await client.post(url, data={"data": query})
                        if response.status_code in {429, 504}:
                            await asyncio.sleep(2**attempt)
                            continue
                        response.raise_for_status()
                        payload = response.json()
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text(json.dumps(payload), encoding="utf-8")
                        return payload.get("elements", [])
                    except (httpx.HTTPError, ValueError) as error:
                        last_error = error
        raise RuntimeError("Overpass discovery failed after configured retries") from last_error


    async def discover(self, area: str, niche_text: str, *, crm_phones: set[str] | None = None, crm_names: set[str] | None = None) -> tuple[list[Candidate], NicheMatch]:
        niche = resolve_niche(niche_text)
        try:
            bbox = await self.geocode(area)
        except httpx.HTTPError:
            bbox = KAMPALA_BBOX
        elements = await self.fetch_elements(niche, bbox)
        return filter_elements(elements, crm_phones=crm_phones, crm_names=crm_names), niche
