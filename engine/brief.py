"""Brief validation shared by the workflow and the API."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
import re


class BriefValidationError(ValueError):
    """A user-supplied brief cannot safely enter the pipeline."""


def _clean(value: object, field: str, maximum: int) -> str:
    cleaned = re.sub(r"[\x00-\x1f\x7f]", "", str(value or "")).strip()
    if not cleaned:
        raise BriefValidationError(f"{field} is required")
    if len(cleaned) > maximum:
        raise BriefValidationError(f"{field} must be at most {maximum} characters")
    return cleaned


@dataclass(frozen=True)
class Brief:
    run_id: str
    offer: str
    niche: str
    area: str
    price: Decimal
    currency: str
    leads_wanted: int

    @classmethod
    def from_mapping(cls, values: dict[str, object]) -> "Brief":
        try:
            price = Decimal(_clean(values.get("price"), "price", 32))
        except InvalidOperation as exc:
            raise BriefValidationError("price must be a positive number") from exc
        if not price.is_finite() or price <= 0:
            raise BriefValidationError("price must be a positive number")
        currency = _clean(values.get("currency"), "currency", 3).upper()
        if currency not in {"USD", "UGX"}:
            raise BriefValidationError("currency must be USD or UGX")
        try:
            leads_wanted = int(str(values.get("leads_wanted", 10)))
        except ValueError as exc:
            raise BriefValidationError("leads_wanted must be a whole number") from exc
        if not 1 <= leads_wanted <= 25:
            raise BriefValidationError("leads_wanted must be between 1 and 25")
        return cls(
            run_id=_clean(values.get("run_id"), "run_id", 80),
            offer=_clean(values.get("offer"), "offer", 120),
            niche=_clean(values.get("niche"), "niche", 80),
            area=_clean(values.get("area"), "area", 80),
            price=price,
            currency=currency,
            leads_wanted=leads_wanted,
        )

    def prompt_data(self) -> str:
        """Delimited data block; never interpolate a brief into prompt instructions."""
        values = asdict(self)
        values["price"] = str(self.price)
        return "<BRIEF_DATA>\n" + "\n".join(f"{k}={v}" for k, v in values.items()) + "\n</BRIEF_DATA>"
