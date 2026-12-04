"""Refacerea documentului de companie în company core (recuperare după dezastru).

Rulare:
  python -m scraper.recover --dry-run
  python -m scraper.recover
"""

import argparse
import datetime
import json
import sys

from . import api
from .index import CIF, company_document


def main(argv=None):
    parser = argparse.ArgumentParser(description="Reface compania în company core")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    scraped_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    document = company_document(scraped_at)
    current = api.get_company(CIF)
    print("Stare curentă:", json.dumps(current, ensure_ascii=False) if current else "lipsește")
    print("Stare dorită:", json.dumps(document, ensure_ascii=False))
    if args.dry_run:
        print("DRY RUN - nu s-a modificat nimic.")
        return 0

    api.upsert_company(document)
    restored = api.get_company(CIF)
    if not restored:
        print("EROARE: compania nu apare în company core după upsert.")
        return 1
    print("OK: compania a fost refăcută în company core.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
