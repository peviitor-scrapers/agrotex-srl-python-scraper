"""Acces la API-ul public peviitor.ro (v1)."""

import json
import urllib.error
import urllib.request

from .config import scraper_config

API_BASE = scraper_config["apiBase"]
USER_AGENT = scraper_config["userAgent"]
TIMEOUT = 30


def _request(url, method="GET", payload=None):
    data = None
    headers = {"User-Agent": USER_AGENT}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.status, response.read().decode("utf-8", "replace")


def query_jobs(cif):
    try:
        _, body = _request(f"{API_BASE}/scraper/jobs/?cif={cif}&rows=500")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return []
        raise
    try:
        payload = json.loads(body)
    except ValueError:
        return []
    return [doc for doc in (payload.get("data") or [])
            if isinstance(doc, dict) and doc.get("url")]


def upload_jobs(jobs):
    _, body = _request(f"{API_BASE}/scraper/jobs/upload/", method="POST", payload=jobs)
    return body


def get_company(cif):
    try:
        _, body = _request(f"{API_BASE}/firme/company/?cif={cif}")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    try:
        payload = json.loads(body)
    except ValueError:
        return None
    rows = payload.get("data") or []
    return rows[0] if rows else None


def delete_job(url):
    try:
        _request(f"{API_BASE}/scraper/jobs/delete/", method="DELETE", payload={"url": url})
        return True
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return True
        raise


def stale_urls(existing, fresh_urls, prefix):
    return [str(doc["url"]) for doc in existing
            if str(doc.get("url") or "").startswith(prefix)
            and str(doc.get("url")) not in fresh_urls]


def cleanup_stale(cif, fresh_urls, prefix, dry_run=False):
    """Se apelează numai după ce citirea sursei a reușit."""
    deleted, failed = [], []
    stale = stale_urls(query_jobs(cif), fresh_urls, prefix)
    if dry_run:
        return stale, []
    for url in stale:
        try:
            delete_job(url)
            deleted.append(url)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            failed.append((url, str(exc)))
    return deleted, failed


def upsert_company(company):
    _, body = _request(f"{API_BASE}/firme/company/add/", method="PUT", payload=company)
    try:
        payload = json.loads(body)
    except ValueError:
        payload = {}
    if payload.get("success") is False:
        raise RuntimeError(f"Company upsert failed: {body}")
    return body
