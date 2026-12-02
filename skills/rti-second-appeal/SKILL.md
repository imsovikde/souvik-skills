---
name: rti-second-appeal
description: "Draft, verify, and assemble Second Appeals (Section 19(3)) and Complaints (Section 18(1)) under Rule 8 of the RTI Rules, 2012 and Regulation 10 of the CIC Management Regulations, 2007 for dss.cic.gov.in (Central Information Commission) and all State Information Commissions across any Indian public authority under Section 2(h). Enforces the auto-fetch First Appeal Registration Number protocol, 460 to 490 word NIC ASCII portal gate, zero-new-queries maintainability lock, Sec_Appl.pdf (strict PDF 1.4 under 4.5 MB) with Part 1 plain signature vs Part 2 dated Self-Attested external proofs, advance-service emails, Second Brain lineage tracking, and Indian legal verification."
---

# Universal RTI Second Appeal & Complaint Engine (CIC & State Information Commissions)

End-to-end appellate skill for **Section 19(3) Second Appeals** and **Section 18(1) Complaints** read with **Rule 8 of the Right to Information (RTI) Rules, 2012** and **Regulation 10 of the Central Information Commission (Management) Regulations, 2007** on **`dss.cic.gov.in`** (Central Information Commission [CIC]) and before all **State Information Commissions (SICs)** across India. Bundles its statutory legal-verification rules, Quicksand-Montserrat external proof assembly, vector stream compression, and deterministic Python PDF-1.4 validation so every deliverable compiles standalone.

*For filing a new Initial RTI (`Section 6(1)`) or First Appeal (`Section 19(1)`), use `rti-filer`.*

## Supreme User Instruction Override

Any explicit instruction supplied by the user at trigger time (specific Central Public Information Officer [CPIO] / First Appellate Authority [FAA] contradictions, targeted Section 18/19(8)/20 reliefs, custom external exhibits, SIC state rule adaptations, or companion correspondence) overrides default workflow steps in this skill. Supported CLI overrides include `--mode cic|sic`, `--min-words` / `--max-words`, `--stamp-rule-label`, and `--allow-raw-pii`. If a requested instruction conflicts with a hard statutory maintainability bar (such as introducing brand-new Section 6(1) information requests inside a Section 19(3) appeal, conflating a Section 19(3) appeal with an incompatible Section 18(1) disclosure-bar caption under *CIC v. State of Manipur*, or filing past 90 days without a Section 19(3) proviso condonation application) or violates a portal ceiling (`dss.cic.gov.in` 500-word limit, plain National Informatics Centre [NIC] ASCII rules, or 5 MB upload limit), state the exact conflict in 1 to 3 concise sentences, show the valid appellate alternative, and proceed once aligned.

## How to Use

### Trigger Scenarios
1. **Central CIC Second Appeal (`dss.cic.gov.in`)**: Escalating an impugned FAA order, selective/redacted disposal, or deemed FAA refusal after 45 days u/s `19(6)` within 90 days u/s `19(3)` against any Central Ministry, National Highways Authority of India (NHAI), Reserve Bank of India (RBI), Public Sector Undertaking (PSU), Regulatory Body, Central University, or Union Territory public authority (including National Capital Territory [NCT] of Delhi). Uses `Section 19(3)` disclosure relief alongside `Section 7(6)` free supply, `Section 19(8)(b)` detriment compensation, and `Section 20(1)-(2)` penalty/disciplinary requests directly within the appeal.
2. **State Information Commission (SIC) Appeal**: Preparing a physical Speed Post or state-portal Second Appeal (`Section 19(3)`) against any State Government department, Municipal Corporation, Panchayat, State Police unit, State PSU, or Utility under State RTI Rules u/s `27(2)`.
3. **Standalone Section 18(1) Complaint**: Seeking direct Commission inquiry u/s `18(2)-(4)`, Rs. 250/day penalty u/s `20(1)` (up to Rs. 25,000), and disciplinary recommendation u/s `20(2)` for obstruction, refusal of application, missing-record suppression, or malafide default (without seeking Section 19(3) disclosure orders per *CIC v. State of Manipur*, (2011) 15 SCC 1).

### Prerequisites & Runtime Dependencies
- **Central Auto-Fetch Details**: Disposed First Appeal Registration Number, Email ID used in First Appeal, and Date of Filing First Appeal (for `dss.cic.gov.in` auto-fetch). If the original RTI was offline/postal or SIC-routed (`hasAppealNumber=no`), collect Initial RTI, CPIO reply, First Appeal, and FAA order PDFs plus applicant ID proof for manual upload.
- **External Supporting Proofs (Optional)**: Sibling CPIO disclosures, Gmail correspondence (`view=pt` print PDFs), postal tracking receipts, inspection registers, or bank/contractor records.
- **Handwritten Signature (Optional)**: Uploaded image or Google Drive search (`build_second_appeal_pdf.py` strips paper background cleanly; if omitted, instruct the user to sign the printed Part 1 pages and Part 2 margins manually before submission).
- **Local Toolchain**: Python 3.10+ with `pypdf` and `pillow` (strictly required for `%PDF-1.4` assembly, verification, and EXIF-safe image proofs), plus `weasyprint` or Chrome/Chromium/Edge for HTML-to-PDF compilation. Optional `pypdfium2` renders PNG inspection previews and optional `pikepdf`/`fontTools`/`qpdf` tighten `%PDF-1.4` file size. Fail loudly if `pypdf` or HTML renderer is absent.

### Critical Portal Auto-Fetch Protocol (`dss.cic.gov.in`)
Ask for the **Disposed First Appeal Registration Number** first whenever handling a Central RTI Online matter. When `"Yes"` is selected for `"Do you have First Appeal Registration No.?"` on `dss.cic.gov.in` alongside the applicant's **Email ID used in First Appeal** and **Date of Filing First Appeal**, the CIC portal **auto-fetches** four core records from `rtionline.gov.in`:
1. Initial RTI Application
2. CPIO Reply (if uploaded)
3. First Appeal
4. First Appellate Authority (FAA) Order (if uploaded)

**Mandatory Rule:** Never instruct the user to upload those four core auto-fetched records separately for Central `rtionline.gov.in` matters. Output the **Disposed First Appeal Registration Number** on **Line 1** of the final deliverable for instant copy-paste, paired with exact `dss.cic.gov.in` dropdown values (`Prayer or Relief Sought`, `Response of CPIO`, `Date of CPIO Reply`, `Response of FAA`, `Date of Order`) and a single combined upload file **`Sec_Appl.pdf`** placed under **Add Additional Document**. *(Exception: For offline/postal RTIs or `hasAppealNumber=no` SIC appeals lacking auto-fetch, guide the user explicitly through manual upload slots `Copy of RTI Application*`, `Copy of First Appeal`, `Copy of CPIO Reply`, `Copy of Order`, and `ID Proof*`).*

### Deliverables Produced
1. **Top Copy-Paste Header**: Disposed First Appeal Registration Number on Line 1 + exact `dss.cic.gov.in` dropdown table (or SIC Cause Title & State Rules enclosure checklist).
2. **Portal Summary (`460` to `490` Words)**: Plain NIC ASCII (strictly under `500` words counted via whitespace tokens, zero `&`, zero `₹`, zero quotes `"` `'`, zero `;`, zero new RTI queries).
3. **Single Compliant PDF (`Sec_Appl.pdf`, strict `%PDF-1.4`, `< 4.5 MB`)**: Upright Portrait A4, zero `/ObjStm` or `/XRef` object streams, zero encryption:
   - **Part 1 (Main Petition)**: Classic black-and-white Serif court petition (`assets/cic_petition_template.html` or `assets/sic_petition_template.html`) signed plainly (`<APPLICANT_NAME> / <DD/MM/YYYY>`) with **NO** `"Self-Attested"` label anywhere on Part 1 pages.
   - **Part 2 (External Supporting Proofs Only)**: Relevance-filtered proofs outside the 4 auto-fetched RTI Online records scaled above the opaque bottom stamp band and stamped `Self-Attested` + handwritten signature + `<APPLICANT_NAME> | Date: <DD/MM/YYYY>` on every proof page.
4. **Standalone External Proof PDFs (`assets/proof_exhibit_template.html`)** + **Gmail `view=pt` Print Links** + **Regulation 10 / State Advance-Service Email** + **Second Brain Sync Receipt**.

---

## Bundled Reference Library

Read these three dedicated Second Appeal references cleanly before drafting or modifying templates:
- `references/01-second-appeal-statutory-and-rules.md`: Sections `18(1)-(4)`, `19(3)-(10)`, `20(1)-(2)`, `22`, `23`, `24` (Schedule II provisos), `27`, `28` of the RTI Act, 2005; RTI Rules 2012 Rules 8 to 15 (accurate **Rule 8** enclosures, **Rule 9** return of appeal, **Rule 10** hearing/format shield, **Rule 11** inquiry/affidavit decision powers); Regulation 10, CIC (Management) Regulations, 2007 (*CIC v. DDA*, 2024 INSC 513); chronological Department of Personnel and Training (DoPT) Office Memoranda (OMs); 90-day limitation & condonation rules; all 28 States & 8 UTs SIC filing channels; and the Zero-New-Queries Maintainability Lock.
- `references/02-sc-hc-cic-precedents-and-evasion-refutations.md`: Complete Supreme Court (SC), High Court (HC), and Full-Bench CIC precedent compendium; Section 22 statutory override doctrine; Missing-Record Sworn Affidavit jurisprudence; Administrative-Law Doctrines & Latin Maxims; Deemed-CPIO `Section 5(4)-(5)` & `"post office"` CPIO accountability (*J.P. Aggarwal*); 7-pattern CPIO and FAA Evasion Refutation Matrix; and 6-Column 3-Stage Chronological Breach Audit Table specification.
- `references/03-portal-onefile-and-pleading-playbook.md`: Reverse-engineered `dss.cic.gov.in` schema, live dropdown & auto-fetch workflow, `460-490` word NIC ASCII gate, `Sec_Appl.pdf` `%PDF-1.4` two-pass Index/Schedule build (`--mode assemble`), SIC petition mode, Quicksand-Montserrat standalone proof builder (`--mode build-proof`), Gmail `view=pt` links, Central & State Advance-Service email templates, voice-matching draft hygiene rules, and Second Brain appellate graph schema.

---

## Mandatory Second Brain Lifecycle Protocol

1. **Pre-Draft Recall Gate**:
   - Run `list_recent`, `list_projects`, `brief`, and `recall` (with `hops=1`) for the case project, Initial RTI and First Appeal records, `[NON-DUPLICATION-RTI-LOCK]`, `[MASTER-RTI-MAP]`, prior CPIO/FAA contradictions, user identity profile, and Voice Card.
   - Always call `get(id)` in full on truncated memories before quoting or drafting.
2. **Maintainability & Limitation Gate**:
   - Cross-check every relief claimed against the recalled **Initial RTI** verbatim query list so **zero new RTI points** slip into Part 1 or the 500-word box. Separate any newly emerged query into a fresh `rti-filer` Section 6(1) task.
   - Compute exact `90-day` limitation expiry under `Section 19(3)` from FAA Order receipt date (or 45-day FAA statutory expiry u/s `19(6)`), drafting a verified sufficient-cause condonation application u/s `19(3)` proviso whenever 90 days have passed.
3. **Post-Build Storage & Directional Graph Linking**:
   - Store/update the `SECOND_APPEAL` entry sequentially with: Disposed First Appeal Reg. No., Initial RTI Reg. No., target Commission (`CIC` or named `SIC`), 90-day limitation expiry, CIC Diary/Appeal No. once assigned, Advance-Service recipient emails/postal tracking & date, Part 1 / Part 2 page spans, `Sec_Appl.pdf` SHA-256 hash, and included external proof hashes.
   - Link directionally: `second_appeal -> part_of_project -> case_hub`; `second_appeal -> follows -> first_appeal -> follows -> initial_rti`; `second_appeal -> caused_by -> faa_order_entry`.
4. **When Memory Tools Are Unavailable**: State clearly that automated memory lookup/logging was skipped, verify lineage directly from uploaded Stage 1/2 records, and document the manual scope.

---

## End-to-End Execution Workflow

### Phase 1: Registration Capture, Gmail History & Signature Prep

1. Collect the **Disposed First Appeal Registration Number** first (for Central online matters), together with Initial RTI, CPIO reply, applicant submissions, First Appeal, FAA Order, and external proof files.
2. Retrieve connected Gmail correspondence chronologically; emit clean printable `view=pt` links in a numbered list outside Markdown tables when email threads must be attached as Part 2 proofs (if Gmail is unavailable, instruct user how to save email threads directly as print PDFs).
3. Obtain handwritten signature via upload or connected Google Drive search, inspect script accuracy, and pass to `build_second_appeal_pdf.py --signature`.
4. Load user Voice Card or writing samples, drafting restrained constitutional/appellate prose free of AI-slop terms, em dashes (`U+2014`), en dashes (`U+2013`), curly quotes, or workflow leakage.

### Phase 2: 6-Column Chronological Audit, Precedents & 500-Word Portal Summary

1. Construct the **6-Column 3-Stage Chronological Breach Matrix** inside Part 1 (`Pt.` | `Original Sec 6(1) Demand` | `CPIO Reply & Defect` | `First Appeal Ground` | `FAA Order & Breach` | `Sec 19(3) / 19(8) / 20 Relief`).
2. Deploy binding precedents (*Subhash Chandra Agarwal*, *Jayantilal N. Mistry*, *Girish Mittal*, *Aditya Bandopadhyay*, *Kranti Associates*, *Royappa*, *Maneka Gandhi*, *Bhagat Singh*, *B.S. Mathur*, *J.P. Aggarwal*, *Vishwas Bhamburkar*, *Mujibur Rehman*) and `Section 22` override accurately against CPIO and FAA excuses.
3. Compress the core chronology, CPIO/FAA legal breaches, `Section 20(1)-(2)` penalty demand, `Section 19(8)(b)` compensation basis, and statutory prayers cleanly into **`460` to `490` words** in plain NIC ASCII (zero `&` -> write `and`, zero `₹` -> write `Rs.`, zero `|`, `<`, `>`, `;`, `"` `'`, brackets, backslashes, or non-ASCII glyphs).

### Phase 3: 5-Stage Independent Adversarial Audit Cycle & Two-Pass Assembly

Before emitting any final Second Appeal packet, execute this 5-stage audit cycle (via isolated reviewer subagents where available, or strict independent review passes in single-context hosts):
1. **Stage 1 - Fact and Statutory Reconciliation**: Reconcile Initial RTI, CPIO reply, First Appeal, FAA order, dates, exhibits, Second Brain locks, and verified statutes.
2. **Stage 2 - CPIO Refusal Stress-Check**: Challenge every chronological claim and statutory default citation (`Sec 5(3)`, `5(4)-(5)`, `6(3)`, `7(1)`, `7(6)`, `7(8)(i)`, `8(1)-(2)`, `10(2)`) as respondent CPIO counsel.
3. **Stage 3 - First Appellate Authority Stress-Check**: Test FAA order refutations (`Sec 19(5)`, `19(6)`, `4(1)(d)`, *Kranti Associates*, *DoPT OM 1/32/2013-IR*, *audi alteram partem*) for airtight rebuttal.
4. **Stage 4 - Commission Maintainability Check**: Enforce strict **Section 19(3) Maintainability** (0 new queries, 90-day limitation / condonation math, Rule 8 Index + Verification + Section 63(4) Bharatiya Sakshya Adhiniyam [BSA], 2023 Part A Certificate + Regulation 10 Advance-Service Declaration, and pure appeal/complaint track matching *CIC v. State of Manipur*).
5. **Stage 5 - Portal & PDF-1.4 Format Verification**:
   - Build any raw HTML exhibits first with `--mode build-proof` using `assets/proof_exhibit_template.html`.
   - Pass 1 (`--mode assemble --json`): compiles `Sec_Appl.pdf` to read exact `part1_pages` and `part2_manifest` (start/end page spans and SHA-256 prefixes).
   - Pass 2: insert those exact page spans and hashes into `Part A Index` and the `Schedule of Part 2 Proofs` in `petition.html`, rebuild `Sec_Appl.pdf`, visually inspect PNG previews (`--preview-dir`), and verify with `audit_second_appeal.py --part1-pages <N> --strict` until exit code `0`:

```bash
# Optional standalone proof PDF (Quicksand-Montserrat -> %PDF-1.4) + standalone audit:
python skills/rti-second-appeal/scripts/build_second_appeal_pdf.py --mode build-proof --part1-html proof_email.html --signature sig.png --out Proof_Email_Print.pdf --json
python skills/rti-second-appeal/scripts/audit_second_appeal.py --draft-text proof_email.html --pdf Proof_Email_Print.pdf --standalone-proof --strict --json

# Central CIC Sec_Appl.pdf build & strict audit (replace <APPLICANT_NAME>, <DD/MM/YYYY>, and <N> = part1_pages from JSON output):
python skills/rti-second-appeal/scripts/build_second_appeal_pdf.py --mode assemble --part1-html petition.html --signature sig.png --signer-name "<APPLICANT_NAME>" --filing-date "<DD/MM/YYYY>" --external-proofs Proof_Email_Print.pdf --out Sec_Appl.pdf --preview-dir previews --json
python skills/rti-second-appeal/scripts/audit_second_appeal.py --portal-text portal_500w.txt --draft-text petition.html --pdf Sec_Appl.pdf --mode cic --part1-pages <N> --strict --json

# State Information Commission (SIC) Second Appeal build & audit:
python skills/rti-second-appeal/scripts/build_second_appeal_pdf.py --mode assemble --part1-html sic_petition.html --signature sig.png --signer-name "<APPLICANT_NAME>" --filing-date "<DD/MM/YYYY>" --stamp-rule-label "Part 2 - External Supporting Proof | State RTI Rules u/s 27(2)" --external-proofs state_stage1_2.pdf --out Sec_Appl_SIC.pdf --json
python skills/rti-second-appeal/scripts/audit_second_appeal.py --portal-text sic_summary.txt --draft-text sic_petition.html --pdf Sec_Appl_SIC.pdf --mode sic --part1-pages <N> --strict --json
```
