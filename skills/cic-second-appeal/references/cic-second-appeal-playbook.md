# CIC Second Appeal & Complaint Playbook (`dss.cic.gov.in`)

This operational playbook governs every step of Stage 3 Central Information Commission (CIC) proceedings under Section 19(3) (Second Appeal) and concurrent Section 18(1) (Complaint) read with Rule 8 of the RTI Rules, 2012.

---

## 1. Portal Auto-Fetch Protocol & First Action (`dss.cic.gov.in`)

1. **First Prompt Requirement**: Always request the **Disposed First Appeal Registration Number** first before starting portal drafting or PDF assembly (unless the user explicitly confirms an offline/deemed-refusal paper First Appeal with no portal number).
2. **Explain Auto-Fetch Explicitly (Do Not Duplicate Portal Uploads)**:
   - On `dss.cic.gov.in`, once the **Disposed First Appeal Registration Number** is entered in the portal form, the system **automatically fetches** all four core RTI Online files:
     1. Initial RTI Application
     2. CPIO Reply
     3. First Appeal
     4. First Appellate Authority (FAA) Order
   - Never instruct the user to upload those four core files separately into additional upload slots. Only external supporting proofs (and the unified `Sec_Appl.pdf` bundle where required by the single-file upload slot) need to be uploaded by the user.
3. **Top-of-Deliverable Copy-Paste Banner**: Print the exact **Disposed First Appeal Registration Number** at the very top of your final output together with exact `dss.cic.gov.in` dropdown values so the user can paste them immediately.

### Live `dss.cic.gov.in` Portal Dropdown Guide

| Portal Field | Exact Selection Value (RBI Matters) | Exact Selection Value (PSU Bank Matters) |
| :--- | :--- | :--- |
| **Category** | `Appeal and Complaint` (when combining Sec 19(3) + Sec 18(1)) or `Second Appeal` | `Appeal and Complaint` (recommended for CPIO+FAA evasion) or `Second Appeal` |
| **Ministry / Independent Dept.** | `Ministry of Finance` | `Ministry of Finance` |
| **Department** | `Department of Financial Services` | `Department of Financial Services` |
| **Public Authority** | Exact RBI unit on CPIO/FAA order (e.g., `Reserve Bank of India`) | Exact PSU Bank Public Authority (e.g., `Punjab National Bank`, `State Bank of India`, etc.) |
| **Disposed First Appeal Reg. No.** | Exact FA registration string pasted at line 1 of output | Exact FA registration string pasted at line 1 of output |
| **Single PDF Upload** | `Sec_Appl.pdf` (`< 4.5 MB`, `%PDF-1.4`, upright Portrait) | `Sec_Appl.pdf` (`< 4.5 MB`, `%PDF-1.4`, upright Portrait) |

---

## 2. Full Cross-Stage Evidence Gather, Gmail `view=pt` Links & Signature Recovery

### Chronological Evidence Collection
Gather every record across all prior stages before drafting:
- Original Section 6(1) Initial RTI form + applicant attachment PDF
- CPIO Reply + enclosed internal file notings / RE replies / annexures
- All supplementary emails or letters sent by applicant between RTI and Appeal
- First Appeal text + attachment PDF
- FAA Order (or 45-day deemed-refusal calculation proof if FAA stayed silent)
- External third-party proof documents (bank statements, credit reports, KFS copies, Ombudsman auto-closure PDFs, Gmail correspondence, or CPGRAMS/NPCI replies outside RTI Online)

### Gmail Printable Link Specification (`view=pt`)
When Gmail is connected and relevant email threads provide essential external evidence:
1. Search and read all relevant threads chronologically (earliest to latest), including `noreply` RTI confirmation emails.
2. Convert hexadecimal `threadId` from Gmail API/MCP responses into pure base-10 decimal digits (`int(hex_id, 16)` in Python; strip any `thread-f:` prefix before conversion).
3. Construct exact print-view URLs:
   ```
   https://mail.google.com/mail/?authuser=<USER_EMAIL>&view=pt&search=all&permthid=thread-f:<DECIMAL_THREAD_ID>
   ```
4. Present links **strictly in a numbered plain-text/Markdown list outside Markdown tables** with short, chronologically sorted PDF filenames so clicking and saving via Chrome Print-to-PDF stays frictionless:
   ```markdown
   1. [01_Bank_Notice_15Jan2026.pdf](https://mail.google.com/mail/?authuser=user@example.com&view=pt&search=all&permthid=thread-f:1000000000000000001)
   2. [02_ORBIO_Closure_28Jan2026.pdf](https://mail.google.com/mail/?authuser=user@example.com&view=pt&search=all&permthid=thread-f:1000000000000000002)
   ```

### Google Drive Signature Crawl
1. Ask the user to upload a handwritten signature image first.
2. If none is uploaded, search Second Brain for recorded signature file pointers, then deep-search Google Drive (`signature`, `sign`, `handwritten`).
3. Visually verify candidate files so only the user's real handwritten ink signature (matching appellant script) is selected; reject mislabeled IDs or wrong-script signatures.
4. Pass the verified image path to `scripts/build_cic_pdf.py --signature <path>` so off-white paper shading is stripped cleanly before embedding into Part 1 and Part 2.

---

## 3. Forensic Cross-Stage Audit & 7-Strike CPIO+FAA Antidote Matrix

### 6-Column Chronological Breach Audit Table (Compulsory Inside `Sec_Appl.pdf` Part 1)
Build this exact comparison matrix inside Section III of the Part 1 petition so the Information Commissioner grasps every evasion at a single glance:

| Item / RTI Pt. | Original Sec 6(1) Record Demand | CPIO Reply & Internal Contradiction | First Appeal Challenge u/s 19(1) | FAA Order & Statutory Breach | Specific CIC Relief u/s 18 / 19(3) / 20 & Binding Precedent |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Point 1 | Verbatim scope summary | Quote exact evasive line + attach contradictions | Summarize exact FAA ground raised | Document rubber-stamp / silence / new excuse | Direct certified supply u/s 19(3)/7(6) + Sec 20(1) notice (*Subhash Chandra Agarwal*) |

### 7-Strike CPIO + FAA Antidote Matrix

| Respondent Evasion / Excuse | Statutory Breach Exposed | Decisive Legal Antidote & Prayer |
| :--- | :--- | :--- |
| **1. Blanket `Sec 8(1)(g)/(j)` Officer Redaction** | Sec 4(1)(b)(ix)-(x), Sec 7(8)(i), Sec 19(5) | Public-duty acts of acting officers/Reviewers cannot be hidden under personal privacy or fabricated threat-to-life claims (*Subhash Chandra Agarwal*; *Bhagat Singh*; *B.S. Mathur*). |
| **2. "Ombudsman is Quasi-Judicial / Approached Wrong Forum"** | Sec 2(f), Sec 4(1)(d), Sec 2(j) | Appellant seeks existing file notings, CMS access logs, dak logs, and recorded reasons u/s 4(1)(d), NOT appellate reopening on merits (*Aditya Bandopadhyay*). |
| **3. "No Information Sought / Grievance Redressal"** | Sec 2(f), Sec 5(3) | Every RTI point demands existing digital logs, calculation sheets, SOPs, or written non-existence confirmation; labeling record demands as grievances violates *Aditya Bandopadhyay*. |
| **4. Silent Deemed Refusal / Partial Point Skipping** | Sec 7(1), Sec 7(2), Sec 7(6), DoPT OM 1/32/2013-IR | Omitting specific points constitutes statutory deemed refusal u/s 7(2) triggering mandatory free supply u/s 7(6) and Rs. 250/day penalty u/s 20(1). |
| **5. "Not Held Here / Scattered Across Offices"** | Sec 5(4)-(5), Sec 6(3), DoPT OM 10/2/2008-IR | Failing to collect records from internal departments u/s 5(4)-(5) or transfer externally within 5 days renders CPIO and deemed custodians personally liable. |
| **6. "Queries Vague / Not Specific" (FAA Endorses CPIO)** | Sec 5(3), Sec 19(6) | Duty to assist required clarification within 5-30 days; enclosed CPIO notings or RE correspondence often prove the CPIO fully understood the exact record sought. |
| **7. "RB-IOS Clause 14(1) Summary Procedure Bars Disclosure"** | Sec 22 statutory override | Parliamentary RTI Act u/s 22 overrides any subordinate RBI scheme or internal secrecy manual. |

### Zero-New-Queries Maintainability Lock
- Check EVERY relief point in the CIC petition and 500-word portal text against the original Section 6(1) RTI points.
- Never insert a brand-new record demand at the Second Appeal stage.
- If a CPIO or FAA enclosure reveals fresh suppression requiring unasked records:
  1. Use that discovery purely as evidentiary proof of malafide/misleading conduct u/s 18(1)(e) and 20(1) on existing points.
  2. Flag it cleanly to the user for a separate Stage 1 RTI via `financial-rti-filer`.

---

## 4. 500-Word Portal Gate & NIC/CIC Character Whitelist

Unlike `rtionline.gov.in` (character-counted), `dss.cic.gov.in` counts **WORDS** (hard ceiling: **500 words**; mandatory target window: **460 to 490 words**).

### Hard NIC/CIC Character Rules
- **NEVER use `&`** (always write `and`) — ampersands fail or truncate on NIC/CIC forms.
- **NEVER use `₹`** (always write `Rs.`).
- **NEVER use pipes (`|`), angle brackets (`< >`), semicolons (`;`), square brackets (`[ ]`), curly braces, asterisks, or backticks**.
- **NEVER use em dashes (`U+2014`), en dashes (`U+2013`), or curly quotes**. Use plain hyphens `-` and straight ASCII characters only.
- **Plain ASCII Only**: Check with `scripts/audit_cic_filing.py --portal-text <file.txt> --strict` before finalizing.

### Recommended 460-490 Word Structure
1. **Caption & Limitation Compliance (~65 words)**: Appeal u/s 19(3) & concurrent Complaint u/s 18(1) against CPIO and FAA of `<Public Authority>`; Initial RTI Reg No. & Date, FA Reg No. & Date, FAA Order Date (within 90 days u/s 19(3)); Rule 8 advance service confirmation.
2. **Impugned Deficiencies & Breach Summary (~195 words)**: Point-by-point summary mapping CPIO omissions/redactions/deflections and FAA non-speaking rubber-stamp or deemed refusal, invoking Sections `2(f)`, `4(1)(b)(ix)-(x)`, `4(1)(d)`, `5(3)-(5)`, `6(3)`, `7(1)-(2)`, `7(6)`, `7(8)(i)`, `8(2)`, `10(2)`, `19(5)`, `22`, *Subhash Chandra Agarwal*, *Bhagat Singh*, *B.S. Mathur*, *Kranti Associates*, and DoPT OMs.
3. **Specific Maintainable Prayers (~210 words)**: (a) Set aside impugned CPIO & FAA orders; (b) Direct free point-wise certified disclosure u/s 7(6) strictly matching Initial RTI points; (c) Quash `Sec 8(1)(g)/(j)` officer blackouts u/s 4(1)(b)(ix)-(x); (d) Register concurrent inquiry u/s 18(1), 18(3), 18(4); (e) Impose Rs. 250/day penalty up to Rs. 25,000 u/s 20(1) and recommend disciplinary action u/s 20(2); (f) Award compensation u/s 19(8)(b); (g) Confirm zero new queries are introduced and full record stands enclosed in `Sec_Appl.pdf`.

---

## 5. `Sec_Appl.pdf` Architecture: Part 1 vs Part 2 Signature Split & External Proofs

`dss.cic.gov.in` requires **ONE merged PDF (`Sec_Appl.pdf`)** meeting strict NIC/CIC ingestion tolerances:
- **File size**: Strictly `< 4.5 MB` (`< 4,718,592` bytes; recommended comfort ceiling `< 4.0 MB`).
- **PDF Version & Internals**: Strict `%PDF-1.4` header, zero `/ObjStm` (object streams), zero `/XRef` (cross-reference streams), zero encryption, upright A4 Portrait (`595 x 842 pt`, zero rotated landscape pages).
- **Zero Rasterization of Part 1**: Part 1 petition text must remain 100% crisp selectable vector text.

### Exact Content & Signature Split Inside `Sec_Appl.pdf`

| Component | Styling & Typography | Contents Required by Rule 8, RTI Rules 2012 | Signature & Attestation Rule |
| :--- | :--- | :--- | :--- |
| **Part 1: Main Appeal & Complaint Stack** (`assets/cic_petition_template.html`) | Classic Black & White A4 Court/Commission Serif pleading (`Times New Roman` / `Liberation Serif`, 11pt body, clear margins, structured legal headers and formal Verification). | 1. Cover Page & Rule 8 Index with Page Numbers<br>2. Form / Cause Title & Timeline Dates Summary<br>3. Cross-Stage 6-Column Breach Audit Table<br>4. Maintainability Statement (Zero New Queries) & Limitation Calculation<br>5. Point-by-Point Legal Grounds (Sec 19(3) + Sec 18(1))<br>6. Prayer Clause (Free Supply, Inquiry u/s 18, Penalty u/s 20, Compensation u/s 19(8)(b))<br>7. Appellant Verification Affidavit<br>8. Sec 63(4) BSA 2023 Electronic Evidence Certificate<br>9. Rule 8 Advance Service Proof & Schedule of Annexed External Proofs | Signature ONLY on Execution / Verification / BSA Certificate / Service Declaration:<br>**Flattened Handwritten Signature**<br>**`<Appellant Name>`**<br>**`Date: <DD/MM/YYYY>`**<br>**STRICTLY ZERO `"Self-Attested"` TEXT** on any Part 1 page. |
| **Part 2: External Supporting Proof Exhibits Only** | External third-party proof PDFs/images NOT already present in the 4 auto-fetched RTI Online records (unless an RTI Online attachment was unreadable/dropped). | Compiled external proofs listed in Index (e.g., bank statements, credit reports, KFS docs, Ombudsman auto-closures, Gmail `view=pt` printouts, CPGRAMS/NPCI replies, or custom proof PDFs built with `assets/proof_exhibit_template.html`). | `build_cic_pdf.py` shrinks each Part 2 page to ~90% height anchored top-down inside A4 Portrait and stamps cleanly in the bottom margin of **EVERY SINGLE PART 2 PAGE**:<br>**`Self-Attested`** + **Signature** + **`<Appellant Name>`** + **`<DD/MM/YYYY>`**. |

### Generating Standalone External Proof PDFs (When Requested or Needed)
When external emails, technical contradictions, or multi-document chronologies need a clean exhibit packet before merging into Part 2:
1. Populate `assets/proof_exhibit_template.html` (Montserrat Bold + Quicksand `#7A1C24` burgundy accent booktabs layout).
2. Compile cleanly with:
   ```bash
   python scripts/build_cic_pdf.py --mode build-proof --html <proof.html> --signature <sig_img> --out 01_External_Proof.pdf
   ```
3. Pass that resulting proof PDF inside `--external-proofs` when running `--mode assemble` to create `Sec_Appl.pdf` (so `assemble` applies `Self-Attested / <Name> / <DD/MM/YYYY>` on every Part 2 page automatically).

---

## 6. Mandatory Rule 8 Advance-Service Email Protocol

Before clicking final submit on `dss.cic.gov.in`, Rule 8 of the RTI Rules, 2012 requires serving a complete copy of the Second Appeal/Complaint bundle on the Respondent CPIO and FAA:
- **Recipients**: CPIO official email, FAA official email, and Central Nodal CPIO / Compliance email (verified from CPIO/FAA order or official RBI/Bank RTI directory).
- **Subject Format**: `Advance Service under Rule 8 of RTI Rules, 2012 - CIC Second Appeal & Complaint u/s 19(3) and 18(1) - RTI Reg. No. <INITIAL_RTI_NO> / FA Reg. No. <DISPOSED_FA_REG_NO>`
- **Body Style**: Short, formal, dignified legal notice enclosing `Sec_Appl.pdf`, noting exact statutory limitation and Rule 8 compliance, written cleanly via `humanizer` with zero workflow jargon or hostile slang.

---

## 7. Dynamic Voice Matching, Humanizer & Prompt-Leakage Firewall

1. **Voice Loading (`match-my-writing-style`)**: Load the user's Writing Style / Voice Card from Second Brain or Google Drive before drafting prose grounds or the Rule 8 service email, or synthesize patterns from 3+ recent user messages/emails. Translate raw spoken frustration cleanly into measured appellate precision without erasing real facts.
2. **Humanizer Discipline**: Strip stock AI fillers (`delve`, `tapestry`, `crucial`, `pivotal`, `serves as`, `testament`), negative parallelisms (`not X, but Y`), forced triads, em/en dashes, and promotional adjectives. State legal breaches cleanly using dates, section numbers, and quoted official text.
3. **Zero Prompt Leakage**: Strip every internal workflow marker (`VERIFIED FRESH`, `NON-DUPLICATION LOCK`, `1:1 Mirror`, `Strictly Excluded`, `passing verification gate`, `without postmaster rejection`, `smoking gun`, `forensic proof`, `break the neck`) before writing `portal_words.txt`, `Sec_Appl.pdf`, or emails.

---

## 8. Second Brain Schema for CIC Second Appeals

Store and link all CIC proceedings in Second Brain using the active case project slug:

```yaml
entry_title: "[CIC-SECOND-APPEAL] <Public Authority> - <Linked RE / Case> - <FA Reg No>"
project: "<case-project-slug>"
kind: "episodic"
volatility: "state"
tags:
  - "rti"
  - "second-appeal"
  - "cic"
  - "<target-regulator-slug>"
metadata_in_body:
  stage: "SECOND_APPEAL"
  completion_status: "DRAFTED / RULE8_SERVED / FILED_AT_CIC / HEARING_SCHEDULED / DISPOSED"
  disposed_fa_reg_no: "<DISPOSED_FA_REG_NO>"
  initial_rti_reg_no: "<INITIAL_RTI_REG_NO>"
  cic_diary_or_sa_no: "<PENDING or CIC/SA/NO>"
  target_public_authority: "<RBI ORBIO / PNB / SBI / etc.>"
  linked_regulated_entity_or_cms: "<Bank/NBFC Name + CMS/Complaint ID>"
  faa_order_date: "<YYYY-MM-DD>"
  ninety_day_limitation_deadline: "<YYYY-MM-DD>"
  rule8_service_date_and_recipients: "<YYYY-MM-DD; CPIO/FAA emails>"
  part1_pages: "<1..N>"
  part2_external_proof_pages: "<N+1..M>"
  sec_appl_sha256_prefix: "<12-char hash>"
  external_exhibits_included: ["<filename>: <sha256_12>"]
```

### Required Directional Graph Links
- `SECOND_APPEAL` -> `follows` -> `FIRST_APPEAL`
- `SECOND_APPEAL` -> `follows` -> `INITIAL_RTI`
- `SECOND_APPEAL` -> `part_of_project` -> Case Dossier / Master RTI Map
- If remedying an earlier defect/failure note -> `caused_by` -> Prior Failure Entry
