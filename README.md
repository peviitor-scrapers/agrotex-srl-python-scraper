# AGROTEX SRL - scraper peviitor.ro

Scraper Python pentru joburile publicate de **AGROTEX SRL** (CIF `2830353`) pe
[eJobs](https://www.ejobs.ro/company/societatea-comerciala-agrotex-s-r-l/239349).
Sursa este pagina publică a companiei, randată pe server; nu se folosește API-ul
intern eJobs (răspunde `403` din GitHub Actions).
Joburile sunt publicate în API-ul [peviitor.ro](https://api.peviitor.ro).

## Ce face

1. Citește cardurile de joburi de pe pagina companiei eJobs.
2. Validează fiecare job: URL sub prefixul sursei, titlu ne-gol, dată ≤ 180 zile.
3. Publică joburile valide în `POST /v1/scraper/jobs/upload/`.
4. Șterge din peviitor doar joburile proprii (prefixul
   `https://www.ejobs.ro/user/locuri-de-munca/`) care nu mai apar în sursă.
5. Dacă sursa nu poate fi citită, nu șterge joburile existente.
6. Dacă toate joburile citite sunt respinse, nu urcă și nu șterge nimic.
7. Regenerează `docs/jobs.md`, `docs/company.json`, `docs/index.html`.

## Rulare

```bash
python -m unittest discover -s tests -v
python -m scraper.index               # dry-run
python -m scraper.index --upload      # publicare + cleanup
```

Fără dependențe externe; necesită Python 3.9+.

## Structura

- `scraper/index.py` - orchestrare.
- `scraper/ejobs.py` - citirea joburilor de pe pagina companiei eJobs.
- `scraper/api.py` - API-ul peviitor (upload, delete, company core).
- `scraper/job_validator.py`, `scraper/validate_jobs.py` - verificare joburi.
- `scraper/recover.py` - refacerea documentului de companie.
- `scraper/markdown_generator.py` - generarea paginii `docs/`.
- `scraper/config/` - `company.json`, `scraper.json`.
- `tests/`, `docs/`, `ai/`.

## Workflow-uri

| Workflow | Rol |
| --- | --- |
| `job-seeker-ro-spider.yml` | rulează zilnic scraperul și publică joburile |
| `automation-testing.yml` | teste la push/PR + verificare company core |
| `job-deep-validate.yml` | verificare săptămânală a URL-urilor de job |
| `automation-template-sync-check.yml` | verifică fișierele obligatorii de template |
| `job-recovery-from-disaster.yml` | reface compania în company core la nevoie |
