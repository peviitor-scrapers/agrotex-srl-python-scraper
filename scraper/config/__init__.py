"""Configurarea scraperului AGROTEX SRL."""

import json
from pathlib import Path

_CONFIG_DIR = Path(__file__).resolve().parent


def _load(filename):
    return json.loads((_CONFIG_DIR / filename).read_text(encoding="utf-8"))


company_config = _load("company.json")
scraper_config = _load("scraper.json")
