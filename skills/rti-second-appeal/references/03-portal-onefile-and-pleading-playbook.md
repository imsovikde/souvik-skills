# CIC (`dss.cic.gov.in`) Auto-Fetch, ONE-FILE PDF 1.4 & Pleading Playbook

Operational workflow for `rti-second-appeal` combining live reverse-engineered `dss.cic.gov.in` specifications, State Information Commission (SIC) offline/portal assembly, PDF-1.4 split signatures, Regulation 10 & State advance-service emails, Gmail `view=pt` links, voice matching, and Second Brain graph linking. Use generic placeholders (`<APPLICANT_NAME>`, `<USER_EMAIL>`, `<FIRST_APPEAL_REG_NO>`) only; resolve private data dynamically at runtime.

## Table of Contents

1. [Live Reverse-Engineered `dss.cic.gov.in` Workflow & Dropdown Schema](#1-live-reverse-engineered-dsscicgovin-workflow--dropdown-schema)
2. [500-Word Portal Gate & Plain NIC/CIC ASCII Rules](#2-500-word-portal-gate--plain-niccic-ascii-rules)
3. [`Sec_Appl.pdf` Two-Pass Build: Part 1 Plain Signature vs Part 2 Self-Attested Split (`%PDF-1.4 < 4.5 MB`)](#3-sec_applpdf-two-pass-build-part-1-plain-signature-vs-part-2-self-attested-split-pdf-14--45-mb)
4. [State Information Commission (SIC) & Standalone External Proof Builds](#4-state-information-commission-sic--standalone-external-proof-builds)
5. [Mandatory Advance-Service Emails (CIC Reg 10 & SIC) + Gmail `view=pt` Links](#5-mandatory-advance-service-emails-cic-reg-10--sic--gmail-viewpt-links)
6. [Voice Card & Draft Hygiene Verification](#6-voice-card--draft-hygiene-verification)
7. [Second Brain Appellate Graph Schema & Anonymized Portal Skeletons](#7-second-brain-appellate-graph-schema--anonymized-portal-skeletons)

---

## 1. Live Reverse-Engineered `dss.cic.gov.in` Workflow & Dropdown Schema

Verified directly against live public client application bundles on `https://dss.cic.gov.in/` (`CIC Appcoms v2`: `NewApplications.page`, `AppealMinistry.page`, `SecondAppealDetails.page`, `AdditionalDocuments.page`, `TextareaWithCharLimit`, `TempDocumentUpload`):

1. **Exclusive Application Type Selection (*CIC v. State of Manipur*)**:
   Choose **`Second Appeal`** (u/s 19(3), standard post-FAA route covering disclosure u/s 19(3), free supply u/s 7(6), detriment compensation u/s 19(8)(b), and penalty/disciplinary requests u/s 20(1)-(2)) **OR** standalone **`Complaint`** (u/s 18(1), when pursuing inquiry & Section 20 penalty only without disclosure). Never combine incompatible statutory captions; `NewApplications.page` displays an explicit warning against misclassified case types.
2. **First Appeal Auto-Fetch Check (`hasAppealNumber`)**:
   - **Ask user for Disposed First Appeal Registration Number FIRST.**
   - Always print **`Disposed First Appeal Registration No.: <FIRST_APPEAL_REG_NO>`** on **Line 1** of your response so the user copies it immediately.
   - When selecting **"Yes"** for `"Do you have First Appeal Registration No.?"`, the portal requires three fields:
     1. `First Appeal Registration No.*`
     2. `Email Id* (Used in First Appeal)`
     3. `Date of Filing First Appeal*`
   - Upon verification, the portal queries `rti_online_data` from `rtionline.gov.in` and **auto-populates** `rtiApplication` (`RTI Copy`), `cpioReply` (`CPIO Reply`), `firstAppeal` (`First Appeal Copy`), and `faaOrder` (`FAA Order Copy`) together with Ministry/Department/Public Authority/CPIO/FAA fields.
   - **Mandatory Auto-Fetch Rule:** NEVER instruct the user to upload those four core auto-fetched records into separate portal upload boxes on Central RTI Online filings. Upload **`Sec_Appl.pdf`** (containing Part 1 Appeal Petition + Part 2 External Supporting Proofs) solely via **`Add Additional Document`** (`RTI_OTHER_DOCUMENT_1`), and leave **ID Proof** blank (`Optional` on `NewApplications.page`).
   - *(Recovery / Offline Fallback - `hasAppealNumber=no`)*: If live auto-fetch returns no record (older RTI, API downtime, or offline/state-UT filing where `hasAppealNumber === "no"`), switch cleanly to manual upload guidance: `Copy of RTI Application*`, `Copy of First Appeal`, `Copy of CPIO Reply`, `Copy of Order`, and `ID Proof*` (each `<= 5 MB` PDF).
3. **Exact Dropdown & Conditional Input Mapping (`SecondAppealDetails`)**:
   - **Response of CPIO*** (Multi-select): Recommend exact verified selections (`Information Denied`, `Incomplete/Misleading/False Information`, `Certified Copy of Information Not Provided`, `No Response` [`no_response`], or `Other`). *Note verified portal rule:* `Date of CPIO Reply*` is **required** whenever any option other than `no_response` is selected.
   - **Response of FAA*** (Multi-select): Recommend exact verified selections (`No Relief Provided by the FAA`, `Disposed without speaking order`, `No Order Passed` [`no_order_passed`], or `Other`). *Note:* `Date of Order*` is **required** whenever any option other than `no_order_passed` is selected.
   - **Prayer or Relief Sought*** (Single-select): Observed client enum values are strictly `Information`, `Action`, `Clarification`, or `Others` *(specify custom statutory relief if selecting `Others`, e.g. `"Disclosure u/s 19(3), 7(6) free supply, Sec 19(8)(b) compensation & Sec 20(1)-(2) penalty"`, or select `Information` while presenting full multi-head reliefs in `Ground for Prayer or Relief` and `Sec_Appl.pdf` Part G)*.
   - **Document Name for `+ Add Additional Document`**: e.g. `1. Second Appeal Petition & External Supporting Proofs (Sec_Appl.pdf)`.

---

## 2. 500-Word Portal Gate & Plain NIC/CIC ASCII Rules

Verified directly from `TextareaWithCharLimit` on `dss.cic.gov.in`:
- Word count is enforced client-side as `value.trim().split(/\s+/).length <= 500` (`maxWords: 500`, `"Maximum 500 words allowed"`).
- **Hard Target Window**: Draft **460 to 490 WORDS** (leaving clean margin below `500` words against whitespace differences).
- **Strict Plain National Informatics Centre (NIC) / CIC ASCII Rules**:
  - Zero ampersand `&` -> always write `and`
  - Zero rupee symbol -> always write `Rs.`
  - Zero pipes `|`, angle brackets `<` `>`, semicolons `;`, brackets `[` `]`, braces `{` `}`, backticks `` ` ``, backslashes `\`, quotes `"` `'`, em dashes (`U+2014`), en dashes (`U+2013`), curly quotes, or non-ASCII glyphs.
  - Zero brand-new Section 6(1) RTI requests inside the box.
- **Strategic Allocation Across `460-490` Words**:
  1. *(~70 words)* Jurisdictional header + chronological timeline (`Initial RTI Reg. No. & Date -> CPIO Delay/Order -> First Appeal Reg. No. & Date -> FAA Order/45-day Expiry -> 90-day Limitation check`).
  2. *(~170 words)* Core CPIO and FAA statutory breaches citing exact facts, dates, sibling/record contradictions, `Sections 2(f), 4(1)(b)/(d), 5(3)-(5), 6(3), 7(1), 7(6), 7(8)(i), 8(1)-(2), 10(2), 19(5)-(6), 22`, and *DoPT OMs 10/2/2008-IR, 1/20/2009-IR, 1/32/2013-IR*.
  3. *(~120 words)* Controlling SC/HC ratios (*Subhash Chandra Agarwal*, *Jayantilal N. Mistry*, *Kranti Associates*, *Bhagat Singh*, *B.S. Mathur*, *J.P. Aggarwal*, *Vishwas Bhamburkar*, *Royappa*, *Maneka Gandhi*) proving zero lawful ground for denial.
  4. *(~110 words)* Maintainability affirmation (`zero new queries`, Regulation 10 advance-service email date/addresses) + itemized statutory prayers u/s `19(3)`, `7(6)` free supply, `19(8)(b)` compensation, `20(1)-(2)` penalty/disciplinary recommendation, and VC hearing.

---

## 3. `Sec_Appl.pdf` Two-Pass Build: Part 1 Plain Signature vs Part 2 Self-Attested Split (`%PDF-1.4 < 4.5 MB`)

Verified client portal ceiling (`TempDocumentUpload` `maxSizeMB: 5` = `5,242,880` bytes) and NIC legacy server parser constraints:
- Target **`<= 4,500,000` bytes (`< 4.5 MB`)**, strict **`%PDF-1.4`** header, **zero `/ObjStm`**, **zero `/XRef` streams**, **zero encryption**, **100% upright Portrait A4** (`Rotate = 0`, `width < height`), and **100% native selectable text in Part 1**.
- **Critical Legal Distinction Inside the Single File (`Sec_Appl.pdf`)**:
  - **Part 1 (Petition Package - Plain Signature ONLY)**: Uses `assets/cic_petition_template.html` (Parts A to G, Verification, Section 63(4) Bharatiya Sakshya Adhiniyam [BSA], 2023 Part A Certificate, Regulation 10 Advance-Service Declaration, and Schedule of Part 2 Proofs) OR `assets/sic_petition_template.html` (Parts A to E, Part F combined Summary & Prayers, Verification, BSA Part A Certificate, and Schedule of Part 2 Proofs). Executed with handwritten signature + `<APPLICANT_NAME> / <DD/MM/YYYY>` **ONLY** - **`"Self-Attested"` MUST NOT appear anywhere on Part 1 pages**.
  - **Part 2 (External Supporting Proofs ONLY - Dated `Self-Attested` Opaque Bottom Band)**: Contains ONLY relevance-filtered external proof documents outside the four auto-fetched RTI Online records (such as sibling CPIO contradictions, email `view=pt` printouts, public agency reports, bank/contractor records, or Speed Post proofs). Ignore private Know Your Customer (KYC) / Aadhaar unless mandatory under `hasAppealNumber=no`. `scripts/build_second_appeal_pdf.py --mode assemble` scales each proof page above an `80 pt` reserved margin and stamps an opaque white footer (`Self-Attested + Signature + <APPLICANT_NAME> | Date: <DD/MM/YYYY>`) **ON TOP** so proof backgrounds never overwrite the attestation.
- **Two-Pass Index & Schedule Population**:
  1. **Pass 1**: Populate `petition.html` with temporary page spans (never literal `{{...}}`) and run `build_second_appeal_pdf.py --mode assemble ... --json` to read exact `part1_pages` and `part2_manifest` (`start_page`, `end_page`, `sha256`).
  2. **Pass 2**: Write exact `pp. 1-N`, exhibit page spans (`pp. X-Y`), and `sha256` prefixes into `Part A Index` and the `Schedule of Part 2 Proofs`, recompile `Sec_Appl.pdf`, confirm final `part1_pages`, and run `audit_second_appeal.py --part1-pages <N> --strict`.

---

## 4. State Information Commission (SIC) & Standalone External Proof Builds

- **State Information Commission Second Appeals (`--mode sic`)**: Compile Part 1 using `assets/sic_petition_template.html` (Parts A to F + Verification + BSA Part A Certificate + Schedule of Part 2 Proofs), pass `--stamp-rule-label "Part 2 - External Supporting Proof | State RTI Rules u/s 27(2)"` to `build_second_appeal_pdf.py`, and attach self-attested Stage 1/2 copies + IPO/Court-Fee/Speed Post tracking proof inside Part 2. Keep `Part 1 / Sec_Appl_SIC.pdf` strict `%PDF-1.4` so state web portals accept the file cleanly too.
- **Standalone External Proof PDFs (`--mode build-proof`)**: When raw email threads, transaction ledgers, Measurement Book (M-Book) discrepancy tables, or inspection photos need to be compiled cleanly before merging into Part 2, build a Quicksand-Montserrat standalone proof PDF using `assets/proof_exhibit_template.html` and `scripts/build_second_appeal_pdf.py --mode build-proof` (validated automatically for strict `%PDF-1.4` and `< 4.5 MB`), then pass its output PDF into `--external-proofs`.

---

## 5. Mandatory Advance-Service Emails (CIC Reg 10 & SIC) + Gmail `view=pt` Links

Always verify official email addresses via Section 4(1)(b) directories or CPIO/FAA disposal headers; emit clean plain email prose with zero dashed banners or workflow leakage.

### Template 1: Central CIC Advance Service (Regulation 10, CIC Management Regulations, 2007 - Auto-Fetch Active)
```text
Subject: Advance Service u/r 10 CIC Management Regulations 2007 - Second Appeal u/s 19(3) RTI Act 2005 (First Appeal Reg. No. <FIRST_APPEAL_REG_NO> | Initial RTI <INITIAL_RTI_REG_NO>)

To: <VERIFIED_CPIO_EMAIL>, <VERIFIED_FAA_EMAIL>

Sir / Madam,

1. Pursuant to Regulation 10 of the Central Information Commission (Management) Regulations, 2007, please find enclosed an advance copy of the Second Appeal under Section 19(3) of the RTI Act, 2005 (bundled with indexed supporting proofs in Sec_Appl.pdf), being preferred before the Hon'ble Central Information Commission against Impugned CPIO Response dated <CPIO_DATE> and Impugned FAA Order / Deemed Refusal dated <FAA_DATE> in First Appeal Reg. No. <FIRST_APPEAL_REG_NO> (arising out of Initial RTI Reg. No. <INITIAL_RTI_REG_NO> dated <RTI_DATE>).

2. All four core RTI Online records remain linked via First Appeal auto-fetch on dss.cic.gov.in, and relevant external supporting documents are annexed in Part 2 of Sec_Appl.pdf with dated self-attestation. Kindly retain this email and attachment on official file pending formal Notice of Hearing from the Commission.

Date: <FILING_DATE>
Place: <APPLICANT_CITY>

<APPLICANT_NAME>
Appellant
Mobile: <MASKED_OR_CONTACT_MOBILE> | Email: <USER_EMAIL>
Attachment: Sec_Appl.pdf
```

### Template 2: State Information Commission / Offline Advance Service
```text
Subject: Advance Service of Second Appeal u/s 19(3) RTI Act 2005 before <SIC_NAME> (Initial RTI <INITIAL_RTI_REG_NO>)

To: <VERIFIED_SPIO_EMAIL_OR_POSTAL_ADDRESS>, <VERIFIED_FAA_EMAIL_OR_POSTAL_ADDRESS>

Sir / Madam,

1. Please find enclosed an advance copy of the Second Appeal under Section 19(3) of the RTI Act, 2005 together with self-attested Stage 1 and Stage 2 records and supporting proofs (Sec_Appl_SIC.pdf), being preferred before the Hon'ble <SIC_NAME> against SPIO action/non-response dated <CPIO_DATE> and FAA Order / Deemed Refusal dated <FAA_DATE>.

2. This advance copy is served (and dispatched via India Post Speed Post Tracking No. <TRACKING_NO> where postal rules apply) for official retention pending Notice of Hearing from the State Commission.

Date: <FILING_DATE>
Place: <APPLICANT_CITY>

<APPLICANT_NAME>
Appellant
Mobile: <MASKED_OR_CONTACT_MOBILE> | Email: <USER_EMAIL>
Attachment: Sec_Appl_SIC.pdf
```

### Gmail `view=pt` Printable Exhibit Links
Whenever Gmail correspondence forms Part 2 external proofs:
1. Convert hex thread IDs to decimal (`int(hex_id, 16)`).
2. Output a clean **numbered list outside Markdown tables**:
   1. `https://mail.google.com/mail/?authuser=<USER_EMAIL>&view=pt&search=all&permthid=thread-f:<DECIMAL_THREAD_ID>` -> Save as: `01_Sibling_CPIO_Reply_DDMonYYYY.pdf`

---

## 6. Voice Card & Draft Hygiene Verification

1. **Runtime Voice Matching**: Retrieve user Voice Card or writing samples dynamically; keep High Court appellate cadence crisp, factual, and unembellished.
2. **Mechanical Gate (`scripts/audit_second_appeal.py`)**: Enforces `BANNED_AI_SLOP_RE`, `STRUCTURAL_SLOP_RE`, `LEAKAGE_PHRASES`, `SUPERSEDED_STATUTE_RE` (replacing `Sec 65B` with **Section 63(4), BSA 2023**), ASCII `'`/`"`/`&`/`₹`/semicolon bans on `dss.cic.gov.in`, PAN/Aadhaar/raw account masking, zero em/en dashes (`U+2014`, `U+2013`), zero curly quotes, and unreplaced `{{...}}` placeholders across text AND compiled PDF pages. Fix every `BLOCK` until exit code `0`.

---

## 7. Second Brain Appellate Graph Schema & Anonymized Portal Skeletons

### Post-Draft Second Brain Record Schema
Record sequentially inside active case project (`tags`: `["second-appeal", "<authority-slug>", "<project-slug>"]`):
- `first_appeal_reg_no`, `initial_rti_reg_no`, `cic_or_sic_forum`, `limitation_expiry_date`, `condonation_needed` (`true`/`false`), `cic_diary_no` (or pending), `advance_service_date`, `advance_service_recipients`, `sec_appl_sha256`, `part1_pages`, `part2_exhibits_sha256`.
- Directional links: `second_appeal -> part_of_project -> case_hub`, `second_appeal -> follows -> first_appeal -> follows -> initial_rti`, `second_appeal -> caused_by -> impugned_faa_order`.

### Anonymized 460-490 Word Plain NIC ASCII Skeleton (`dss.cic.gov.in` - Second Appeal Mode u/s 19(3))
Select the orders-passed wording below when CPIO/FAA issued orders with dates. For deemed refusals (`no_response` / `no_order_passed` in `SecondAppealDetails`), replace those two order sentences with: `"CPIO furnished no response within 30 days constituting deemed refusal u/s 7(2). First Appeal Reg. No. <FIRST_APPEAL_REG_NO> was filed u/s 19(1) on <FA_DATE>. FAA passed no order within 45 days u/s 19(6)."`

```text
Second Appeal under Section 19(3) RTI Act 2005 read with Rule 8 RTI Rules 2012 against Public Authority <PUBLIC_AUTHORITY_NAME>.

Timeline and Limitation: Initial RTI Reg. No. <INITIAL_RTI_REG_NO> dated <RTI_DATE> sought existing records u/s 2(f) and 2(j) regarding <CASE_SUMMARY>. CPIO <CPIO_TITLE> passed Order dated <CPIO_DATE> denying records across Points 1 to <N> without Sec 7(8)(i) reasons or Sec 6(3) transfer within 5 days (DoPT OM 10/2/2008-IR). First Appeal Reg. No. <FIRST_APPEAL_REG_NO> was filed u/s 19(1) on <FA_DATE>. FAA <FAA_TITLE> passed a non-speaking Order dated <FAA_DATE> without hearing. Present appeal is filed on Day <DAY_COUNT> well within 90-day limitation u/s 19(3). Core Initial RTI, CPIO Reply, First Appeal, and FAA Order stand auto-fetched from RTI Online, and indexed supporting proof is uploaded in ONE FILE (Sec_Appl.pdf).

Statutory Breaches and Binding Law: First, Respondent CPIO violated Sec 5(3) assistance duties and Sec 5(4)-(5) Deemed-CPIO accountability, acting merely as a post office contrary to J.P. Aggarwal v UOI (Del HC 2011). Second, CPIO withheld officer names and public inspection logs citing generic confidentiality without proving harm u/s 19(5), defying Sec 4(1)(b)(ix)-(x), Sec 8(2), Sec 10(2), Bhagat Singh v CIC (Del HC 2007), B.S. Mathur v PIO (Del HC 2011), RBI v Jayantilal N Mistry (2016) 3 SCC 525, and CPIO SC v Subhash Chandra Agarwal (2020) 5 SCC 481. Any departmental secrecy instruction yields strictly to Section 22 statutory override. Third, sibling unit records annexed in Part 2 prove unequal and arbitrary refusal contrary to Article 14 and E.P. Royappa v State of Tamil Nadu (1974). Fourth, any claim of missing records triggers mandatory inquiry and sworn affidavit accountability under Rule 11 RTI Rules 2012 and UOI v Vishwas Bhamburkar (Del HC 2013). Fifth, FAA rubber-stamp disposal without hearing violated Sec 19(6), DoPT OM 1/32/2013-IR, Maneka Gandhi v UOI (1978), and Kranti Associates v Masood Ahmed Khan (2010) 9 SCC 496. Every information point pressed herein traces exclusively to the original Section 6(1) RTI with zero new queries introduced.

Advance Service: Copy served upon CPIO and FAA under Regulation 10 CIC Management Regulations 2007 via email on <SERVICE_DATE>.

Prayers: (1) Quash impugned CPIO and FAA orders as void in law and direct 100 percent free point-wise certified disclosure u/s 7(6) and 19(3), or categorical sworn affidavit for any claimed non-existent record. (2) Impose penalty of Rs. 250 per day up to Rs. 25000 u/s 20(1) with disciplinary recommendation u/s 20(2) upon CPIO and Sec 5(5) Deemed CPIO. (3) Award documented detriment compensation u/s 19(8)(b). (4) Grant VC hearing to Appellant.
```

*(For pure **Section 18(1) Complaint** filings on `dss.cic.gov.in`, drop Prayer (1)'s Section 19(3) record-supply direction and plead strictly for Commission inquiry u/s `18(2)-(4)` + Section `20(1)-(2)` penalties per CIC v. State of Manipur, (2011) 15 SCC 1).*
