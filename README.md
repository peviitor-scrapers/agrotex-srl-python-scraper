# agrotex-srl-python-scraper

Scraper Python pentru joburile **AGROTEX SRL** (CIF `2830353`), trimise catre
[peviitor.ro](https://peviitor.ro).

Sursa: https://www.ejobs.ro/company/societatea-comerciala-agrotex-s-r-l/239349

Repo dedicat deoarece runnerul central nu livreaza joburile acestei firme in API
(`/v1/scraper/jobs/?cif=2830353` -> 404 la data verificarii).

## Rulare

```bash
python scraper.py            # dry run
python scraper.py --upload   # trimite joburile catre API
```

Workflow-ul `.github/workflows/scrape.yml` ruleaza zilnic si la `workflow_dispatch`.
