# Do SEAP notice pages say which EU project a contract is for?

Research for [#372](https://github.com/george-vrancianu/grivei.ai/issues/372), a child of the map [#361](https://github.com/george-vrancianu/grivei.ai/issues/361). Follows [#363](https://github.com/george-vrancianu/grivei.ai/issues/363) ([Bridge A findings](https://github.com/george-vrancianu/grivei.ai/blob/research/bridge-a-measurement/docs/research/bridge-a/findings.md)), which found that from 2023 the bulk Contracte and award-notice files carry no EU-funds column and no free-text title.

Investigated 2026-12-02 against the public SPA bundle and about 200 live `api-pub` requests. Requests were sequential, at least 2 s apart, with a generic User-Agent and `Referer: https://e-licitatie.ro/pub`. The API is undocumented, so everything below is observed behaviour. Facts only; whether to act belongs to "Go or no-go: does the chain hold?".

## Answer in brief

1. **Yes. The award notice detail carries an EU-funds section, per lot.** `GET /api-pub/C_PUBLIC_CANotice/get/{caNoticeId}` is the call the public notice page (`/pub/notices/ca-notices/view-c/:id`) makes. Every lot in `caNoticeEdit_New.section2_New.section2_2_New.descriptionList[]` has:
   - `isEUFunded` (the flag);
   - `sysEuropeanFund` (`{id, text}`, the programme from a fixed list, e.g. id 1011 "Planul National de Redresare si Rezilienta – PNRR");
   - `euProject` and `communityProgramReference` (free text, identical in all 140 flagged lots sampled);
   - `sysFinancingType` (e.g. "Program / Proiect", "Fonduri bugetare").

   The same call works for SCNA (type 18). Concessions (type 16) answer on `PC_PUBLIC_CANotice/get/{id}`, types 13/20 on `RFQ_PUBLIC_CANotice/get/{id}`. The contract rows (`GetCANoticeContracts`, `GetContractView`) carry **no** EU fields, but they carry the lot number(s), so a contract inherits its lot's EU fields. The participation notice (CN) view (`PUBLICCNotice/getPubCNoticeView`) is a thin header with no EU fields; I did not get its lot list to answer.
2. **How often it is filled (145 award notices, 6 PNRR-beneficiary buyers, 2023–2026):**
   - The flag is set (true or false) on **144/145** notices. No notice mixed flags across lots.
   - Flag = yes on **75/145**: 33 of the 84 random picks (39%), 42 of the 61 highest-value picks (69%).
   - When the flag is yes, the programme is named on 72/75 and the project text is non-empty on 73/75.
   - The project text **names a specific project, or carries a project code**, on about **49/75 (65%)**. The rest (about 26) only restate the funding source ("PNRR si buget local", "Sursa de finanţare este identificata din fonduri externe nerambursabile prin Programul Transport…").
   - PNRR is the programme on 25 of the flagged notices. Only 1 of the 70 unflagged notices mentions the PNRR anywhere in its body.
3. **A 2023–2026 national backfill is about 125 k requests:** one detail GET per distinct award notice cited by the bulk Contracte and "fără anunț" files (**123,434 notices**, 2023-01 to 2026-09), plus about 1.5–3 k national day-list calls to resolve codes to ids. A detail call took 0.92 s median (p90 1.1 s) and returned 28 KB median (max 146 KB). At the crawl's pace (0.35 s between request starts, sequential) that is **about 45 h and 3.5–4 GB raw**; at 2 s spacing about 70 h. Keeping it current costs about 750 detail calls a week.

## 1. Where the EU-funds section lives

**The SPA.** In `app-pub?v=KEofz3…`, the route `/pub/notices/ca-notices/view-c/:id` loads `/views/pub/notices/ca-notice/view-c/view.min.js`, which calls `api.PUBLIC_C.Get(id)`. `/views/pub/notices/ca-notice/service.min.js` defines that as `GET api-pub/C_PUBLIC_CANotice/get/{id}` (and `get_v1/{id}` for legacy version-1 forms; none of the 145 sampled notices was version 1). The same file has `PC_PUBLIC_CANotice`, `DC_PUBLIC_CANotice` and `RFQ_PUBLIC_CANotice` with the same `get/{id}` shape.

**The response.** Example: `CAN1159876` (CNAIR, `caNoticeId` 100597162, 35 KB, 0.9 s). Lot 1:

```json
"isEUFunded": true,
"euProject": "Reabilitarea podului de la Borcea A2, km 149+680",
"supplementaryInformation": "Sursa 13 - Proiecte cu finantare din fonduri nerambursabile, aferente perioadei de programare bugetara a UE 2021 -2027 PT.",
"sysEuropeanFund": {"id": 1012, "text": "Programul Operational Transport POT 2021-2027"},
"sysFinancingType": {"id": 4, "text": "Program / Proiect"},
"communityProgramReference": "Reabilitarea podului de la Borcea A2, km 149+680",
"noticeLotID": 103294275, "lotNumber": "1"
```

These are the eForms "EU funds" fields of the award notice, kept per lot. Each lot also has its own `supplementaryInformation`.

**Contracts link to lots, not to the EU fields.**
- `POST /api-pub/C_PUBLIC_CANotice/GetCANoticeContracts` (the crawl's call) returns per contract `contractNo`, `contractDate`, a free-text `contractTitle`, `lotsNoCaption` ("1") and the winners. No EU fields.
- `GET /api-pub/C_PUBLIC_CANotice/GetContractView/?contractId={caNoticeContractId}` returns `contractLotList[]` with `lotId` (= the notice's `noticeLotID`), `lotNo`, title and description. No EU fields.
- The bulk Contracte rows carry `NUMAR_ANUNT_ATRIBUIRE` and `NUMAR_LOT`, so a bulk row joins to a lot by (notice code, lot number) without the contract calls.

**Side facts.**
- The award-notice **list** (`NoticeCommon/GetCANoticeList`) already returns a free-text `contractTitle` per notice, which the 2023+ bulk files lack.
- The list **cannot filter on EU funding**. The public CAN list UI sends no EU filter, and adding `sysEuropeanFundId: 1011`, `isEuProgrRelated: true` or `isEUFunded: true` to a national one-day query (2025-11-11) returned the same 296 rows as without. (The SPA sends `isEuProgrRelated`/`sysEuropeanFundId` only for the participation-notice list, and `isEuFunded` for the DA and DAN lists.) So the EU share can't be pulled out by a cheap list query; every notice detail must be fetched.
- The participation notice: `GET /api-pub/PUBLICCNotice/getPubCNoticeView/?cNoticeId=…` returned only a header (number, title, CPV, deadline, `hasEformsDocuments: true`). Its lot list (`getAllLots_v2`) answered `total 0` or HTTP 400 to my guessed bodies. Not resolved; the award notice already has the fields.

## 2. Fill rate on PNRR-flagged buyers

**Sample.** Six buyers that are PNRR beneficiaries in the MIPE dashboard snapshot of 2026-10-15 (projects, contracted value):

| Buyer (SEAP id) | PNRR projects | Award notices 2023–2026-11 | Sampled |
|---|---|---|---|
| CNAIR (1907) | 40, RON 27.7 bn | 2,618 | 32 |
| CFR SA (472) | 9, RON 15.8 bn | 241 | 32 |
| Municipiul Cluj-Napoca (1226) | 48, RON 0.66 bn | 266 | 32 |
| Municipiul Iași (2000) | 30, RON 0.72 bn | 195 | 32 |
| Comuna Iordăcheanu (5139) | 1, RON 2.2 M | 5 | 5 |
| Comuna Ineu, Bihor (11655) | 4, RON 2.8 M | 12 | 12 |

Per buyer and year, the 3 highest-value notices plus 5 random others (seed 372), all if fewer: 145 notices (106 CAN, 36 SCNA, 2 type 20, 1 PCA), 243 lots. All 145 detail calls succeeded.

**Results (notices; a notice counts as flagged if any lot is):**

| Buyer | Sampled | Flag present | Flag = yes | yes, random picks | yes, top-value picks | PNRR as programme |
|---|---|---|---|---|---|---|
| CNAIR | 32 | 31 | 15 | 3/20 | 12/12 | 5 |
| CFR SA | 32 | 32 | 15 | 6/20 | 9/12 | 1 |
| Mun. Cluj-Napoca | 32 | 32 | 19 | 11/20 | 8/12 | 9 |
| Mun. Iași | 32 | 32 | 18 | 10/20 | 8/12 | 5 |
| Com. Iordăcheanu | 5 | 5 | 4 | n/a | 4/5 | 2 |
| Com. Ineu | 12 | 12 | 4 | 3/4 | 1/8 | 3 |
| **Total** | **145** | **144** | **75** | **33/84** | **42/61** | **25** |

By publication year, flag = yes: 2023 14/35, 2024 25/41, 2025 17/33, 2026 19/36.

**Field completeness when flag = yes (75 notices, 140 lots):**
- `sysEuropeanFund` named: 72/75 (3 null, all with a project text).
- `euProject` non-empty: 73/75 (2 empty, both Iași, one with PNRR as programme).
- No unflagged lot had a programme or project filled.
- Programmes seen (lots): PNRR 68, POIM 16, "Alte programe/proiecte" 13, POR 12, POT 2021–27 7, POS Transport 7, PT 2021–27 6, PR Nord-Est 3, and one each of POCA, PNDR, PR Nord-Vest, PR Sud Muntenia, cross-border cooperation.
- The "Alte programe/proiecte" lots are mostly CEF, the Modernisation Fund and "Școli verzi".

**How specific the project text is (75 flagged notices, read by hand):**
- **About 49 name a project, an investment, or carry an identifier.** Examples:
  - CNAIR `CAN1095211`, PNRR: "AUTOSTRADA FOCSANI - BACAU" (dashboard: C4-I3 "Autostrada A7, secțiunea Focșani - Bacău");
  - CNAIR `SCNA1121079`, PNRR: "AMENAJARE SENS GIRATORIU DN 2, KM 21+900, INTERSECȚIE CU DC 29 … SINDRILITA" (dashboard: C4-I5 contract 64, same title);
  - Iași `SCNA1090074`: "… in cadrul PNRR COD PROIECT C5-A3.1-150";
  - Iași `CAN1156820`: "… contract nr. 119DOT/2023 (cod final de înregistrare: F-PNRR-Dotari-2023…";
  - Ineu `SCNA1107117`: "PNRR Dotari-2023- 1359";
  - Iordăcheanu `SCNA1105087`: "PNRR/2022/C10 … proiectului „Asigurarea de sisteme TIC în U.A.T. COMUNA IORDACHEANU";
  - Iași `CAN1170424`: "REABILITARE LINII DE TRAMVAI BCU-TRIUMF … SMIS 352155".
- **About 26 only restate the funding source.** CFR SA mostly writes "Sursa de finanţare este identificata din fonduri externe nerambursabile prin Programul Transport…" or the PNRR railway component in general. Cluj-Napoca often writes "PNRR si buget local" or just "Planul National de Redresare si Rezilienta – PNRR".
- CNAIR names the motorway or road, not the dashboard's section or lot. Its PNRR projects are listed by section and lot (e.g. "Autostrada A7, secțiunea Bacău-Pașcani, Lot 1…"), so the text narrows to a project family, not always one row.
- 14/75 carry a machine-readable id (SMIS, `C5-A3.1-150`, `PNRR/2022/C10`, `F-PNRR-Dotari-2023-…`, a financing-contract number).

**Caveats.**
- Six buyers, 145 notices: a sample, not a census. Top-value picks are over-represented by design. The random picks are the closer estimate of the share of notices flagged.
- The flag is the buyer's declaration. One CFR SA notice (`CAN1091741`, Cluj–Oradea electrification, a PNRR C4-I1 project in the dashboard) is flagged with programme "Alte programe/proiecte" and a text saying the objective is in the PNRR. The programme field alone would miss it.
- CFR SA has four type-3 notices numbered without a prefix (`181353`, `178201`, `180510`, `189631`). They answered on the same call.

## 3. Cost of a 2023–2026 national backfill

**What has to be fetched.** One detail call per distinct award notice. The archived bulk files cite this many distinct notice codes in `Numar anunt atribuire` (Contracte plus "fără anunț"; the fără-anunț files for 2023Q2 and 2025Q4 are not in the archive):

| Year | CAN | SCNA | PCA | Total |
|---|---|---|---|---|
| 2023 | 22,326 | 15,525 | 397 | 38,248 |
| 2024 | 22,413 | 16,737 | 251 | 39,401 |
| 2025 | 21,600 | 14,520 | 150 | 36,270 |
| 2026 (Q1–Q3) | 18,911 | 9,614 | 962 | 29,487 |
| **Total distinct** | | | | **123,434** |

Q4 2026 adds about 10 k. The national day lists return more rows than this, 225–407 per weekday on seven sampled days (2023-03-14 to 2026-10-13), because they include notices without contract rows.

**Requests.**

| Step | Requests |
|---|---|
| Resolve code → `caNoticeId` and type: national `GetCANoticeList` per publication day, `pageSize 1000` (one day is well under the 3,000 cap), joined on `noticeNo` | ~1.5–3 k |
| Detail `…_PUBLIC_CANotice/get/{id}` per notice | ~123 k |
| Contract calls | 0: the bulk row's (notice code, lot number) picks the lot |
| **Total** | **~125 k** |

Alternatively, resolve each code with `GetCANoticeList` filtered on `number` (one call per code). That doubles the total to about 250 k. The day list filters on the notice's current state date, so a notice modified later sits under its newer date (1 in 294 in the #30 sample). The per-code lookup is the fallback for those.

**Time and volume.**
- Detail call: 0.92 s median, 1.1 s p90, 2.3 s max; 28 KB median, 33 KB mean, 146 KB max (a 27-lot notice).
- At the crawl client's pace (`DELAY = 0.35` s between request starts, plus the response time, sequential): about 1.3 s each, so **about 45 h**. At 2 s spacing: about 70 h.
- Raw volume: about 3.5–4 GB of JSON (123 k × 28–33 KB).
- Ongoing: about 38 k notices a year, about 750 a week, so about 750 detail calls a week on top of the national award-notice crawl.

## Sources

- e-licitatie.ro public SPA, fetched 2026-12-02:
  - `https://e-licitatie.ro/pub` and `/app-pub?v=KEofz3XYcPN18N6ksFkq2x81KaIcnF96CAXAvkV4EBs1` (routes, list `search()` bodies, EU filters);
  - `/views/pub/notices/ca-notice/service.min.js` (`C_PUBLIC_CANotice`, `PC_`, `DC_`, `RFQ_` APIs: `get/`, `get_v1/`, `GetCANoticeContracts`, `GetContractView/`);
  - `/views/pub/notices/ca-notice/view-c/view.min.js`, `…/SectionContainer.min.js`;
  - `/views/pub/notices/c-notice/service.min.js`, `…/c-notice/view/view-v2.min.js` (`PUBLICCNotice`).
- Live `api-pub` responses, 2026-12-02: about 200 requests (145 notice details, 24 per-buyer lists, buyer lookups, filter and volume checks).
- MIPE PNRR dashboard snapshot `20261015-progres_tehnic_proiecte.json.gz` (buyer selection, project titles).
- Archived data.gov.ro bulk files `seap/bulk/{contracte,fara-anunt}` 2023Q1–2026Q3, read with `watchdog/pipeline/bulk/readers.py`.
- Repo: `watchdog/pipeline/crawl/client.py` (`DELAY`, headers), `watchdog/connectors/seap_harvest.py` (`GetCANoticeContracts` body).
- Prior research: `research/elicitatie-national-queries`, `research/no-publication-backfill`, `research/bridge-a-measurement`.
