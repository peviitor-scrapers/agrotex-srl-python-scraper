"""Punctul de intrare al scraperului AGROTEX SRL.

Flux:
  1. citește anunțurile firmei de pe pagina eJobs;
  2. validează fiecare job (URL sub prefix, titlu, dată <= 180 zile);
  3. cu `--upload`, urcă joburile valide și șterge doar URL-urile expirate
     ale acestei surse; dacă toate joburile citite sunt respinse, nu face nimic;
  4. regenerează `docs/jobs.md`, `docs/company.json` și `docs/index.html`.
"""

import argparse
import datetime
import json
import pathlib
import sys

from . import api
from .config import company_config, scraper_config
from .ejobs import find_jobs
from .job_validator import validate_job, validate_jobs
from .markdown_generator import generate_index_html, generate_jobs_markdown

CIF = company_config["id"]
COMPANY = company_config["company"]
LOCATION = company_config["location"]
PREFIX = scraper_config["jobDetailsPrefix"]
SCRAPER_FILE = scraper_config["scraperFile"]


def map_to_job(raw_job, scraped_at):
    normalized, _ = validate_job(
        raw_job, today=datetime.date.fromisoformat(scraped_at[:10]))
    return normalized


def company_document(scraped_at):
    return {
        "id": CIF,
        "company": COMPANY,
        "brand": company_config.get("brand"),
        "status": company_config.get("status") or "activ",
        "location": list(LOCATION),
        "website": company_config.get("website") or [],
        "career": company_config.get("career") or [],
        "scraperFile": SCRAPER_FILE,
        "lastScraped": scraped_at,
    }


def write_docs(root, jobs, scraped_at):
    company = company_document(scraped_at)
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "company.json").write_text(
        json.dumps(company, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (docs / "jobs.md").write_text(
        generate_jobs_markdown(company, jobs), encoding="utf-8")
    (docs / "index.html").write_text(
        generate_index_html(company, jobs), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Scraper AGROTEX SRL (eJobs) pentru peviitor.ro")
    parser.add_argument("--upload", action="store_true", help="urcă joburile în peviitor")
    parser.add_argument("--dry-run", action="store_true", help="nu scrie în API")
    args = parser.parse_args(argv)

    root = pathlib.Path(__file__).resolve().parents[1]
    now = datetime.datetime.now(datetime.timezone.utc)
    scraped_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    print(f"=== Sursa eJobs, CIF {CIF} ===")
    raw_jobs = find_jobs()
    if raw_jobs is None:
        print("EROARE: sursa eJobs nu poate fi citită.")
        print("Joburile existente nu au fost modificate.")
        return 1

    accepted, rejected = validate_jobs(raw_jobs, today=now.date())
    for reason in rejected:
        print(f"RESPINS: {reason}")
    if raw_jobs and not accepted:
        print("Toate joburile citite au fost respinse; nu se urcă și nu se șterge nimic.")
        return 2

    print(f"Joburi valide: {len(accepted)}")
    for job in accepted:
        print(f"  - {job['title']} | {job['date']} | {job['url']}")
    fresh = {job["url"] for job in accepted}

    if args.upload and not args.dry_run:
        api.upsert_company(company_document(scraped_at))
        if accepted:
            print(api.upload_jobs(accepted))
        else:
            print("Niciun job activ - nu s-a urcat nimic.")
        deleted, failed = api.cleanup_stale(CIF, fresh, PREFIX)
        print(f"Joburi expirate șterse: {len(deleted)}")
        for url in deleted:
            print(f"  - {url}")
        for url, error in failed:
            print(f"  ! {url}: {error}")
    else:
        stale, _ = api.cleanup_stale(CIF, fresh, PREFIX, dry_run=True)
        print(f"DRY RUN - nu s-a scris în API. Joburi de șters: {len(stale)}")

    write_docs(root, accepted, scraped_at)
    print("Actualizat docs/ (company.json, jobs.md, index.html).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
