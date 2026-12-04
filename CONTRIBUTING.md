# Contributing

```bash
python -m unittest discover -s tests -v
python -m scraper.index               # dry-run
python -m scraper.index --upload      # publicare in peviitor
```

- `scraper/ninetofive.py` citeste API-ul public 9to5.ro si filtreaza dupa
  `_company_id = 7134` si status `publish`.
- Daca sursa nu poate fi citita, `find_jobs()` intoarce `None` si scraperul
  nu sterge joburile existente.
- Stergerea vizeaza numai URL-urile de sub
  `https://www.9to5.ro/loc-de-munca/`.
