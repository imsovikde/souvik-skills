---
name: financial-rti-filer
description: "Draft, verify, and compile filing-ready Initial RTI applications (Section 6(1)) and First Appeals (Section 19(1)) for India's financial regulators and PSU banks on rtionline.gov.in, with Second Brain lifecycle tracking, Gmail print-view exhibit links, Google Drive signature recovery, Indian legal verification, voice-matched human prose, and signed under-1-MB selectable vector PDFs. Use when filing an Initial RTI or First Appeal against the Reserve Bank of India (ORBIO, CRPC, CEPD, DoS, DoR, Governor Secretariat), any PSU bank under Section 2(h), or DFS, auditing a CPIO reply for evasion, or running a post-PDF upgrade before submission."
---

# Financial RTI Filer (Initial RTI & First Appeal)

End-to-end filing engine for Section 6(1) Initial RTI applications and Section 19(1) First Appeals on `rtionline.gov.in` targeting India's Reserve Bank of India (ORBIO, CRPC, CEPD, DoS, DoR, Enforcement, Inspection, CVO, Regional Directors, Governor Secretariat), all 12 Indian Public Sector Undertaking (PSU) banks under Section 2(h) of the RTI Act, 2005, and the Department of Financial Services (DFS). This skill replaces standalone manual master prompts and bundles legal verification, voice matching, humanization, Quicksand-Montserrat vector PDF assembly, and deterministic portal audits in one self-contained package.

## Supreme User Instruction Override

Any explicit instruction provided by the user at trigger time (custom priority targets, specific defects to press, extra proof files, custom PDF filename, or companion escalation emails) overrides default workflow steps in this skill. If a requested instruction conflicts with a hard statutory boundary (for example, introducing grievance-redressal demands outside Section 2(f)) or a portal cap (`rtionline.gov.in` 3,000-character limit, permitted character whitelist, or 1 MB upload ceiling), state the exact conflict plainly in 1 to 3 sentences, show the safe statutory alternative, and proceed cleanly once confirmed.

## How to Use

### Trigger Scenarios
- **Stage 1 (Initial RTI, Section 6(1))**: Preparing a new `rtionline.gov.in` request against RBI or a PSU bank following an Ombudsman closure, CRPC email drop, bank grievance denial, failed transaction, or credit bureau reporting dispute.
- **Stage 2 (First Appeal, Section 19(1))**: Auditing an impugned CPIO reply, attachment bundle, or deemed refusal after 30 days, and drafting a point-by-point First Appeal before the First Appellate Authority (FAA).
- **Stage 4 (Post-PDF Final Upgrade)**: Running a zero-fatigue hostile red-team pass immediately after PDF generation to close remaining CPIO/FAA/Ombudsman escape hatches and re-sync the PDF and companion email.

### Prerequisites
1. **Case Files & Proof Documents**: Impugned Ombudsman notice/closure PDF, CPIO reply and attached notings (for Stage 2), prior RTI form PDF (for Stage 2), bank/CIC replies, statements, or call transcripts.
2. **Connected Tools (Recommended)**: Second Brain (or active memory resolver) for non-duplication and case lifecycle tracking; Gmail for chronological correspondence retrieval and printable `view=pt` exhibit links; Google Drive for handwritten signature recovery and Voice Card loading.
3. **Signature Image**: Upload a handwritten signature image, or allow Drive/memory deep-search to locate and flatten an existing signature asset.

### Outputs Produced
1. **Direct Printable Gmail Exhibit Links**: Clean numbered list of `view=pt` URLs paired with short, sorted PDF filenames (when Gmail threads provide primary proof).
2. **Portal-Locked Text**: Copy-pasteable `2,750` to `2,980` character draft strictly passing the `rtionline.gov.in` permitted character whitelist.
3. **Signed Vector PDF (`< 950,000` bytes / `< 1 MB`)**: `<= 12` uppercase alphanumeric filename stem, Quicksand-Montserrat booktabs layout, 100% selectable text, flattened handwritten signature inside the Section 63(4) BSA 2023 certificate and execution block, and deduplicated SHA-256 exhibit bundle.
4. **CPIO Reply Verdict / Portal Guide**: Plain-language breach summary (Stage 2), exact `rtionline.gov.in` Ministry/Public Authority and Ground dropdown selections, included-vs-rejected exhibit log, and Second Brain memory sync confirmation.

---

## Bundled Core Modules (Load When Needed)

Read these bundled reference files before drafting or modifying outputs:
- `references/statutory-rulebook.md`: Complete Financial-Sector RTI Statutory Rulebook (portal specs, 20-row RTI Act 2005 invocation matrix, SC/HC/DoPT/BSA precedents, RB-IOS, CICRA, RBI circular triggers, binary fork traps, 8-level Indian legal verification protocol, and 13 legal traps).
- `references/rti-and-first-appeal-playbook.md`: Detailed operational playbook (Gmail `view=pt` link builder, Google Drive signature crawl protocol, 7-module Initial RTI anti-deflection engine, Deep Forensic CPIO-Reply Scrutiny Protocol, Stage 4 post-PDF upgrade engine, dynamic Voice Card + humanizer + zero-prompt-leakage firewall, Second Brain graph schema, and anonymized templates).

---

## Mandatory Second Brain Lifecycle Protocol

Second Brain (or the user's connected memory resolver) governs every run from start to finish. Never guess prior filings or rely on truncated recall snippets.

1. **Pre-Draft Recall Gate (Run First)**:
   - Call `list_recent`, `list_projects`, `brief`, and `recall` (with `hops=1`) for non-duplication locks (`[NON-DUPLICATION-RTI-LOCK]`, `[MASTER-RTI-MAP]`), prior Initial RTI and First Appeal registration numbers, active case dossiers, failure logs, gateway rules, user identity profile, and Voice Card.
   - Always call `get(id)` in full on every truncated memory before quoting, asserting, or drafting from it.
   - **Zero-Duplication Rule**: Never repeat any query already covered in an earlier Initial RTI on the same complaint or public authority. If a prior RTI exists on the same entity/complaint, scope the fresh Stage 1 request strictly to post-cutoff notices, new orders, or previously unasked records.
2. **Post-Draft Storage & Graph Linking (Run Before Finishing)**:
   - Store or append the newly drafted/filed RTI or First Appeal entry in the active case project sequentially so no MCP writes drop.
   - Record: exact stage (`INITIAL_RTI` or `FIRST_APPEAL`), registration number once generated (or pending filing tag), completion status across stages, target regulator/public authority, linked regulated entity (including Ombudsman/CMS/CPGRAMS ID), locked point-by-point query scopes, PDF filename, SHA-256 exhibit map, and rejected files.
   - Link entries directionally (`part_of_project`, `follows`, `caused_by`, `relates_to`) to the master non-duplication lock and case dossier so future Initial, First Appeal, and CIC Second Appeal runs inherit an unbroken audit trail.
3. **When Memory Tools Are Unavailable**: State clearly that automated memory recall/logging was skipped, ask the user for any prior RTI registration numbers on the matter, and note the unverified non-duplication scope in the final summary.

---

## End-to-End Execution Workflow

### Phase 1: Prerequisite Collection, Gmail Retrieval & Signature Crawl

1. **Ask for Uploads & Inspect Workspace**: Prompt the user to upload available case files, closure orders, CPIO replies (Stage 2), and proof documents. Read every uploaded file verbatim.
2. **Retrieve Full Gmail Chronology & Print Links**:
   - If Gmail is connected, search and read all relevant threads chronologically (earliest to latest), including `noreply` RTI confirmation receipts so prior filings are never missed.
   - Generate direct printable Gmail links using the exact `view=pt` print-view specification documented in `references/rti-and-first-appeal-playbook.md` (`https://mail.google.com/mail/?authuser=<USER_EMAIL>&view=pt&search=all&permthid=thread-f:<DECIMAL_THREAD_ID>`), converting hexadecimal IDs to decimal if needed.
   - Present printable links in a **numbered list outside Markdown tables** paired with short, sorted Save-to-PDF filenames (`01_Entity_Notice_DDMonYYYY.pdf`, `02_CRPC_Reply_DDMonYYYY.pdf`) so the user can print each thread to PDF and attach it cleanly.
3. **Locate & Prepare Signature Image**:
   - Ask the user to upload a handwritten signature image.
   - If none is uploaded, search Second Brain and deep-search connected Google Drive for handwritten signature assets (`signature`, `handwritten`, etc.). Visually inspect candidate images to confirm script/language match (reject mislabeled or wrong-script files).
   - Pass the chosen signature path to `scripts/build_rti_pdf.py --signature <path>` so the script removes paper background shading cleanly and embeds an authentic crisp ink signature.
4. **Load User Voice & Apply Humanizer**:
   - Retrieve the user's Writing Style & Voice Card from memory or Google Drive (`match-my-writing-style` protocol), or analyze 3+ recent sent emails/docs to capture sentence rhythm, tone, and punctuation habits.
   - Translate rough or emotional voice dictation silently into restrained, High Court-grade Indian statutory prose. Eliminate all AI tells, banned dashes (`U+2014`, `U+2013`), curly quotes, and internal workflow labels (`Zero Prompt Leakage`).

### Phase 2: Primary-Source Legal Grounding (`indian-legal-verification`)

1. Apply the 8-Level Legal Verification Protocol and 10-Point Clause Audit from `references/statutory-rulebook.md`.
2. Verify every statute, DoPT OM, RBI Master Direction/Circular, RB-IOS clause (verifying active RB-IOS 2021 vs 2026 numbering directly from the impugned order and official RBI sources), and SC/HC ruling before citing. Never invent or guess citations.
3. Enforce Trap guards: never frame a Stage 1 query as `"why"`, `"how"`, `"whether"`, or grievance reopening (*Aditya Bandopadhyay* bar); distinguish discretionary compensation ceilings (such as Ombudsman loss ceilings) from mandatory liquidated entitlements (such as Rs. 100/day credit-dispute or TAT compensation).

### Phase 3: Stage-Specific Drafting & Adversarial Red-Team Loop (`ralph-loop`)

Select the workflow matching the user's stage:

- **Stage 1 (Initial RTI u/s 6(1))**:
  1. Select applicable modules from the 7-Module Anti-Deflection Engine (`references/rti-and-first-appeal-playbook.md`).
  2. Pair every record demand with a **Binary Fork Trap** (`"...or confirm non-existence / zero views / nil action / zero reply sought in writing"`).
  3. Weave RTI Act sections (`2(f)`, `2(j)`, `4(1)(b)(ix)-(x)`, `4(1)(d)`, `5(3)-(5)`, `6(3)`, `7(1)`, `7(6)`, `7(8)(i)`, `8(1)(g)/(j)`, `8(2)`, `10(2)`, `18`, `19(5)`, `19(8)(b)`, `20(1)-(2)`, `22`) inside substantive passages rather than a header wall.

- **Stage 2 (First Appeal u/s 19(1))**:
  1. Collect the original RTI form, applicant attachment, CPIO reply, and CPIO-enclosed file notings/RE replies.
  2. Run the **Deep Forensic CPIO-Reply Scrutiny Protocol** (build a Query-vs-Reply-vs-Noting-vs-Proof-vs-Breach matrix catching mechanical `Sec 8(1)(g)/(j)` officer redactions, false `"not clear"` claims violating `Sec 5(3)`, RE deflections, `Sec 7(2)` deemed refusals, omitted `Sec 5(4)-(5)` / `Sec 6(3)` transfers, and `Clause 14(1)` summary excuses violating `Sec 22`).
  3. Draft point-by-point refutations grounded in `Subhash Chandra Agarwal`, `Bhagat Singh`, `B.S. Mathur`, `CBSE v. Aditya Bandopadhyay`, `Kranti Associates`, `E.P. Royappa`, `Maneka Gandhi`, `DoPT OM 10/2/2008-IR`, and `DoPT OM 1/32/2013-IR`, closing with the mandatory Stage 2 prayer (VC/audio hearing, 30-day speaking order u/s `19(6)`, free disclosure u/s `7(6)` or signed non-existence certificate, and notice u/s `18`, `19(3)`, `19(8)(b)`, `20(1)-(2)`).

- **Internal 5-Pass Ralph Loop (Mandatory Before Final PDF)**:
  1. **Pass 1 (Audit)**: Cross-check every date, IST timestamp, CMS/RTI ID, amount, and non-duplication boundary against primary uploads and Second Brain.
  2. **Pass 2 (Law)**: Confirm every statutory section, circular, and precedent against `references/statutory-rulebook.md` and primary sources.
  3. **Pass 3 (Portal Draft)**: Compress portal text strictly into `2,750` to `2,980` characters within the `rtionline.gov.in` whitelist.
  4. **Pass 4 (Hostile CPIO/FAA Red-Team)**: Attack every sentence as respondent legal counsel trying to reject, redact, deflect, or dismiss; eliminate any remaining `"why"`, opinion, privacy blackout, or redressal escape hatch.
  5. **Pass 5 (Humanizer, Leakage & Mechanical Verification)**: Run `scripts/audit_rti_filing.py --portal-text <portal.txt> --draft-text <html_or_md> --strict` and iterate until exit code `0`.

### Phase 4: Vector PDF Assembly, Visual Audit & Post-PDF Final Upgrade

1. **Deduplicate & Filter Exhibits**: Hash all candidate proof PDFs/images, keep only decisive primary evidence directly establishing the defect, reject blanks/duplicates/irrelevant pages, and log included vs rejected files.
2. **Compile & Merge (`build_rti_pdf.py`)**:
   - Adapt `assets/rti_template.html` (Montserrat Bold headings, Quicksand body/tables, `#7A1C24` deep burgundy header banner, booktabs tables, verbatim Section 1 portal text, Section 2 chronology/scrutiny matrix, Section 3 statutory grounds, Section 4 Sec 63(4) BSA 2023 certificate + flattened signature + masked KYC block, Section 5 Schedule of Annexed Primary Exhibits with 12-char SHA-256 prefixes and page ranges).
   - Run:
     ```bash
     python scripts/build_rti_pdf.py --html <front.html> --signature <sig_img> --exhibits <ex1.pdf> <ex2.pdf> --out <OUT12.pdf> --preview-dir <png_dir>
     ```
   - Confirm: filename stem `<= 12` uppercase alphanumeric chars, size strictly `< 950,000` bytes (`< 1 MB`), 100% selectable vector text on front matter, `>= 85%` fill on flowing pages, `>= 25%` fill on final front-matter page, and visually inspect rendered PNGs.
3. **Final Mechanical Audit (`audit_rti_filing.py`)**:
   ```bash
   python scripts/audit_rti_filing.py --portal-text <portal.txt> --pdf <OUT12.pdf> --strict
   ```
   Verify exit code `0` (`PASS`), zero disallowed portal characters, zero banned dashes/slop/leakage, zero unmasked PII, and 1:1 verbatim parity between `--portal-text` and Section 1 inside the PDF.
4. **Stage 4 Post-PDF Upgrade (When Triggered or Finalizing Complex Filings)**: Re-run the hostile red-team pass after PDF creation; if any portal edit occurs, immediately regenerate `<OUT12.pdf>`, update any companion email for parity, re-run `audit_rti_filing.py --strict`, and record the What-Changed-and-Why summary.
5. **Sync Second Brain & Deliver**: Log/link the finalized filing record in Second Brain, then output the downloadable PDF, clean copy-pasteable portal text block (with character count and `0 disallowed characters`), exact `rtionline.gov.in` Ministry/Public Authority and Ground selections, included-vs-rejected exhibit summary, printable Gmail link list (if applicable), and Second Brain Memory ID.
