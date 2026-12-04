# Note pentru mentenanta (AI)

## Identitate

- Firma: **AGROTEX SRL**, CIF `2830353`, Carei.
- Sursa: pagina publică a companiei pe eJobs,
  `/company/societatea-comerciala-agrotex-s-r-l/239349`.
- Site-ul propriu `agrotex.ro` este „In constructie” și nu are secțiune de cariere.

## Reguli

- Nu sterge joburi din afara prefixului `https://www.ejobs.ro/user/locuri-de-munca/`.
- `find_jobs()` intoarce `None` daca pagina eJobs nu poate fi citita sau nu este
  profilul firmei; atunci scraperul iese cu eroare si nu atinge joburile existente.
- Pagina poate avea zero anunturi active; atunci `find_jobs()` intoarce `[]`.
- Nu include nume de persoane, telefoane personale sau date din CV-uri.
