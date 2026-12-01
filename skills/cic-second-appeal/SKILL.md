---
name: cic-second-appeal
description: "Draft, verify, and package Central Information Commission (CIC) Second Appeals (Section 19(3)) and concurrent Complaints (Section 18(1)) under Rule 8 of the RTI Rules, 2012 for dss.cic.gov.in, tailored for RBI and PSU bank disputes. Use when escalating a rejected or inadequate First Appeal Order or deemed FAA refusal to the CIC, generating auto-fetch portal copy, building the compliant PDF 1.4 Sec_Appl.pdf upload, or preparing Rule 8 advance-service emails with Second Brain tracking."
---

# CIC Second Appeal & Complaint Engine (dss.cic.gov.in)

End-to-end appellate engine for Central Information Commission (CIC) Second Appeals under Section 19(3) and concurrent Complaints under Section 18(1) of the RTI Act, 2005 read with Rule 8 of the RTI Rules, 2012 on `dss.cic.gov.in`. Built for Reserve Bank of India (ORBIO, CRPC, CEPD, DoS, DoR, Governor Secretariat), PSU banks u/s 2(h), and DFS matters, while remaining compatible with any Central Public Authority.

## Supreme User Instruction Override

Any explicit instruction provided by the user at trigger time (specific appellate grounds, custom external proof packets, targeted Section 18/20 reliefs, or custom companion correspondence) overrides default workflow steps in this skill. If a requested instruction conflicts with a hard statutory boundary (such as introducing brand-new Section 6(1) RTI queries in a Section 19(3) appeal, which violates maintainability) or a hard CIC portal rule (`dss.cic.gov.in` 500-word limit, NIC/CIC character restrictions, or `%PDF-1.4` 4.5 MB ceiling), state the exact conflict plainly in 1 to 3 sentences, show the compliant appellate alternative, and proceed once confirmed.

## How to Use

### Trigger Scenarios
- Escalating an impugned First Appellate Authority (FAA) order, inadequate/redacted partial disposal, or deemed FAA refusal (45 days elapsed under Section 19(6)) to the Central Information Commission within the 90-day limitation period under Section 19(3).
- Filing a concurrent Complaint under Section 18(1)(b)-(f) alongside Section 19(3) for malafide withholding, false "not clear" claims, unverified RE favoritism, or systemic non-compliance.
- Generating external supporting proof PDFs, assembling the mandatory single-file `Sec_Appl.pdf` under strict `%PDF-1.4`, or drafting Rule 8 advance-service emails.

### Prerequisites
1. **Disposed First Appeal Registration Number (Ask First)**: Required first because `dss.cic.gov.in` uses it to auto-fetch the Initial RTI, CPIO Reply, First Appeal, and FAA Order automatically.
2. **Full Cross-Stage Case Record**: Initial RTI form & attachment, CPIO reply & enclosed file notings, applicant emails/replies, First Appeal text & attachment, and FAA Order (collected from uploads, Gmail, and Second Brain).
3. **Signature Image**: Uploaded handwritten signature image, or Google Drive/memory lookup so `build_cic_pdf.py` can flatten and split Part 1 (signed only) vs Part 2 (`Self-Attested` with filing date on every proof page).
4. **Connected Tools (Recommended)**: Second Brain (or active memory resolver) for full case lineage, Gmail for chronological threads and `view=pt` print links, and Google Drive for signature and Voice Card loading.

### Critical Portal Auto-Fetch Rule (`dss.cic.gov.in`)
Once the **Disposed First Appeal Registration Number** is entered into `dss.cic.gov.in`, the CIC portal **auto-fetches** all four core RTI Online records:
1. Initial RTI Application
2. CPIO Reply
3. First Appeal
4. First Appellate Authority (FAA) Order

**Never** tell the user to upload those four core files separately for portal upload slots unless the portal itself flags an unavailable offline record. Always print the **Disposed First Appeal Registration Number** prominently at the very top of the final deliverable for instant copy-paste, paired with exact `dss.cic.gov.in` dropdown values.

### Outputs Produced
1. **Top Copy-Paste Header**: Disposed First Appeal Registration Number at line 1 + exact `dss.cic.gov.in` portal dropdown map.
2. **Portal-Locked Text**: `460` to `490` WORDS (under the hard `500`-word cap) in plain NIC/CIC ASCII introducing zero new RTI queries.
3. **One-File Upload Bundle (`Sec_Appl.pdf`)**: Strictly `< 4.5 MB`, `%PDF-1.4` header, upright Portrait A4, zero `/ObjStm` or `/XRef` streams, zero encryption:
   - **Part 1 (Main Appeal/Complaint Petition)**: Classic black-and-white A4 Serif court petition signed cleanly (`<Name> / <DD/MM/YYYY>`), with **no** `"Self-Attested"` text.
   - **Part 2 (External Supporting Proofs Only)**: Additional third-party/external proof exhibits scaled top-anchored inside safe margins and stamped `Self-Attested` + signature + `<Name> / <DD/MM/YYYY>` on every proof page.
4. **Standalone External Proof PDFs (When Needed)** + **Gmail `view=pt` Print Links** + **Rule 8 Advance-Service Email** + **Second Brain Lifecycle Sync**.

---

## Bundled Core Modules (Load When Needed)

Read these bundled reference files before drafting or modifying outputs:
- `references/statutory-rulebook.md`: Complete Financial-Sector RTI Statutory Rulebook (Section 18/19(3)/20 invocation matrix, Rule 8 RTI Rules 2012, 90-day limitation rules, SC/HC/DoPT precedents, RB-IOS, CICRA, RBI circular triggers, and 8-Level / 10-Point / 13-Trap Indian legal verification stack).
- `references/cic-second-appeal-playbook.md`: Operational playbook (`dss.cic.gov.in` auto-fetch workflow, 6-column 3-stage chronological audit matrix, 7-strike CPIO+FAA antidote arsenal, zero-new-queries maintainability lock, Part 1 vs Part 2 signature split, external proof PDF generation, Gmail `view=pt` link formatting, Rule 8 advance-service email template, Voice Card + humanizer + zero-prompt-leakage firewall, and Second Brain graph schema).

---

## Mandatory Second Brain Lifecycle Protocol

Second Brain (or the user's connected memory resolver) governs every run before drafting and after packaging.

1. **Pre-Draft Recall Gate (Run First)**:
   - Call `list_recent`, `list_projects`, `brief`, and `recall` (with `hops=1`) for the active case dossier, prior `INITIAL_RTI` and `FIRST_APPEAL` registration numbers, `[MASTER-RTI-MAP]`, failure logs, user identity profile, and Voice Card.
   - Call `get(id)` in full on every truncated memory before quoting or drafting.
2. **Cross-Stage Consistency Check**: Verify that every query pressed in the Second Appeal strictly mirrors an already-asked Section 6(1) point from the recalled Initial RTI record, and compute the exact 90-day limitation date under Section 19(3) from the FAA Order date (or 45-day FAA statutory expiry).
3. **Post-Draft Storage & Graph Linking (Run Before Finishing)**:
   - Log or update the `SECOND_APPEAL` case entry with: Disposed First Appeal Registration Number, Initial RTI Registration Number, CIC Diary / Second Appeal Registration Number (once filed, or pending submission tag), target Public Authority and linked Regulated Entity / CMS Complaint ID, Rule 8 advance-service date and recipients, exact 90-day limitation expiry, Part 1 / Part 2 page counts, and included external exhibit hashes.
   - Create directional graph links (`part_of_project`, `follows`, `caused_by`) connecting `SECOND_APPEAL` -> `FIRST_APPEAL` -> `INITIAL_RTI` -> Case Dossier.
4. **When Memory Tools Are Unavailable**: State clearly that automated memory recall/logging was skipped, verify the Initial RTI and First Appeal history directly from user-supplied files, and record the manual verification scope in the final summary.

---

## End-to-End Execution Workflow

### Phase 1: Registration Number Capture, Full Record Audit & Asset Recovery

1. **Request Disposed First Appeal Registration Number First**: Prompt immediately for the Disposed First Appeal Registration Number, together with all prior stage records (Initial RTI, CPIO reply, user replies, First Appeal, FAA Order) and any external proof files not in RTI Online.
2. **Retrieve Gmail & Drive Context**:
   - Search connected Gmail chronologically from earliest to latest (including RTI Online `noreply` receipts and CPIO/FAA/RE correspondence) so no reply or supplementary letter is missed.
   - Generate direct `view=pt` print links (`https://mail.google.com/mail/?authuser=<USER_EMAIL>&view=pt&search=all&permthid=thread-f:<DECIMAL_THREAD_ID>`) in a numbered list outside Markdown tables with sorted PDF filenames whenever email threads are needed as external Part 2 exhibits.
   - Ask for a handwritten signature image; if omitted, deep-search Google Drive, inspect candidates visually for script/language accuracy, and pass to `build_cic_pdf.py`.
3. **Build the 6-Column 3-Stage Audit Matrix**: Compare Initial RTI vs CPIO Reply vs User Replies vs First Appeal vs FAA Order line by line to expose every contradiction, unaddressed ground, selective disclosure, Section 7(2) deemed refusal, and Section 22 statutory override breach.
4. **Load Voice & Apply Humanizer**: Match the user's Writing Style / Voice Card (`match-my-writing-style`) and remove every AI tell, banned dash (`U+2014`, `U+2013`), curly quote, and workflow label (`humanizer` + `Zero Prompt Leakage`).

### Phase 2: Indian Legal Verification & Maintainability Lock

1. Enforce the 8-Level Verification Stack, 10-Point Clause Audit, and 13 Legal Trap checks from `references/statutory-rulebook.md`.
2. **Zero-New-Queries Lock**: Confirm every numbered relief traces to a verbatim Initial RTI point; move any genuinely new issue to a separate fresh Section 6(1) `financial-rti-filer` action rather than tainting CIC maintainability.
3. **Apply the 7-Strike CPIO+FAA Antidote Matrix**: Counter every CPIO and FAA defense with binding statutory sections (`2(f)`, `2(j)`, `4(1)(b)(ix)-(x)`, `4(1)(d)`, `5(3)-(5)`, `6(3)`, `7(1)-(2)`, `7(6)`, `7(8)(i)`, `8(1)(g)/(j)`, `8(2)`, `10(2)`, `18(1)(b)-(f)`, `18(3)-(4)`, `19(3)`, `19(5)`, `19(8)(a)-(b)`, `20(1)-(2)`, `22`), DoPT OMs, and SC/HC precedents (`Subhash Chandra Agarwal`, `Bhagat Singh`, `B.S. Mathur`, `Aditya Bandopadhyay`, `Kranti Associates`, `Royappa`, `Maneka Gandhi`).

### Phase 3: 500-Word NIC/CIC Portal Text & External Proof Generation (`ralph-loop`)

1. **Draft Portal Summary (`460` to `490` words)**:
   - Write inside plain NIC/CIC ASCII (zero `&` -> write `and`, zero `₹` -> write `Rs.`, zero `|`, zero `< >`, zero curly quotes, zero em/en dashes).
   - Summarize chronologically: Initial RTI Reg. No. & date -> CPIO reply & breach -> First Appeal Reg. No. & date -> FAA order/expiry & breach -> concise Point-wise Reliefs u/s `19(3)`, `18(1)`, `19(8)(b)`, and `20(1)-(2)`.
2. **Generate External Proof PDFs (When Needed)**:
   - Compile only true external proofs outside the 4 auto-fetched RTI Online records (such as Gmail thread transcripts, KFS/statement mismatch sheets, or master annexure bundles) using `assets/proof_exhibit_template.html` and `scripts/build_cic_pdf.py --mode build-proof`.
3. **Internal 5-Pass Ralph Loop**: Audit chronology -> verify citations & 90-day limitation -> lock 460-490 word NIC/CIC portal summary -> hostile Respondent counsel red-team -> run `audit_cic_filing.py --strict` until exit code `0`.

### Phase 4: `Sec_Appl.pdf` Assembly (`%PDF-1.4`), Visual Audit & Rule 8 Service

1. **Compile `Sec_Appl.pdf` (`scripts/build_cic_pdf.py`)**:
   ```bash
   python scripts/build_cic_pdf.py --mode assemble --part1-html <petition.html> --signature <sig_img> --signer-name "<Appellant Name>" --filing-date "<DD/MM/YYYY>" --external-proofs <proof1.pdf> ... --out Sec_Appl.pdf --preview-dir <png_dir>
   ```
   - Confirm Part 1 uses classic black-and-white A4 Serif court pleading style (`assets/cic_petition_template.html`) signed cleanly **without** `"Self-Attested"`.
   - Confirm Part 2 external proofs shrink proportionally top-anchored inside A4 Portrait and carry a crisp bottom `Self-Attested` + signature + `<Name>` + `<DD/MM/YYYY>` stamp on every page with zero overlapping text.
   - Confirm raw PDF starts with `%PDF-1.4`, contains zero `/ObjStm` or `/XRef` or `/Encrypt`, has all pages upright Portrait A4, and measures strictly `< 4.5 MB`.
2. **Run Mechanical Audit (`scripts/audit_cic_filing.py`)**:
   ```bash
   python scripts/audit_cic_filing.py --portal-text <portal_words.txt> --initial-rti <init_points.txt> --pdf Sec_Appl.pdf --part1-pages <N> --strict
   ```
   Verify exit code `0` (`PASS`), `460` to `490` words, zero disallowed NIC/CIC characters, zero new queries outside Initial RTI scope, and clean Part 1 vs Part 2 attestation separation. Visually inspect rendered PNG previews of Part 1 signature page and Part 2 stamped proof pages.
3. **Prepare Rule 8 Advance-Service Email & Final Delivery**:
   - Output the **Disposed First Appeal Registration Number** at line 1, live `dss.cic.gov.in` dropdown values, clean portal copy-paste text (exact word count), `Sec_Appl.pdf` summary (Part 1 pages vs Part 2 self-attested pages, `%PDF-1.4` verification, file size), Rule 8 advance-service email ready to send before submission, Gmail `view=pt` print links (if applicable), and synced Second Brain ID.
