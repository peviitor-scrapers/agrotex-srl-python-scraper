#!/usr/bin/env python3
"""Scraper pentru AGROTEX SRL (CIF 2830353) - peviitor.ro.

Sursa: eJobs — pagina companiei https://www.ejobs.ro/company/societatea-comerciala-agrotex-s-r-l/239349
Repo dedicat deoarece runnerul central eJobs nu livrează joburile acestei
firme (GET /v1/scraper/jobs/?cif=2830353 -> 404 la data verificării).
Pagina e randată client-side: încercăm API-ul public, apoi fallback pe HTML.
"""

import argparse
import html as H
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone

CIF = "2830353"
COMPANY = 'AGROTEX SRL'
LOCATION = 'Carei'
SOURCE = 'https://www.ejobs.ro/company/societatea-comerciala-agrotex-s-r-l/239349'
API_CANDIDATES = [('https://www.ejobs.ro/api/jobs?companyId=239349', None), ('https://www.ejobs.ro/api/company/239349/jobs', None)]
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = 'agrotex-srl-python-scraper'
LINK_RE = re.compile(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", re.S | re.I)


def fetch(url, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": USER_AGENT}
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def clean(fragment):
    return H.unescape(" ".join(re.sub(r"<[^>]+>", " ", str(fragment or "")).split())).strip()


def from_api():
    for url, payload in API_CANDIDATES:
        try:
            raw = fetch(url, payload)
        except (urllib.error.URLError, OSError, ValueError):
            continue
        try:
            payload_json = json.loads(raw)
        except ValueError:
            continue
        rows = payload_json if isinstance(payload_json, list) else (
            payload_json.get("data") or payload_json.get("jobs") or payload_json.get("results") or []
        )
        jobs = []
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict):
                continue
            title = clean(row.get("title") or row.get("job_title") or row.get("jobTitle"))
            link = row.get("url") or row.get("link") or row.get("apply_url")
            if not title or not link:
                continue
            if link.startswith("/"):
                link = "https://www.ejobs.ro" + link
            jobs.append({"title": title, "url": link, "date": str(row.get("date") or row.get("published_at") or "")[:10]})
        if jobs:
            return jobs
    return []


def from_html():
    jobs, seen = [], set()
    for href, raw_title in LINK_RE.findall(fetch(SOURCE)):
        title = clean(raw_title)
        if not title or "/job/" not in href and "/loc-de-munca" not in href and "/anunt" not in href:
            continue
        url = href
        if url.startswith("/"):
            url = "https://www.ejobs.ro" + url
        if url in seen:
            continue
        seen.add(url)
        jobs.append({"title": title, "url": url, "date": ""})
    return jobs


def find_jobs():
    return from_api() or from_html()


def build_job(job, scraped_at):
    return {
        "url": job["url"],
        "title": job["title"],
        "company": COMPANY,
        "cif": CIF,
        "location": [LOCATION],
        "workmode": "on-site",
        "date": scraped_at,
        "status": "scraped",
    }

def upload(jobs):
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        UPLOAD_URL, data=body, method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def emit(jobs):
    print(json.dumps(jobs, indent=2, ensure_ascii=False))
    if args_upload:
        if jobs:
            print("Uploading...")
            print(upload(jobs))
        else:
            print("No jobs found - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")
def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--upload", action="store_true")
    global args_upload
    args_upload = parser.parse_args().upload
    scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"Sursa: {SOURCE}")
    jobs = find_jobs()
    print(f"Joburi gasite: {len(jobs)}")
    for job in jobs:
        print(f"  - {job['title']} | {job.get('date', '')} | {job['url']}")
    emit([build_job(j, scraped_at) for j in jobs])


if __name__ == "__main__":
    main()
