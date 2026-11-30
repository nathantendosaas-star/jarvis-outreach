# Compact research and audit fields

The research prompt receives these pipe-delimited fields in this order:

`id|name|area|status|ps|lcp|year|cta|wa|wa_possible|fb_age|branches|rating|reviews|last_review|kw|src|osm_age`

The `Evidence` sheet stores the compact audit contract defined by `engine.audit.Evidence.sheet_row()`:

`lead_id|audited_on|status_code|ssl_ok|resp_ms|ps_mobile|lcp|cls|copyright_year|viewport|cta|wa_link|social_last_post|branches`

Raw HTML, page text, review text, and scraped social content are never persisted or logged.
