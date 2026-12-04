"""Validarea joburilor înainte de upload.

Respinge:
  - URL în afara prefixului sursei;
  - titlu gol;
  - dată mai veche de 180 de zile.

Dacă toate joburile sunt respinse, apelantul nu urcă și nu șterge nimic.
"""

from datetime import date, datetime

from .config import company_config, scraper_config

PREFIX = scraper_config["jobDetailsPrefix"]
MAX_AGE = int(scraper_config["maxAgeDays"])
COMPANY = company_config["company"]
CIF = company_config["id"]
LOCATION = company_config["location"]


def _date(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value)[:10]
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def validate_job(job, today=None):
    """Întoarce (jobul normalizat, motiv) — unul dintre ele e None."""
    today = today or date.today()
    if not isinstance(job, dict):
        return None, "job invalid"
    url = str(job.get("url") or "").strip()
    title = " ".join(str(job.get("title") or "").split())
    if not url.startswith(PREFIX):
        return None, f"URL în afara sursei: {url}"
    if not title or len(title) > 300:
        return None, f"titlu invalid: {title!r}"
    published = _date(job.get("date"))
    if published and (today - published).days > MAX_AGE:
        return None, f"dată expirată: {job['date']}"
    return {
        "url": url,
        "title": title,
        "company": COMPANY,
        "cif": CIF,
        "location": job.get("location") or list(LOCATION),
        "workmode": "on-site",
        "date": (published or today).isoformat(),
        "status": "scraped",
    }, None


def validate_jobs(jobs, today=None):
    accepted, rejected = [], []
    for job in jobs or []:
        normalized, reason = validate_job(job, today)
        if normalized:
            accepted.append(normalized)
        else:
            rejected.append(reason)
    return accepted, rejected
