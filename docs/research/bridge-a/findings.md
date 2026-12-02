# Bridge A: SEAP Records → PNRR project (measurement)

Throwaway findings for the ticket **How much SEAP spending can be tied to an EU-funded project?** (#363) on the map **follow EU money to the firms that got paid** (#361). It applies the protocol fixed on **What makes the EU-money chain feasible?** (#362) as written. Measured 2026-12-02. Nothing here is loaded into the served graph.

## Inputs

- **SEAP:** every bulk file in the raw archive (`seap/bulk/{da,dan,contracte,fara-anunt}`, 2021Q1–2026Q3), read with the pipeline's own readers (`pipeline.bulk.readers`, `headers`, `values`). Where a quarter has two files, the one with the EU-funds column wins, then the latest. Rows are deduplicated on (kind, code, contract no., supplier, value). Window: published 2021-01-01 to 2026-09-30.
- **PNRR:** the MIPE dashboard snapshot `20261015-progres_tehnic_proiecte.json.gz` (24,891 rows).
- **Population:** PNRR project rows whose beneficiary CUI is a SEAP contracting authority (any SEAP Record) and whose commitment date falls in the window: **16,992 rows, 6,692 buyers, RON 132.24 bn** contracted (`valoare_total`). UATs: 12,088 rows, RON 47.97 bn.
- **Cohesion 2014–20 (reported only):** data.gov.ro `proiecte-contractate`, cut-off 31 Aug 2025 (POCA 31 Dec 2024): 17,836 projects, RON 259 bn.

## What the bulk files carry (all buyers)

| kind | EU flag present | flag = DA | programme/project text |
|---|---|---|---|
| Contracts 2021 | 100% | 3.6% | none (title only) |
| Contracts 2022 | 82% | 3.2% | none |
| **Contracts 2023–2026** | **0%** | n/a | **no column, and the title column is the CPV label** |
| Award notices (fara anunt) 2023–2026 | 0% | n/a | none |
| DA 2021 | 0% | n/a | none |
| DA 2022–2026 | 74–100% | 1.3–2.4% | equal to flag = DA |
| DAN 2023–2026 | 100% | 2.0–2.8% | 1.6–2.8% |

Full table: `results/flag_rates.txt`.

**The contract channel is blind from 2023.** Since 2023 the bulk Contracte exports have no EU-funds column and no free-text title. That covers every procedure-based purchase in the PNRR's main spending years. Only direct purchases (DA/DAN) can be attributed.

## Coverage (the bar: go ≥ 35%, stop < 15%; only L1 counts)

Headline measure: the share of the population's contracted PNRR value held by projects with at least one L1 Record.

| | L1 value | L1 projects | L1+L2 value | L1+L2+L3 value |
|---|---|---|---|---|
| **All public beneficiaries** | **6.4%** | 17.1% (2,897) | 86.7% | 99.9% |
| UATs | 3.4% | 3.0% | 88.6% | 100% |
| Other public | 8.1% | 51.8% | 85.6% | 99.8% |
| Contracts only | 0.0% | 0 | 0.0% | — |
| Direct purchases only | 6.4% | 17.1% | 86.7% | — |

L1 links by rule (records): one project only 31,730; financing-contract number 215; component + investment 223; component only 106. Records lost to the date check: 2,391. Records lost because the flag was `Nu` even though the rule matched: 1,666. Records whose text names the PNRR while the flag is `Nu`: 9,576 (direct) and 13 (contracts).

**Sensitivity (not the bar):**
- Narrowing "the buyer's projects" to those whose dates contain the Record: **11.4%** of value.
- Dropping the date check: 7.5%.
- Accepting unflagged Records that otherwise meet L1: 7.4%.

No reading reaches 15%.

**Why so low:**
- Value is concentrated where attribution is impossible. The 10 largest projects hold 35.5% of the population's value: CNAIR motorways (C4-I3), CFR rail (C4-I1), ADR, MIPE and SNTFM. All are procedure-based contracts, so they fall in the blind channel.
- Beneficiaries with exactly one PNRR project hold only 7.5% of value.
- Most buyers have several projects. The flag plus "PNRR" in the text puts 87% of value at L2, but the text rarely names the project well enough to choose one.

**By measure (L1 value share):** only C15-I4 (the school-dropout programme, PNRAS: 2,318 projects, RON 2.13 bn) clears 35%, at 74.7%. Under the span sensitivity, 13 measures worth RON 7.1 bn together clear 35%. Next largest: C7-I3 at 28%, C1-I1 at 23%. Largest measures: C4-I3 0%, C5-I1 1.7%, C4-I1 0%, C10-I1 3.2%, C10-I3 5.2%. Full list: `results/results.json` → `by_measure`.

**By project start year (L1 value share):** 2021 60%, 2022 3%, 2023 8%, 2024 23%, 2025 5%, 2026 0.5%. The 2021 figure is a few large single-project buyers.

## Precision (bar: ≤ 5% wrong)

The sample was 200 L1 links, stratified by rule because no L1 link is a contract: one project only 140, financing-contract number 20, measure 20, component 20. Two independent reviewers hand-checked it. 190 links were checked; 10 were lost to a line-split slip in the reviewers' files.

- **5 wrong (2.6%), 7 unsure (3.7%), 178 OK.** Wrong even if every unsure counts as wrong: 6.3%.
- By rule:
  - financing-contract number: 19/19 OK;
  - one project only: 126 OK, 1 wrong, 5 unsure of 132;
  - measure: 18 OK, 1 wrong of 19;
  - component: 15 OK, 3 wrong, 2 unsure of 20.
- Weighted by how often each rule fires (98% "one project only"), the estimated wrong rate is about 1%.
- The bar passes. The component-only rule is the weak key: other C10 projects of the same buyer get picked. The measure rule fails when the text gives a sub-investment (C10-I1.4) that the dashboard doesn't carry.

Verdicts: `results/verdicts.tsv` (ids match `results/sample200.tsv`; supplier names removed).

## Ten hand-checked examples

Good:
1. "Transpunere PUG in format GIS pentru comuna Vanatorii Mici (Componenta C10-I4-608)" → GIS urban plans, Vânătorii Mici (measure).
2. "Excursii … Proiect PNRAS nr. 1906/PNRAS/ISJBH/22.04.2024" → school-dropout project, Școala Gimnazială Nr. 1 Săcădat (contract no.).
3. "Cartuse de toner pentru proiectul EcoJust 760077/23.05.2023" → ECOJUST research project; the buyer has 13 projects (contract no.).
4. "Produse echipamente IT - C10-I1.2-1462" → ICT systems, Comuna Iordăcheanu (measure).
5. "Pachet Kituri Robotice … F-PNRR-SmartLabs-2023-1071" → smart labs at a school, the buyer's only project (one project).
6. "Echipamente supraveghere video … Sistem inteligent de management local Ineu (C10-I1.2-951)" → the same project (measure).

Bad or doubtful:
7. "Consultanta Implementare PNRR - Componenta 10 - PISTA BICICLETE" → linked to a public-space monitoring project (component; wrong).
8. Record citing "C10-I1.4-542 Realizare pistă biciclete" → linked to the public-transport ITS project (measure; wrong, because the sub-investment isn't in the dashboard).
9. "ANSAMBLU MEDICAL" (RON 278k) → linked to a public-space monitoring project, the buyer's only PNRR project (one project; wrong, probably a PNRR project missing from the snapshot).
10. "Conform oferta nr. 360 din 15.05.2023" (RON 940) → a school-dropout project (one project; unsure, as the text says nothing).

## Cohesion 2014–20 (reported, not gating)

SMIS-code citations (any buyer, flagged, dated within the project):
- **9.7%** of value, 1,421 of 17,836 projects;
- **14.0%** for public beneficiaries (by `Tip beneficiar`, 4,315 projects, RON 77.5 bn).

Contracts carry SMIS citations in 2021–22 (1,854 L1 records). 2,950 direct-purchase codes are unknown to the 2014–20 lists, which suggests 2021–27 codes. Details: `results/cohesion_results.json`.

## Not covered here

- **PNRR has no SMIS code**, so L1 rule 1 does not apply to PNRR projects.
- Partners are not listed in the dashboard, so the contract-number rule matches the beneficiary only.
- The SEAP notice detail pages (CAN/DAN on e-licitatie) carry the EU-funds section, which may include the programme and project for contracts since 2023. They are not in the archive. This is the only visible route to lifting the contract channel.

## Reproduce

From `watchdog/` with its venv: `scripts/extract.py` (rows of PNRR buyers), then `scripts/extract_smis.py`, then `scripts/cohesion.py`, then `python3 -I scripts/match.py` (`VARIANT=span|nodates` for the sensitivities), then `scripts/cohesion_match.py`. Paths point at `/tmp/grivei.ai-bridge-a/`.
