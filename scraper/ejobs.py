"""Citirea anunțurilor AGROTEX de pe pagina de companie eJobs.

Sursa este pagina server-side a firmei (Nuxt). Nu folosim API-ul intern eJobs,
care răspunde 403 din GitHub Actions. Când pagina nu poate fi citită sau nu
conține profilul firmei, `find_jobs()` întoarce `None`, ca să nu șteargă
joburile valide existente.
"""

import html as H
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from urllib.parse import urljoin

from .config import company_config, scraper_config

SOURCE = scraper_config["sourceUrl"]
PREFIX = scraper_config["jobDetailsPrefix"]
MAX_AGE = int(scraper_config["maxAgeDays"])
USER_AGENT = scraper_config["userAgent"]

CARD_RE = re.compile(
    r'<li[^>]*data-testid="b2c-job-card-([^"]+)"[^>]*>(.*?)</li>',
    re.S | re.I,
)
LINK_RE = re.compile(
    r'<a\b[^>]*href=(["\'])(/user/locuri-de-munca/[^"\']+)\1[^>]*>(.*?)</a>',
    re.S | re.I,
)
TAG_RE = re.compile(r"<[^>]+>")
DATE_RE = re.compile(r"(\d{1,2})\s+([A-Za-zăâîșțĂÂÎȘȚ]+)\.?\s+(\d{4})")
MONTHS = {
    "ianuarie": 1, "februarie": 2, "martie": 3, "aprilie": 4,
    "mai": 5, "iunie": 6, "iulie": 7, "august": 8,
    "septembrie": 9, "octombrie": 10, "noiembrie": 11, "decembrie": 12,
    "ian": 1, "feb": 2, "mar": 3, "apr": 4, "iun": 6, "iul": 7,
    "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    "january": 1, "february": 2, "march": 3, "may": 5, "june": 6,
    "july": 7, "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "jun": 6, "jul": 7,
}


def clean(text):
    return H.unescape(TAG_RE.sub(" ", str(text or ""))).strip()


def published_date(text):
    match = DATE_RE.search(H.unescape(str(text or "")))
    if not match:
        return None
    month = MONTHS.get(match.group(2).lower())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def fetch_page():
    request = urllib.request.Request(SOURCE, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8", "replace")


def is_company_page(body):
    """True doar dacă răspunsul chiar este profilul acestei firme."""
    source_path = urllib.parse.urlparse(SOURCE).path
    return source_path in body


def parse_card(card):
    """Extrage (titlu, url, dată) dintr-un card eJobs, sau None."""
    link = LINK_RE.search(card)
    if not link:
        return None
    url = urljoin("https://www.ejobs.ro", H.unescape(link.group(2)))
    title = clean(link.group(3))
    if not title or len(title) > 200 or not url.startswith(PREFIX):
        return None
    return {"title": title, "url": url, "date": published_date(card)}


def find_jobs():
    """Joburile active sau None dacă sursa nu poate fi citită."""
    try:
        body = fetch_page()
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError) as exc:
        print(f"AVERTISMENT: eJobs indisponibil: {exc}")
        return None

    if not is_company_page(body):
        print("AVERTISMENT: răspunsul eJobs nu conține profilul firmei.")
        return None

    jobs, seen = [], set()
    today = date.today()
    for match in CARD_RE.finditer(body):
        parsed = parse_card(match.group(2))
        if not parsed or parsed["url"] in seen:
            continue
        published = parsed["date"]
        if published:
            try:
                if (today - date.fromisoformat(published)).days > MAX_AGE:
                    continue
            except ValueError:
                published = None
        seen.add(parsed["url"])
        jobs.append({
            "title": parsed["title"],
            "url": parsed["url"],
            "location": list(company_config["location"]),
            "date": published,
        })
    return jobs
