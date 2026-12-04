# Changelog

## [2.0.0] - 2026-12-03

### Changed

- Restructurare conform template-ului: `scraper/` (`index.py`, `ninetofive.py`,
  `api.py`, `job_validator.py`, `validate_jobs.py`, `recover.py`,
  `markdown_generator.py`, `config/`), teste, `docs/`, `ai/`.
- Sursa citita prin API-ul public WordPress 9to5.ro, cu filtrare dupa
  `_company_id = 7134` si status `publish`.
- Anunturile expirate sunt sterse din peviitor numai dupa ce sursa a fost
  citita cu succes; eroarea de retea nu sterge joburile valide.

## [1.0.0] - 2026-11-30

### Added

- Scraper Python pentru CLASIC COMEX SRL (CIF `3947263`), sursa 9to5.ro.
