# Bridge B: 2021–27 contractor names → CUI (measurement)

Throwaway measurement for "How many 2021–27 project contractors match a CUI?" (#364), against the bar fixed in "What makes the EU-money chain feasible?" (#362). This branch is never merged. All numbers are measured on 2026-12-02 unless marked otherwise.

## Bottom line

- **The bar passes: 71.6% of distinct contractors are confirmed under ADR 0013** (3,492 of 4,877; go is ≥ 60%). Excluding foreign firms and natural persons, which ADR 0013 never attaches by name, it is 78.0%.
- **Precision passes:** two independent reviewers hand-checked 200 confirmed links. They found 0 wrong and 1 unsure (worst case 0.5%, ADR 0013's own bar).
- **But contractor names are scarce.** Only 4 of the 13 lists collected have a contractor column, all of them regional. These lists name a contractor for **2,077 of 8,622 operations (24.1%)**, which hold **9.1% of the value**. No national programme publishes contractors (PEO, PIDS, POCIDIF, PDD, PT, PS, PTJ, PAT), even though art. 49(3) asks for them. Transport alone holds 125.6 bn of the 347 bn RON.
- **No list gives a contract value per contractor**, so B cannot be value-weighted.

## Lists collected

| Programme | Format | List date | Operations | Contractor column | Operations naming ≥ 1 contractor |
|---|---|---|---|---|---|
| PR Nord-Est | HTML export | 2026-12-02 | 1,328 | `Contractant` | 920 |
| PR Sud-Vest Oltenia | xlsx | 2026-11-09 | 946 | `DENUMIRE CONTRACTANT*` | 873 |
| PR Sud-Muntenia | xlsx (values in EUR) | 2026-12-02 | 938 | `Contractanți` | 223 |
| PR București-Ilfov | xlsx | 2026-11-09 | 355 | `Contractant` | 61 |
| PR Sud-Est | 28 xlsx, one per call | 2026-09-30 | 414 | none | 0 |
| PEO | xlsx | 2026-10-31 | 2,131 | none (beneficiary CUI given) | 0 |
| PIDS | xlsx | 2026-10-31 | 872 | none (beneficiary CUI given) | 0 |
| PS | xlsx | 2026-08-31 | 467 | none (beneficiary CUI given) | 0 |
| PTJ | xlsx | 2026-06-30 | 584 | none | 0 |
| POCIDIF | 7z of xlsx | 2026-09-15 | 184 | none | 0 |
| PDD | xlsx | 2026-06-30 | 167 | none | 0 |
| PT | xlsx | 2026-11-05 | 148 | none | 0 |
| PAT | xlsx | 2026-03-31 | 88 | none | 0 |
| PR Vest | not collected | | (Kohesio 235) | ? | |
| PR Centru | not collected | | (~1,032 per press) | ? | |
| PR Nord-Vest | not found | | (Kohesio 269) | ? | |
| PAP (fisheries) | not found | | | ? | |

Sources, URLs and per-list notes are in `results/manifest-national.tsv` and `results/manifest-regional.tsv`.

- Every list collected is machine-readable (xlsx or HTML). There were no scanned PDFs.
- **Not collected:**
  - PR Vest's download needs a token that its single-page app issues at runtime.
  - PR Centru sits behind a Cloudflare challenge. A browser download once would settle both.
  - PR Nord-Vest publishes no list of operations that we could find.
- **Kohesio is stale.** Its 4,733 RO operations are below every published list. The lists we collected already hold 8,622.
- **Precondition** ("at least half of the ~4,733 Kohesio-counted operations sit in a parseable list"): met as written, with 8,622 parseable. Lists with a contractor column hold 3,567 operations, which is 75% of Kohesio's count but only 41% of the operations collected.
- Transport also has a page for per-project lists of bidders and contractors (`fonduri.mt.ro`, Integritate section). It was empty when fetched.

## Method

- **Splitting:** contractor cells are split into organisations (newline, `;`, comma or dash between names that each carry a legal form) and joint-venture role words are removed (`Asocierea`, `(lider)`, `(asociat)`). Embedded representatives (`prin …`) are dropped. Names are normalised with the `org-name-matching` normaliser.
- **Keys:** ADR 0013, as amended:
  - A CUI in the text confirms. No list gives one.
  - Firms are matched on **name + seat county** (no list gives a contractor county, so this never fires) or on **exact name with legal form**, unique across all ONRC registrations (04.11.2026 snapshot, struck-off ones included). The same keys run against **SEAP spellings with ANAF-confirmed CUIs** (263,748 distinct spellings).
  - A link is confirmed only if every route that finds a candidate agrees on exactly one CUI.
  - Public bodies need name + county against the MF list of public entities and SEAP contracting authorities.
  - Person-shaped names never match. PFA/II/IF match only with their written form. Foreign forms stay unattached.
- **Not used:** MF's taxpayer list for NGOs (not in the local archive). NGO contractors therefore count as unmatched, so the share is a floor.
- **Distinct contractor** means a distinct normalised name across all lists.

## Results

| | Distinct contractors | Confirmed | Share |
|---|---|---|---|
| **All** | **4,877** | **3,492** | **71.6%** |
| PR Nord-Est | 2,004 | 1,604 | 80.0% |
| PR Sud-Vest Oltenia | 2,482 | 1,736 | 69.9% |
| PR Sud-Muntenia | 731 | 482 | 65.9% |
| PR București-Ilfov | 99 | 48 | 48.5% |

- **Unconfirmed, by status:**
  - ambiguous 380: homonyms such as `PROSOFT SRL` or `ATAC SRL`, which ONRC holds under several CUIs;
  - none 367: typos such as `LNDUSTRY`, a glued `SC`, old names (`… FOSTA …`), and sole traders written in another word order;
  - no key 236: NGOs and names with no legal form;
  - foreign 220;
  - natural persons 182.
- **Basis of confirmed links:** exact name + form found by both ONRC and SEAP spellings 2,144; ONRC only 1,301; SEAP spelling only 47 (firms under a shortened or former name).
- **București-Ilfov** is low because its cells are prose joint-venture descriptions ("Asocierea SC X (lider) – SC Y (asociat 1) …", with subcontractors). The splitter leaves fragments there.
- **Per operation** (2,077 naming a contractor): all contractors confirmed 43.1%, some 50.3%, none 6.6%.

### Precision

- **Sample:** 200 confirmed links, stratified by programme (NE 80, SVO 80, SM 28, BI 12). Two reviewers checked them independently, judging name agreement, the firm's registration date against the contracting window, ANAF status and fit with the project.
- **Verdicts:** A: 199 OK, 1 unsure (`OPM SRL`, a short acronym). B: 200 OK. **0 wrong; worst case 0.5%.**
- Every sampled link is an exact name match up to punctuation, legal form or diacritics. The one SEAP-spelling link (`SC PALEX CONSTRUCTII SRL` → CUI 6546959) is SEAP's own spelling of that CUI.
- **Limit:** a desk check cannot see a list naming a different firm that shares a registered name. ADR 0013 measured that risk at 0.32% for this key against ground truth.
- Verdicts are in `results/sample200_verdicts.tsv`, with names of natural-person forms redacted.

### Already SEAP Suppliers of the same beneficiary

- 5,176 confirmed (beneficiary CUI, contractor CUI) pairs have both sides confirmed. **1,322 (25.5%)** are already in SEAP as that buyer's Supplier since 2021.
- 79.8% of confirmed contractors are a SEAP Supplier of someone.
- So three quarters of the links the lists give are new to the graph: purchases by beneficiaries that never appear in SEAP, mostly private firms buying with their grants.

### Beneficiary side

- 84.4% of 5,759 distinct (programme, beneficiary) pairs attach to an entity:
  - PEO, PIDS and PS give the beneficiary's CUI;
  - firms match by name;
  - public bodies match by name + county: 1,420 of 1,847.
- For PEO, PIDS and PS the county column is where the project is implemented, not the beneficiary's seat. Public bodies matched on it may be undercounted.

## Not covered

- No value weighting, because no list carries a per-contractor value.
- PR Vest, Centru and Nord-Vest, and PAP.
- The MF taxpayer list for NGO contractors.
- The splitter for București-Ilfov's prose cells.

## Files

- `scripts/collect_national.py`, `scripts/collect_regional.py`: the list normalisers, run against downloads in a scratch directory.
- `scripts/build_index.py`: ONRC, SEAP-spelling and MF-public name indexes, built from the local graph database.
- `scripts/match.py`: splitting and the ADR 0013 keys.
- `scripts/summarise.py`: the numbers above (`results/summary.json`).
- `scripts/norm.py`: copied from `research/org-name-matching`.
