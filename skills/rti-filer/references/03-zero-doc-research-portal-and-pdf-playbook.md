# Zero-Document Research, Portal Specs, PDF Assembly & Lifecycle Playbook

Operational playbook for `rti-filer` (`Section 6(1)` Initial RTIs, `Section 7(1)` 48-hour Life & Liberty applications, and `Section 19(1)` First Appeals). Every template uses generic placeholders (`<APPLICANT_NAME>`, `<USER_EMAIL>`, `<TARGET_AUTHORITY>`). Never hardcode personal information anywhere in skill artifacts.

## Table of Contents

1. [Autonomous Zero-Document Initial RTI Research Engine](#1-autonomous-zero-document-initial-rti-research-engine)
2. [Uploaded-Proof Collection, Gmail `view=pt` Links & Signature Recovery](#2-uploaded-proof-collection-gmail-viewpt-links--signature-recovery)
3. [Live Reverse-Engineered Portal Specs (`rtionline.gov.in`, State & Postal)](#3-live-reverse-engineered-portal-specs-rtionlinegovin-state--postal)
4. [Stage 1 & Stage 2 Drafting Architecture (7-Part Query Structure & Refutation Protocol)](#4-stage-1--stage-2-drafting-architecture-7-part-query-structure--refutation-protocol)
5. [Quicksand-Montserrat & Vector PDF Assembly (`< 950 KB`)](#5-quicksand-montserrat--vector-pdf-assembly--950-kb)
6. [Voice Matching & Draft Hygiene Verification](#6-voice-matching--draft-hygiene-verification)
7. [Second Brain Graph Schema & Anonymized Skeletons](#7-second-brain-graph-schema--anonymized-skeletons)

---

## 1. Autonomous Zero-Document Initial RTI Research Engine

When a user requests an Initial RTI **without uploading documents** (giving only a brief description, project/road/building/scheme name, or government authority):

1. **Search Connected Memory & Workspace First**: Query Second Brain (`list_recent`, `list_projects`, `brief`, `recall` hops=1), connected Gmail, and connected Google Drive for existing context on that project, geography, prior RTI lock numbers, or correspondence.
2. **Execute Targeted Live Web Research** across official Indian domains (`site:.gov.in`, `site:.nic.in`, `igod.gov.in`, `rtionline.gov.in`, `cag.gov.in`, `sansad.in`, `eprocure.gov.in`, state e-tendering portals):
   - *Target Custody & Section 4(1)(b)*: Identify exact parent Ministry/State Department, field unit (e.g., Regional Office [RO] vs Project Implementation Unit [PIU], PWD Division vs Municipal Ward, District Collectorate vs Tehsil), Nodal CPIO/SPIO, and First Appellate Authority (FAA) designation.
   - *Technical Codes, Tenders & Sanction Identifiers*: Pull exact Concession Agreements, Work Codes, Notice Inviting Tender (NIT) / Tender IDs, Bill of Quantities (BOQ) milestones, CPWD/IRC safety standards, Defect Liability Periods (DLP), CAG Audit Paras, or Parliamentary Starred/Unstarred QA replies.
   - *Fallback When Specific IDs Are Absent Online*: Anchor queries deterministically to verifiable geographical/administrative facts supplied by the user (NH number, Km chainage, ward number, school/hospital name, financial year) and demand the active Contract/Work Order/Concession ID as Point 1.
   - *Grievance & Compliance Trails*: Cross-check public CPGRAMS/Chief Minister's Office dashboards if public records are cited.
3. **Transform Findings Directly into Section 2(f) Demands**:
   - Every factual baseline (contract ID, IRC clause, sanction date, budget amount, defect liability obligation) becomes a date-bound certified record request (`"Certified copy of Measurement Book pages XX, Joint Inspection Report, and DLP Rectification Notice issued between <DATE_1> and <DATE_2>, or written confirmation of nil inspection and nil notice"`).
   - Where physical public safety hazards (sheared culvert, missing streetlights, unbarricaded excavation, contaminated water, hospital equipment failure, imminent collapse) are documented in user context or public records, invoke the **Section 7(1) 48-hour Life and Liberty proviso** upfront with objective location coordinates/timestamps.

---

## 2. Uploaded-Proof Collection, Gmail `view=pt` Links & Signature Recovery

### Chronological Evidence & SHA-256 Deduplication
- Read every user-uploaded document, order, notice, bill, or photo verbatim.
- Deduplicate all attached exhibits automatically via 12-char SHA-256 hash inside `scripts/build_rti_pdf.py` so duplicate scans never consume scarce `1 MB` upload space (explicitly failing if any named `--exhibits` path is missing unless `--allow-missing-exhibits` is passed).
- Convert image exhibits (EXIF-auto-rotated via `ImageOps.exif_transpose`) to upright A4 PDF pages cleanly while keeping front-matter Petition, Index, Section 63(4) BSA Certificate, and text-based exhibits **100% selectable native vector text**.

### Exact Gmail `view=pt` Printable Link Specification
When Gmail threads supply evidence (notices, grievance closures, CPIO/FAA correspondence, RTI Online receipts):
1. Retrieve all matching emails chronologically from earliest to latest.
2. Convert any hexadecimal Gmail thread ID (16 hex characters) into its unsigned **decimal thread ID** using Python (`int(hex_id, 16)`).
3. Emit a **numbered list placed outside any Markdown table** (pipe characters break clickable query strings in tables) pairing direct printable links with short sorted PDF filenames:
   1. Resolve account email dynamically at runtime (`<USER_EMAIL>`):
      `https://mail.google.com/mail/?authuser=<USER_EMAIL>&view=pt&search=all&permthid=thread-f:<DECIMAL_THREAD_ID>` -> Save as: `01_Authority_Notice_DDMonYYYY.pdf`
   2. Next thread -> Save as: `02_CPIO_Reply_DDMonYYYY.pdf`
4. Instruct the user: one click opens Gmail Print View directly so they save each PDF without inbox UI chrome.

### Handwritten Signature Crawl & Background Flattening
- Ask for a handwritten signature image first; if none is supplied and Google Drive / Second Brain is connected, search Drive (`signature`, `handwritten`, etc.) and visually inspect candidates to confirm authentic script match (never guess or hardcode personal Drive IDs inside public skill text).
- Pass the signature image to `scripts/build_rti_pdf.py --signature <path>`: the flattener auto-rotates EXIF metadata, caps signature dimensions to `720px`, and converts off-white/grey paper pixels into alpha transparency so it embeds inside Section 4 of `assets/rti_filing_template.html` without grey boxes. If no signature is supplied, remind the user to sign the printed PDF before filing.

---

## 3. Live Reverse-Engineered Portal Specs (`rtionline.gov.in`, State & Postal)

Verified against live `https://rtionline.gov.in/faq.php`, `guidelines.php`, `request/request.php`, `comman.js`, and official Citizen Manual `um_citizen.pdf` (29 pages):

| Rule / Field | Verified Portal Specification (`rtionline.gov.in`) | Mandatory Enforcement (`audit_rti_filing.py`) |
| :--- | :--- | :--- |
| **Jurisdiction Boundary** | Central Ministries, Departments, Apex Bodies, Central PSUs, & UT Central bodies ONLY. State Govt and NCT Delhi apps returned **without fee refund**. | Verify `Section 2(h)` Appropriate Govt before drafting portal steps. |
| **Inline Text Hard Cap** | `3,000` characters (`um_citizen.pdf` pp. 8 & 16; if longer, put complete petition in PDF Supporting Document & cite inside box). | Draft portal box strictly in **`2,750` to `2,980` characters** in `rtionline` mode so it fills maximum legal precision without overflow. |
| **Permitted Characters (Initial RTI)** | `um_citizen.pdf` p. 8: `A-Z`, `a-z`, `0-9`, space, newline, and **ONLY** `, . - _ ( ) / @ : & \ %`. *(Note: `guidelines.php` also mentions `?`, yet blocking `?` protects legacy validation & `Sec 2(f)` compliance).* | Strictly ban quotes (`"` `'`), semicolons (`;`), exclamation (`!`), brackets (`[` `]`), `?`, `*`, `=`, `+`, rupee glyph (write `Rs.`), em/en dashes, and zero-width chars. |
| **Permitted Characters (First Appeal)** | `um_citizen.pdf` p. 16: permits `?`. | Keep `?` disabled by default (`--allow-question-mark` required to opt in) to prevent accidental interrogative opinion wording. |
| **Supporting Document Attachment** | **PDF only**, maximum **`1 MB` (`1,048,576` bytes)**, **no blank spaces in filename**. Do **NOT** attach Aadhaar/PAN/Know Your Customer (KYC) unless Below Poverty Line (BPL) card proof. | Target **`<= 950,000` bytes**, uppercase stem **`<= 12` chars** (`[A-Z0-9]{1,12}.pdf`), 100% vector front matter, zero blank pages. |
| **Application Fee & Exemptions** | **Rs. 10** Initial RTI via Net Banking, Debit/Credit Card (Visa/Master/RuPay), UPI, or e-IPO; **Free for BPL** (`Rule 5` with BPL proof uploaded); **Rs. 0 (`Zero Fee`)** for First Appeal (`um_citizen.pdf` p. 16). | State exact fee route cleanly (`Rs. 10 Online` vs `BPL Exempt` vs `Rs. 0 First Appeal`). |
| **First Appeal Trigger Rules** | Auto-fills Request Registration No., Email, and Security Code (`um_citizen.pdf` p. 14). Blocked during the initial 30 days **if CPIO has not yet replied** (`faq.php`: wait full 30 days for deemed refusal, or 48h Life & Liberty expiry). Selects reason from **Ground for Appeal** dropdown (`Refused access`, `No response within time limit`, `Aggrieved by decision`, `Excessive fee charged`, `Incomplete/misleading/false information`). | Output the exact `Ground for Appeal` dropdown label cleanly in the final delivery report. |

### State RTI Portal & Offline Speed Post Routing
When the target Public Authority falls under a State Govt, Municipal body, State Police, Zilla Parishad, or an agency missing from `rtionline.gov.in`:
1. Route to the active official State RTI portal listed in `01-rti-act-dopt-and-state-corpus.md` (Section 4) if functional and covering that tier (e.g., `rtionline.maharashtra.gov.in`, `rtionline.karnataka.gov.in`, `rtionline.tn.gov.in`, `rtiwb.gov.in`).
2. Otherwise compile a complete **Offline Speed Post / Hand-Delivery Packet** using `--mode postal --allow-custom-filename` (where default length bounds automatically expand cleanly to `[250, 15000]` chars) and populate `{{POSTAL_HEADER_BLOCK}}` in `assets/rti_filing_template.html` with `From:`, `To: SPIO / FAA Designation + Office Address`, `Indian Citizenship Declaration`, and the exact state `Application Fee Instrument` clause (`IPO` / `DD` / `Court-Fee Stamp` / `Treasury Challan` / `BPL Certificate`).
3. Advise dispatch strictly via **India Post Speed Post with Tracking Receipt** (never ordinary unregistered post); delivery timestamp starts the 30-day / 48-hour statutory clock u/s 7(1).

---

## 4. Stage 1 & Stage 2 Drafting Architecture (7-Part Query Structure & Refutation Protocol)

### Stage 1: 7-Part Initial RTI Anti-Deflection Structure
Pick applicable parts so every Initial RTI fits `2,750-2,980` characters in `rtionline` mode (with fuller evidentiary details, exhibits, and Section 63(4) certificate inside the `< 950 KB` PDF):
1. **Identity, Jurisdiction & Urgency Lock**: Applicant citizenship, exact Public Authority, reference/work/complaint ID, and Section 7(1) Life & Liberty basis if triggered.
2. **Primary Record, Inspection & File Noting Demands (`Sec 2(f)` + `DoPT OM 1/20/2009-IR`)**: Specific date-stamped records, Measurement Books, DPRs, inspection logs, geo-tagged photos, circulars, calculation sheets, and recorded decisions (`Sec 4(1)(d)`).
3. **Officer Accountability & Written Delegation Demands (`Sec 4(1)(b)(ix)-(x)`)**: Names, designations, official contact details, and written delegation orders of decision-making officers and custodians (*Subhash Chandra Agarwal*).
4. **Custodian Transfer & Deemed-CPIO Safeguard (`Sec 6(3)` + `Sec 5(4)-(5)`)**: Pre-emptive 5-day partial transfer demand under *DoPT OM 10/2/2008-IR* identifying likely custodians and placing `Section 5(5)` notice on internal wings.
5. **Sample / Work-Inspection Right (`Sec 2(j)(i)` & `2(j)(iii)`)**: Where CPIOs might plead bulk diversion (`Sec 7(9)`), pre-select free 1st-hour physical inspection (`Rule 4`) and certified material/sample testing where physical works/water/food/roads are in issue.
6. **Written Non-Existence Alternative on Every Query**: Append `"...or confirm in writing that no such record/inspection/notice exists on file"` to every point so CPIO silence/evasion becomes an admission of administrative failure (*Vishwas Bhamburkar*).
7. **Statutory Exemptions, Severability & Timeline Shield (`Sec 7(6)`, `7(8)`, `8(2)`, `10(2)`, `22`, `24`)**: Concise 2-line closing statutory notice barring blanket redactions, invoking `Section 22` override, and preserving fee-free `Section 7(6)` rights.

### Stage 2: Point-by-Point CPIO-Reply Scrutiny Protocol (First Appeal)
Before drafting a Stage 2 First Appeal (`--stage first-appeal`):
1. Verify **30-day limitation u/s 19(1)** from actual receipt of CPIO reply or expiry of Section 7(1) deadline; include a concise **sufficient-cause delay condonation request u/s 19(1) proviso** if filing past Day 30.
2. Build the **5-Column Query-vs-Reply Scrutiny Table** inside Section 2 of `assets/rti_filing_template.html` by setting `{{S2_COL5_TH}}` = `<th style="width: 20%;">Targeted Relief</th>`:
   - Column 1: *Original RTI Point No. & Summary*
   - Column 2: *Verbatim CPIO Reply / Enclosed File Noting Claim*
   - Column 3: *Contradictory Primary Proof / Portal Record / Sibling Reply*
   - Column 4: *Exact RTI Act, DoPT OM & SC/HC Breach*
   - Column 5: *Targeted First Appeal Relief*
3. Diagnose the **exact breach category**: Total deemed refusal (`Sec 7(2)`), delayed reply forfeiting fee (`Sec 7(6)`), false `"not clear"` ignoring `Sec 5(3)`, improper non-speaking `Sec 8(1)` denial breaching `Sec 7(8)(i)` & *Bhagat Singh*/*B.S. Mathur*, omitted 5-day `Sec 6(3)` transfer (*DoPT OM 10/2/2008-IR*), blind `"post office"` forwarding (*J.P. Aggarwal*), missing-file excuse (*Vishwas Bhamburkar*), or `Sec 22` secrecy override breach.
4. Structure the **Mandatory Stage 2 First Appeal Prayer**:
   - Video-Conference (VC) / Audio Hearing before disposal (*DoPT OM 1/32/2013-IR*, *Maneka Gandhi*).
   - Point-wise Speaking Order within 30 days (max 45 days u/s `19(6)`, *Kranti Associates*).
   - Complete **free-of-charge disclosure u/s `7(6)`** (where CPIO breached 30d/48h/5d timeline) or signed point-wise non-existence declaration.
   - Express statutory notice preserving escalation under **Sections `18(1)`, `19(3)`, `19(8)(b)`, and `20(1)-(2)`** (Rs. 250/day penalty + disciplinary action).

---

## 5. Quicksand-Montserrat & Vector PDF Assembly (`< 950 KB`)

Every RTI/First Appeal PDF compiles strictly as selectable native vector text under `< 950,000` bytes (`<= 1 MB` portal limit):
1. **Front-Matter HTML Template (`assets/rti_filing_template.html`)**:
   - Four separate `@font-face` declarations (`Montserrat` `600`/`700`, `Quicksand` `400`/`700`, with clean sans fallbacks on systems lacking local fonts) so bold `<b>` labels never flatten into regular weight.
   - Full-bleed burgundy legal header (`--primary: #7A1C24`, `--accent: #1E3A5F`, `--text: #1F2937`, `--bg: #FFFFFF`) and concise `<= 8`-line table rows (`tr { break-inside: avoid; }`).
2. **HTML-to-PDF Rendering + Signature Flattening (`scripts/build_rti_pdf.py`)**:
   - Flattens paper background shading on signature PNG/JPG (EXIF-corrected, max `720px`) to clean RGBA transparency (`--signature`).
   - Compiles HTML via `weasyprint` or headless Chrome/Chromium/Edge (Linux, Windows, and macOS paths supported).
   - Deduplicates exhibit attachments by SHA-256 prefix and converts EXIF-normalized image exhibits to A4 Portrait pages without rasterizing front-matter pages.
3. **Vector Stream Compression (`scripts/vector_engine.py`)**:
   - Strips redundant TrueType hinting tables (`cvt `, `fpgm`, `prep`, `hdmx`, `VDMX`, `LTSH`, `PCLT`) via `fontTools` when over budget.
   - Applies token-safe sub-pixel Bezier quantization (`r2dec` 0.01 pt across front-matter pages, `r025` 0.25 pt across exhibit vector streams while keeping PDF text strings intact), consolidates identical streams/object streams, and runs `qpdf` normalization so the final PDF stays cleanly below `950,000` bytes.
4. **Visual Page-Fill Check**: Renders PNG previews at 2x scale (`--preview-dir`) verifying `>= 85%` fill on flowing front-matter pages and `>= 25%` on the concluding front-matter page, zero blank pages, and full selectable text extraction via `pypdf`.

---

## 6. Voice Matching & Draft Hygiene Verification

1. **Runtime Voice Matching**: Read the user's Voice Card or 3+ recent correspondence samples from connected Google Drive / Second Brain to match natural sentence length, paragraph rhythm, and direct tone. Never emit fabricated facts, dates, or citations.
2. **Mechanical AI-Slop & Prompt-Hygiene Gate**: `scripts/audit_rti_filing.py` (`BANNED_AI_SLOP_RE`, `STRUCTURAL_SLOP_RE`, `LEAKAGE_PHRASES`, `SUPERSEDED_STATUTE_RE`, `PAN_RE`, `AADHAAR_RE`) automatically blocks inflated AI adjectives/verbs, internal prompt/audit terminology, repealed statutory references (`Sec 65B`, `IPC`, `CrPC`), em dashes (`U+2014`), en dashes (`U+2013`), curly quotes, zero-width Unicode chars, and unmasked PAN/Aadhaar identifiers across portal text, draft prose, and compiled PDF text. Fix every reported `BLOCK` until the script exits `0`.

---

## 7. Second Brain Graph Schema & Anonymized Skeletons

### Mandatory Post-Run Memory Schema
When memory tools are available, write one verified entry inside the active case project and link sequentially:
- **Tags**: `["rti-initial" | "first-appeal", "<authority-slug>", "<stage-tag>", "<project-slug>"]`
- **Fields**: `stage`, `registration_no` (or `pending`), `public_authority`, `section_2h_tier`, `life_and_liberty` (`true`/`false`), `filing_mode` (`rtionline` | `state_portal` | `speed_post`), `locked_query_scopes`, `pdf_filename`, `pdf_sha256`, `exhibits_sha256`, `cutoff_date`.
- **Directional Links**: `new_entry -> part_of_project -> project_hub`; `first_appeal -> follows -> initial_rti`; `first_appeal -> caused_by -> cpio_refusal_entry`.

### Anonymized Template A: Stage 1 Initial RTI (`2,750-2,980` chars, `rtionline.gov.in` Safe ASCII)
```text
Sub: Application u/s 6(1) read with 48-Hr Proviso u/s 7(1) RTI Act 2005 - Ref <WORK_OR_COMPLAINT_ID> (<PUBLIC_AUTHORITY>)

Applicant: <APPLICANT_NAME>, Citizen of India. Matter relates to public safety hazard / public fund expenditure / statutory non-compliance regarding <SUBJECT_SUMMARY> under jurisdiction of <OFFICE_DESIGNATION>. Please supply certified copies of the following held/accessible records u/s 2(f) and 2(j) within 48 hours u/s 7(1) proviso (or 30 days ordinarily), or confirm non-existence in writing:

1. Works/Action Record & Inspection: Certified copy of sanctioned estimate, Work Order/Agreement No. <ID>, Measurement Book pages, Stage Inspection Reports, and geo-tagged compliance photographs recorded between <DATE_1> and <DATE_2>, or written confirmation that nil physical inspection was logged.

2. Lab/Quality & Safety Audit Compliance: Certified copy of material test results, safety audit observations under <APPLICABLE_MANUAL_OR_IRC_CODE>, and Defect Liability rectification notices issued to contractor/unit <UNIT_ID>, or confirm in writing that no test or rectification notice exists.

3. File Notings & Reasons u/s 4(1)(d): Certified copy of complete file notings (DoPT OM 1/20/2009-IR), official correspondence, and recorded reasons for action/inaction dated <DATE_3>, or confirm zero recorded reasons exist on file.

4. Accountable Officers u/s 4(1)(b)(ix)-(x): Statement giving official name, designation, and official email/office address of the sanctioning engineer, supervising officer, and inspecting official responsible for <SUBJECT_SHORT>, together with written delegation order, noting Supreme Court CPIO v Subhash Chandra Agarwal (2019).

5. Citizen Complaint Action Trail: Certified copy of Action Taken Report (ATR), site verification diary, and closure file noting for Grievance Ref <GRIEVANCE_ID>, or confirm no verification occurred prior to closure.

6. Custodian & Deemed CPIO Tracking: If any record is held by another division or public authority, transfer within 5 days u/s 6(3) and DoPT OM 10/2/2008-IR with tracking intimation, and record names of internal custodians notified u/s 5(4)-(5) RTI Act.

7. Inspection Alternative u/s 2(j)(i): Where any register exceeds standard copying volume u/s 7(9), intimate convenient inspection dates (first hour free under Rule 4) and list of severable folios u/s 10(2), noting Section 22 statutory override and Section 7(6) free-supply mandate upon delay. All uploaded exhibits carry SHA-256 verification inside attached <PDF_FILENAME>.pdf.
```

### Anonymized Template B: Stage 2 First Appeal (`2,750-2,980` chars, `rtionline.gov.in` Safe ASCII)
```text
Sub: First Appeal u/s 19(1) RTI Act 2005 against Impugned CPIO Order/Deemed Refusal in RTI Reg. No. <RTI_REG_NO> dated <RTI_DATE> (<PUBLIC_AUTHORITY>)

Appellant: <APPLICANT_NAME>, Citizen of India. Impugned CPIO Response: Order No. <CPIO_ORDER_OR_DEEMED> dated <CPIO_DATE> (received <REC_DATE>). Ground: Refused access / Incomplete misleading information / No response within statutory time limit. Appeal filed within 30 days u/s 19(1) (or with sufficient cause delay condonation u/s 19(1) proviso).

1. Statutory Timeline Default (Sec 7(1)/7(2)/7(6)): Parent RTI received on <RTI_DATE> suffered <DELAY_DAYS> days unexplained detention without timely Sec 6(3) 5-day transfer (DoPT OM 10/2/2008-IR) or Sec 7(1) disposal, rendering 100 percent disclosure mandatory free of cost u/s 7(6).

2. Unlawful Point-Wise Evasions: CPIO dismissed Points <POINTS_LIST> in a mechanical single-sentence template without supplying held file notings (DoPT OM 1/20/2009-IR), violating Sec 7(8)(i), DoPT OM 1/32/2013-IR, Kranti Associates (2010) 9 SCC 496, and J.P. Aggarwal v UOI (Del HC 2011) holding CPIOs cannot act as a mere post office.

3. Invalid Sec 8(1)(g)/(j) & 8(1)(d)/(e) Claims: CPIO withheld official names/inspection/audit sheets without proving specific harm under Bhagat Singh v CIC (Del HC 2007) or B.S. Mathur v PIO (Del HC 2011), defying Sec 4(1)(b)(ix)-(x), Sec 8(2) larger public interest, Sec 10(2) severability, and Supreme Court CPIO v Subhash Chandra Agarwal (2019).

4. Breach of Sec 5(3) & Sec 5(4)-(5) Duties: Instead of rendering reasonable assistance u/s 5(3) or calling records from field custodians u/s 5(4) (carrying Deemed CPIO liability u/s 5(5)), CPIO falsely closed points as unclear/not held without Sec 6(3) transfer or written non-existence proof (UOI v Vishwas Bhamburkar, Del HC 2013).

5. Unlawful Summary/Secrecy Shield (Sec 22): Internal guidelines or third-party vendor convenience cannot override transparency u/s 22 RTI Act 2005 (RBI v Jayantilal N Mistry (2016) 3 SCC 525). Onus to justify denial rests strictly on CPIO u/s 19(5).

Prayers before FAA u/s 19(1) & 19(6):
(a) Grant Appellant VC/audio hearing before final disposal (DoPT OM 1/32/2013-IR, Maneka Gandhi v UOI).
(b) Set aside impugned CPIO order and pass point-wise speaking order within 30 days u/s 19(6).
(c) Direct free point-wise certified supply u/s 7(6) covering all Points 1 to <N>, or direct signed point-wise non-existence confirmation with custody audit.
(d) Record notice of statutory default preserving remedies u/s 18(1), 19(3), 19(8)(b), and 20(1)-(2) (Rs. 250/day penalty & disciplinary action) against CPIO and Deemed CPIO(s). Attached indexed appeal PDF: <PDF_FILENAME>.pdf.
```

### Anonymized Template C: Offline Postal Initial RTI (`--mode postal`)
```text
From: <APPLICANT_NAME>, Citizen of India, <APPLICANT_POSTAL_ADDRESS> | Mobile: <MASKED_MOBILE> | Email: <USER_EMAIL>
To: The State Public Information Officer (SPIO), <OFFICE_DESIGNATION>, <PUBLIC_AUTHORITY_NAME>, <OFFICE_POSTAL_ADDRESS_PIN>
Date: <DD/MM/YYYY> | Dispatch Mode: India Post Speed Post

Subject: Application u/s 6(1) of the Right to Information Act, 2005 (Fee Enclosed: <IPO / DD / Court-Fee Stamp / BPL Proof No.>)

Sir / Madam,

1. I, <APPLICANT_NAME>, Citizen of India, respectfully request certified copies of the following held/accessible public records u/s 2(f) and 2(j) within 30 days u/s 7(1) (or 48 hours u/s 7(1) proviso if life/liberty urgency applies), or written confirmation of non-existence:
(Insert itemized records with exact dates, Work IDs, and custodian references u/s 4(1)(b), 5(4)-(5), 6(3), 7(6), 10(2), and 22.)

2. Statutory Fee Declaration: Application fee of Rs. <STATE_FEE> via <IPO No. / DD No. / Court-Fee Stamp affixed / Treasury Challan / BPL Certificate> is enclosed (or BPL fee exemption claimed under Rule 5 / applicable State Rules u/s 27(2)). Kindly furnish information to the address above and intimate FAA name, designation, and postal address u/s 7(8)(iii).

Place: <APPLICANT_CITY>
Signature: <Handwritten Signature>
(<APPLICANT_NAME>)
```
