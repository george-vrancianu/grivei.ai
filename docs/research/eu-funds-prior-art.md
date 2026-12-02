# Who already traces EU funds to contractors in Romania?

Research for [#365](https://github.com/george-vrancianu/grivei.ai/issues/365) on the map [#361](https://github.com/george-vrancianu/grivei.ai/issues/361). Researched 2026-12-02. It builds on `docs/research/pnrr.md` (branch `research/pnrr`) and `docs/research/eu-cohesion-funds.md` (branch `research/eu-cohesion-funds`) and does not repeat them.

Labels: **measured** means counted or inspected by me on 2026-12-02; **stated** means the owner's own words (code, pull request, report); **unverified** means I could not confirm it. Following the map's Notes, civic and commercial projects are named by function only. Official tools and published articles are cited.

## Answer

**Yes, the link is already built, by one open-source civic project, but it is narrow.** In late October 2026 an open-source civic money tracker (AGPL code, data under CC BY 4.0) added a module that ties SEAP award notices and direct purchases to the EU project that pays for them, and from there to the winning companies. It reads the buyer's free text in SEAP for a cohesion SMIS code, a PNRR financing-contract number held by the same buyer CUI, or a PNRR component and investment that match exactly one of the buyer's PNRR contracts. Every tie is labelled "probable". On its own local data it reports 1,920 of 7,095 EU-flagged SEAP notices tied, 923 PNRR projects followed to companies and about 723 cohesion projects (**stated**). It holds SEAP only from 1 January 2026, and I found no public URL for its site (**unverified**).

Nobody else links grant to contract to contractor:

- A second civic platform covers every half of the chain separately but does not link them (budget, a PNRR dashboard, a SEAP explorer, company pages with ONRC data and financial statements).
- Newsrooms did it one-off, from the SEAP side only.
- Official systems either hold the contractor data but don't publish it (Romania's RRF system, Arachne), or publish beneficiaries without contractors (Kohesio, the art. 25a list, FTS).

**What would duplicate effort:** the SEAP-text matching rules for 2026 SEAP records (SMIS code, financing number plus buyer, measure plus buyer), and a contractor page built from ONRC and financial statements. **What nobody does:**

- the PNRR's main spending years, 2022–2025, on the SEAP side;
- the 2007–13 SMIS in-project contracts and the 2021–27 art. 49 contractor names;
- measured coverage of the link against a bar;
- ONRC administrators on the contractor side;
- Signal rules over the whole chain.

## Who does what

| Who (by function) | Data sources | Years | Grant → contract → contractor? | Maintained? | Open? |
|---|---|---|---|---|---|
| Open-source civic money tracker (A) | MIPE PNRR dashboard JSON; MIPE cohesion lists (2014–20 on data.gov.ro, 2021–27 on mfe.gov.ro, the MIPE 2021–27 project map); SEAP award notices and direct purchases; SEAP quarterly exports; ONRC register; ANAF; Anghel Saligny payment files | SEAP from 2026-01-01; quarterly exports from 2021 used only for Anghel Saligny | **Yes, probable ties from SEAP text** (details below) | Yes. Repository created 2026-10-09, daily collection, last commit 2026-11-15 (**measured** on GitHub) | Code AGPL-3.0, data CC BY 4.0 (**stated**). Public site not found |
| Civic budget, PNRR and procurement platform (B) | MIPE PNRR dashboard JSON; SEAP; ONRC; MF financial statements; budget execution | Current | **No.** PNRR projects and beneficiaries, SEAP contracts and company profiles sit side by side. A design note plans "SEAP/PNRR links once same-CUI mocks exist", i.e. by beneficiary CUI, not by project (**stated**, in its client repo) | Yes, commits on 2026-12-02 (**measured**) | Client code public; licence not checked |
| Open-source procurement explorer's PNRR spin-off (C) | SEAP auctions, direct purchases and offline purchases flagged as PNRR | Snapshot to Nov 2024 | **No.** SEAP side only: PNRR-flagged purchases by authority, CPV and supplier, with no link to the PNRR project list | No. Last commit 2024-11-05 (**measured**) | MIT, CSVs in the repo (award-notice file 10,416 lines, **measured**) |
| Newsrooms | SEAP, filtered by text for PNRR | 2022–2024 | **Partly, one-off.** SEAP purchases that name the PNRR, grouped by firm, never joined to the PNRR project list | One-off articles | Data not published |
| NGO monitoring report | MIPE dashboard, RRF scoreboard | June 2026 | No, aggregates only | Periodic reports | Report only |
| Commercial company-data sites | MIPE beneficiary lists, ONRC, sometimes SEAP | Varies | No. Per-firm lists of PNRR grants (C9 calls especially), matched to ONRC by CUI | Yes | Paid tiers |
| Kohesio (EC) | Managing authorities' lists of operations | 2014–20, 2021–27 | **No.** Project detail has `beneficiaries` but no contractor field (**measured**: keys of one Romanian project, `Q7417504`, via `kohesio.ec.europa.eu/api/projects/<id>`) | Yes | Public, no bulk beneficiary export (see the cohesion dossier) |
| Arachne / Arachne+ (EC) | MS operational data: beneficiaries, contractors, subcontractors, beneficial owners, contracts and financial flows, plus Orbis and World Compliance | Shared management, some RRF | **Yes, internally.** Closed to the public: users are EU institutions, Member States and implementing partners. Data feeding becomes mandatory from 2028, and use of the tool stays voluntary until reassessed ([Anti-Fraud Knowledge Centre](https://antifraud-knowledge-centre.ec.europa.eu/useful-tools/what-arachne_en)) | Yes | No |
| Romania's RRF management information system | Final recipients, (sub)contractors and actual costs per measure | 2021– | **Yes, internally.** The ECA puts Romania among the six sampled states that collect all of this systematically ([ECA SR 14/2026](https://www.eca.europa.eu/ECAPublications/SR-2026-14/SR-2026-14_EN.pdf), para. 27(a)) | Yes | **Not published.** The public side is the dashboard and the top-100 list, which reports awarded rather than received amounts (same report, para. 57) |
| Art. 25a top-100 list | Romania's 100 largest final recipients | 2021– | No. Public bodies are final recipients, and contractors are out of scope (ECA SR 14/2026, para. 59) | Yes | Yes (see the PNRR dossier) |
| FTS (EC) | Direct-management recipients | 2007– | No. It lists RRF money only at Member-State level (ECA SR 14/2026, para. 19) | Yes | Yes |
| Academic | TED, with its EU-funded flag | EU-wide, 2009–14 and later | No project link. They measure corruption risk in EU-funded tenders in aggregate ([Fazekas & Tóth, "Corruption in EU funds?"](https://www.taylorfrancis.com/chapters/oa-edit/10.4324/9781315401867-14/corruption-eu-funds-mih%C3%A1ly-fazekas-istv%C3%A1n-j%C3%A1nos-t%C3%B3th)); Romania appears only in procurement-risk reviews ([OECD 2023](https://www.oecd.org/en/publications/managing-public-procurement-risks-in-romania_5dfda60e-en.html)) | n/a | Papers |

## The one project that links: what it does and what it lacks

All **stated** in the project's code and merged pull requests (`eu_seap_links.py`, PRs of 28 and 31 Oct 2026), unless marked otherwise.

- **Rules.** SEAP has no project field, so the module reads a notice's title, its EU-project field and its contracts' titles, and an accepted direct purchase's name and description. It uses three rules, all "probable":
  1. The text cites the SMIS code of a cohesion project the project holds. The buyer is not checked, because partners buy too: 88 of the 731 notices citing a held code were bought by a partner.
  2. The text cites a financing-contract number, and it is the number of exactly one PNRR contract held by **the buyer's own CUI**.
  3. The text names the PNRR, and the buyer has exactly one PNRR contract on the component, and the investment if one is cited, that the text mentions. If no measure is cited, the buyer's only PNRR contract is used.
- **Reach on its local data:**
  - 7,095 SEAP notices are flagged EU-funded. 1,170 were tied by rules 1 and 2, and 1,920 after rule 3 was added.
  - Rule 3 alone added 1,144 links. PNRR projects followed to companies went from 267 to 923.
  - Cohesion: 827 notices, 648 purchases and 723 projects tied by SMIS code.
  - Spot checks: "every sampled link names the right project", and a further sample of 14 "read right".
- **Gaps it names itself:**
  - Codes of 2021–27 regional-programme projects it doesn't hold are "about half of the codes cited".
  - "cod proiect" written without "SMIS" is not matched.
  - It doesn't yet hold the 7,177 cohesion beneficiaries that are missing from ONRC matching.
- **Gaps I found:**
  - **SEAP depth:** SEAP is held only from 2026-01-01. The 2021–25 quarterly exports are used only for its national Anghel Saligny trace, not for EU projects. Most PNRR procurement happened in 2022–2025 (PNRR payments by year: 2024 15,844 rows, 2025 27,110 rows; `docs/research/pnrr.md` §7), so most of the PNRR is outside its link today.
  - **Text only:** it doesn't read SEAP's bulk `Fonduri comunitare?` / `Denumire program/ proiect` columns (it collects from the SEAP web API instead), and it doesn't use the 2007–13 SMIS contract file or the 2021–27 art. 49 contractor names.
  - **Contractor side:** ONRC is loaded as the company register and states. ANAF financial statements are listed as "not used yet". I saw no ONRC administrators (**unverified**).
  - **Measurement:** coverage figures come from its local data, with no bar set beforehand and no published precision sample.
- **Related, not EU:** it also traces Anghel Saligny payments to the SEAP works contract and the builder, by builder CUI plus town-hall name and county, with four end states. That is the same pattern as our thesis, applied to a national programme.

## What duplicates and what doesn't

| Part of our thesis | Already served? |
|---|---|
| PNRR project and beneficiary dashboard (entry point) | **Yes**: the official MIPE dashboard and two civic platforms (A, B). Duplicate |
| Project → SEAP record by SMIS code / financing number / measure in SEAP text, 2026 records | **Yes**, by A, with the same rules we would write. Duplicate unless we do it better (bulk columns, more years) |
| Project → SEAP record for 2021–2025 (the PNRR's main spending years) and for 2014–20 cohesion | **No one** |
| 2007–13: SMIS in-project contracts with contractor CUIs | **No one** publishes it as a linked view |
| 2021–27 art. 49 lists with contractor names → ONRC by name | **No one** |
| Contractor → ONRC company data and financial statements | **Partly**: B has company pages with ONRC data and financial statements, and A has ONRC company data. Duplicate for the page, not for the chain |
| Contractor → ONRC administrators | Not found in either |
| Measured link coverage against a bar; Signal rules over the chain | **No one** |

## Official changes that could close the gap

- **ECA Special Report 14/2026** (6 May 2026) recommends that the Commission propose, in the next Financial Regulation revision, the publication of "information on all public and private beneficiaries, recipients, final recipients, contractors, and sub-contractors, including the amounts committed and paid down to the level of contractors" (Recommendation 1). It cites Bulgaria's public EU-funds portal, which lists contractors and subcontractors per project for all programmes, as feasible (Box 5).
- **Financial Regulation (EU, Euratom) 2024/2509, art. 38(1):** from 2028 the Commission must publish recipients, contractors, subcontractors and beneficiaries for shared-management funds, where sector rules require their collection (as summarised in ECA SR 14/2026, para. 25; I did not read the article text, **unverified**). If that happens for 2028–34 programmes, an official grant-to-contractor list would exist for future money, not for the PNRR or earlier cohesion periods.
- **Arachne+:** Member States must feed it data from 2028, but it stays closed to the public.

## Sources

- The civic projects' code, wikis and pull requests on GitHub. The URLs are kept off this public file under the map's Notes.
- [ECA Special Report 14/2026, RRF traceability and transparency](https://www.eca.europa.eu/ECAPublications/SR-2026-14/SR-2026-14_EN.pdf): paragraphs 10, 18–20, 25, 27, 55–59.
- [Anti-Fraud Knowledge Centre, "What is Arachne"](https://antifraud-knowledge-centre.ec.europa.eu/useful-tools/what-arachne_en).
- Kohesio public API, `https://kohesio.ec.europa.eu/api/projects/Q7417504?id=https://linkedopendata.eu/entity/Q7417504` (fetched 2026-12-02).
- Newsroom work: [Europa Liberă, PNRR education](https://romania.europalibera.org/a/afacerea-banilor-pnrr-educatie/33190017.html); [Europa Liberă, PNRR consultancy](https://romania.europalibera.org/a/consultanta-contracte-pnrr-top-10-firme/32412851.html); [G4Media / Info Sud-Est, PNRR digitalisation](https://www.g4media.ro/monopolul-digitalizarii-prin-pnrr-o-firma-abia-infiintata-a-luat-49-de-contracte-de-10-milioane-de-euro-in-mai-putin-de-doi-ani-in-85-din-cazuri-nu-a-avut-competitori-cine-este-omul-din-spate.html); [Spotmedia / Reporter de Iași, PNRR school minibuses](https://spotmedia.ro/stiri/eveniment/ancheta-reporter-de-iasi-unde-s-au-dus-banii-din-pnrr-s-au-cumparat-microbuze-scolare-la-pret-de-suv-de-lux-vandute-de-aceeasi-firma-de-casa-in-peste-60-din-judete); [Follow the Money et al., The Recovery Files](https://investigativejournalismforeu.net/projects/the-recovery-files-part-2/).
- [Fazekas & Tóth, "Corruption in EU funds?"](https://www.taylorfrancis.com/chapters/oa-edit/10.4324/9781315401867-14/corruption-eu-funds-mih%C3%A1ly-fazekas-istv%C3%A1n-j%C3%A1nos-t%C3%B3th); [OECD, Managing public procurement risks in Romania](https://www.oecd.org/en/publications/managing-public-procurement-risks-in-romania_5dfda60e-en.html).
- Not checked: the full text of FR 2024/2509 art. 38; whether civic project A runs a public site; ECA SR 06/2026's annex on Arachne in the RRF.
