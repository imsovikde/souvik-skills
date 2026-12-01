# Financial-Sector RTI & First Appeal Operational Playbook

Operational guide covering Stage 1 (Initial RTI u/s 6(1)), Stage 2 (First Appeal u/s 19(1)), Stage 4 (Post-PDF Final Upgrade), Gmail `view=pt` print-link generation, Google Drive signature recovery, dynamic voice matching, humanization, and Second Brain lifecycle tracking.

## Table of Contents
1. Prerequisite Collection & Gmail `view=pt` Print-Link Specification
2. Google Drive Signature Crawl & Flattening Protocol
3. Stage 1: 7-Module Anti-Deflection Initial RTI Engine
4. Stage 2: Deep Forensic CPIO-Reply Scrutiny & First Appeal Engine
5. Stage 4: Post-PDF Final Confirmation & Strategic Upgrade Engine
6. Portal Navigation Guide (`rtionline.gov.in`)
7. Dynamic Voice Matching, Humanizer & Zero-Prompt-Leakage Firewall
8. Second Brain Lifecycle Tracking & Non-Duplication Schema
9. Anonymized Templates

---

## 1. Prerequisite Collection & Gmail `view=pt` Print-Link Specification

### Step-by-Step Collection Order
1. **Ask for Uploads**: Ask the user to upload available case files (impugned Ombudsman/bank notice or closure PDF, CPIO reply and file notings for First Appeal, original RTI form/attachment for First Appeal, bank statements, credit bureau reports, or call transcripts).
2. **Audit Second Brain & Memory First**: Retrieve prior RTI numbers, non-duplication locks, case chronology, standing rules, and user profile/voice preferences before searching or drafting.
3. **Retrieve Complete Gmail Correspondence**: Search all threads matching the regulated entity, CMS/complaint ID, ticket number, prior RTI registration numbers (including `noreply-dopt@gov.in` submission confirmations), and regulatory escalations. Read messages in strict chronological order (earliest to latest).

### Exact `view=pt` Printable Gmail Link Format
When generating direct printable links so the user can print email threads to PDF for attachment:
- **NEVER** give standard inbox links (`https://mail.google.com/mail/u/0/#inbox/...` or `#all/thread-f:...`).
- **NEVER** put raw pipe characters (`|`) inside Markdown table cells alongside URLs, as raw pipes break clickable links.
- Convert hexadecimal Gmail thread IDs to unsigned 64-bit decimal integers (`int(hex_id, 16)`) when the Gmail API returns hex IDs.
- Use the exact authenticated Print View format:
  - Full thread: `https://mail.google.com/mail/?authuser=<USER_EMAIL>&view=pt&search=all&permthid=thread-f:<DECIMAL_THREAD_ID>`
  - Single message (when isolating one decisive email): `https://mail.google.com/mail/?authuser=<USER_EMAIL>&view=pt&search=all&permthid=thread-f:<DECIMAL_THREAD_ID>&simpl=msg-f:<DECIMAL_MSG_ID>`
- Format output as a clean **numbered list outside tables**, pairing each URL with a short, chronologically sorted Save-to-PDF filename:

```text
1. 01_Entity_Closure_Notice_DDMonYYYY.pdf -> https://mail.google.com/mail/?authuser=user@example.com&view=pt&search=all&permthid=thread-f:1000000000000000001
2. 02_User_Rebuttal_And_Escalation_DDMonYYYY.pdf -> https://mail.google.com/mail/?authuser=user@example.com&view=pt&search=all&permthid=thread-f:1000000000000000002
```

One click opens Gmail's automatic print dialog; the user saves each PDF with the suggested sorted filename and uploads or passes them for PDF merging.

---

## 2. Google Drive Signature Crawl & Flattening Protocol

1. **Ask User First**: Request a clean image (`.jpg` or `.png`) of the applicant's handwritten signature.
2. **Memory & Drive Deep-Search Fallback**: If the user does not upload one:
   - Check Second Brain / connected memory for a verified signature filename or Drive file ID (and check any ban warnings on mislabeled or wrong-script signature files).
   - Search connected Google Drive (`gdrive readonly search`) using terms such as `signature`, `handwritten`, `sign`, or `self-attested`.
3. **Visual Inspection Gate**: Download the candidate image to a scratch path and inspect it visually before embedding. Confirm legibility, correct script/language matching the filing, and absence of unrelated text. If multiple unlabelled files appear, show the options and ask the user to confirm.
4. **Authentic Ink Flattening**: Pass `--signature <path>` to `scripts/build_rti_pdf.py`. The script strips gray/off-white scanner backgrounds into clean transparency, crops tightly around ink strokes, and embeds the signature crisply above the printed name in Section 4 (Section 63(4) BSA Certificate & Execution Block). Never fabricate or draw a synthetic signature.

---

## 3. Stage 1: 7-Module Anti-Deflection Initial RTI Engine

Draft every Initial RTI inside `2,750` to `2,980` characters (hard ceiling `3,000`), using only the `rtionline.gov.in` character whitelist (`A-Z`, `a-z`, `0-9`, space, newline, `, . - _ ( ) / @ : & \ ? %`).

**Golden Framing Rule**: Never ask `"why"`, `"how"`, or `"whether"`, and never ask the CPIO to reopen a complaint or grant consumer redressal. Demand existing records u/s `2(f)` and `2(j)`, recorded administrative reasons u/s `4(1)(d)`, and a written confirmation of non-existence (`Binary Fork Trap`) if absent. Weave RTI sections directly inside query paragraphs rather than wasting header space on a section list.

Select and adapt the relevant modules below:

1. **Module 1: CMS File Notings, Access Audit Trail & Officer Delegation (`Secs 2(f), 4(1)(b)(ix)-(x), 4(1)(d)`)**:
   Demand chronological CMS/ticket notings, electronic audit logs recording views/downloads of applicant attachments with user ID, IST timestamp, and review duration (or confirm zero views), officer names, designations, official emails/phones u/s `4(1)(b)(ix)-(x)` (*Subhash Chandra Agarwal*), and written delegation orders authorizing any Reviewer or Assistant Manager to pass closures under RB-IOS Clause `16(1)-(2)`.
2. **Module 2: Asymmetric Timelines & Extension Approvals (`Art. 14`, `Secs 2(f), 4(1)(d)`)**:
   Where a Regulated Entity received weeks or months while the citizen received a short window (e.g., 24 hours), demand certified copies of extension approvals on file and the governing RBI SOP or circular authorizing unequal response windows (or confirm none exists).
3. **Module 3: Undisclosed RE Replies & CRPC Ingestion Logs (`Clause 14(3) RB-IOS`, `Sec 2(f)`)**:
   Demand all written replies, annexures, and backend submissions received from the Regulated Entity (or confirm zero reply sought/received), plus CRPC/CMS email ingestion logs, bounce logs, and timestamps for every applicant rejoinder.
4. **Module 4: Governing Circular / Authority for Impugned Orders or Contradictions (`Secs 2(f), 4(1)(d)`)**:
   Demand the specific RBI Master Direction, Circular, or scheme rule on file authorizing the impugned demand, contradictory office ruling (Article 14 parity), or erroneous non-appealable dismissal (or confirm none exists).
5. **Module 5: Recorded Reasons & Compensation Calculation Sheet (`Sec 4(1)(d)`, `CBSE v. Aditya Bandopadhyay`)**:
   Demand existing written calculation sheets and recorded reasons u/s `4(1)(d)` justifying nil or reduced statutory compensation (e.g., Rs. 100/day u/s `21(3)` CICRA 2005, `RBI/2023-24/72`, `RBI/DoR/2024-25/122`, or `RBI/2019-20/67`), or written confirmation that no calculation sheet was prepared.
6. **Module 6: Quality Audit, Data Leaks, Template Errors & Escalation ATRs (`Sec 5(4)-(5)`)**:
   Demand email delivery logs, dak numbers, routing notings, and Action Taken Reports (ATRs) held across notified headquarters/supervisory offices (or confirm nil action), plus supervisory quality-audit records, disposal-KPI methodology, and Internal Ombudsman referral logs (`RBI/CEPD/2025-26/381` or `382`).
7. **Module 7: Closing Statutory Enforcement Lock**:
   State plainly that this is a fresh request for existing records u/s `2(f)` and recorded reasons u/s `4(1)(d)` (distinct from any prior RTI references listed by number), invoke `Sec 22` override over `Clause 14(1)`, `Sec 5(3)` duty to assist, `Sec 5(4)-(5)` Deemed CPIO liability, `Sec 6(3)` 5-day transfer (`DoPT OM 10/2/2008-IR`), `Sec 7(6)` free supply after delay, `Sec 7(8)(i)` and `Sec 10(2)` severability reasons, `Sec 8(2)` public interest override (*Bhagat Singh*, *B.S. Mathur*), and `Secs 18, 19(5), 19(8)(b), 20(1)-(2)`.

---

## 4. Stage 2: Deep Forensic CPIO-Reply Scrutiny & First Appeal Engine

Before drafting a First Appeal u/s `19(1)` (due within 30 days of receiving the CPIO reply or expiry of the 30-day `Sec 7(1)` period):

### Step 1: Build the 5-Column Query-vs-Reply Matrix
Read the original RTI form, applicant attachment, CPIO reply, and every enclosed noting page verbatim. Map each original point (`Q1..QN`) across:
1. Original Query Scope
2. Verbatim CPIO Reply
3. Contradictions Inside CPIO's Own Enclosures (timestamps, unshared RE replies, hidden officer titles, redaction marks)
4. Primary Counter-Proof (live statements, bureau reports, Gmail receipts, call transcripts)
5. Exact Statutory & Precedent Breach

### Step 2: Deliver Plain-English CPIO Verdict + Ground Selection
Explain clearly in the user-facing summary:
- What the CPIO actually answered versus evaded, in plain everyday language.
- Whether the reply is lawful or defective (giving a direct Appeal verdict and tracking 30-day statutory timelines).
- Exact `rtionline.gov.in` **Ground For Appeal** dropdown selection:
  - `Refused access to Information Requested`
  - `No Response Within the Time Limit`
  - `Unreasonable amount of Fee required to Pay`
  - `Provided Incomplete,Misleading or False Information` (most common for evasive/redacted CPIO orders)
  - `Any Other ground`

### Step 3: Deploy the 5 Evasion Antidotes inside 2,750 to 2,980 Characters
1. **Unlawful Sec 8(1)(g)/(j) Redactions**: Pin `Sec 4(1)(b)(ix)-(x)`, *Subhash Chandra Agarwal* (SC 2019), *Bhagat Singh* (Del HC 2007), *B.S. Mathur* (Del HC 2011), `Sec 7(8)(i)`, `Sec 10(2)`, `Sec 19(5)`, and `Sec 8(2)`.
2. **False "Not Clear and Specific" Claim**: Expose exact dates/IDs already in the query and records printed in the CPIO's own enclosures; invoke `Sec 5(3)` breach and `Secs 18(1)(e)` / `20(1)` misleading-reply liability.
3. **RE Deflection / "No Information Available"**: Weaponize the reply as an official admission of zero verification on file; demand internal collection u/s `5(4)-(5)` (Deemed CPIOs) or a signed categorical certification of non-existence.
4. **Clause 14(1) / Sec 2(f) Opinion Label**: Cite `Sec 4(1)(d)`, `Sec 22` override, and *CBSE v. Aditya Bandopadhyay* proving existing calculation sheets and recorded reasons are pure `Sec 2(f)` records.
5. **Deemed Refusal & Non-Transfer**: Cite `Sec 7(1)-(2)`, `Sec 6(3)` + `DoPT OM 10/2/2008-IR` (5-day cap), and `Sec 7(6)` free supply.
6. **Mandatory Closing Prayer**: Request VC/audio personal hearing, a point-wise speaking order within 30 days u/s `19(6)` (`DoPT OM 1/32/2013-IR`, *Kranti Associates*), free supply u/s `7(6)` or signed non-existence certification, and notice of CIC Second Appeal (`19(3)`), Complaint (`18(1)(e)-(f)`), `20(1)` penalty (Rs. 250/day up to Rs. 25,000), `20(2)` service disciplinary action (RBI Staff Regs 1948 or PSU Bank Officer D&A Regs), and `19(8)(b)` compensation.

---

## 5. Stage 4: Post-PDF Final Confirmation & Strategic Upgrade Engine

Run this final pass immediately after generating a Stage 1 or Stage 2 PDF when requested or before high-stakes filing:
1. Clear execution fatigue and re-audit every query against the full Second Brain non-duplication lock, primary uploads, and Gmail dates.
2. Attack every line as hostile respondent CPIO/FAA/Ombudsman counsel to close any subtle `"why"`, `"how"`, `"whether"`, `Sec 8(1)(g)/(j)`, or `Sec 2(f)` escape hatch.
3. Verify zero prompt leakage and zero AI tells.
4. **Automatic Parity Lock**: If upgrading the portal text alters Section 1 or legal grounds, immediately update the HTML, regenerate and re-verify the `< 1 MB` PDF, and update any companion email in the same turn.
5. Output the upgraded portal text, a concise What-Changed-and-Why table, legal boundary confirmation, and updated Second Brain handoff ID.

---

## 6. Portal Navigation Guide (`rtionline.gov.in`)

Provide exact portal fields in the final handoff summary:
- **RBI Filings**: Ministry/Department `Ministry of Finance` -> `Department of Financial Services` -> Public Authority `Reserve Bank of India` (verify live sub-office/CPIO portal prompt if applicable; First Appeals link directly to the prior RTI Registration No. and named FAA from the CPIO order).
- **PSU Bank Filings**: `Ministry of Finance` -> `Department of Financial Services` -> exact Public Sector Bank name (e.g., `Punjab National Bank`, `State Bank of India`, etc.).
- **Upload Attachment**: Single PDF `<= 12` uppercase alphanumeric chars before `.pdf`, strictly `< 950,000` bytes (`< 1 MB`), 100% vector-selectable text.

---

## 7. Dynamic Voice Matching, Humanizer & Zero-Prompt-Leakage Firewall

### Voice Matching (`match-my-writing-style`)
1. Search Second Brain and Google Drive for the triggering user's saved Voice Card (e.g., `Writing Style & Voice Card`).
2. If none exists, sample 3 to 5 of the user's own sent emails or formal documents (via Gmail or Drive) to extract sentence length distribution, opening/closing habits, precision level, and punctuation preferences.
3. Apply that authentic personal voice to explanatory prose and companion emails, while keeping statutory portal text strictly within `rtionline.gov.in` ASCII bounds and High Court Indian advocacy register.

### Bundled Humanizer & Anti-Leakage Rules
- **Banned Punctuation**: Zero em dashes (`U+2014`), zero en dashes (`U+2013`), zero curly quotes (`U+2018`, `U+2019`, `U+201C`, `U+201D`).
- **Banned AI Patterns**: No `"not X, but Y"` contrasts, no one-line dramatic closers, no staged openers (`Let's dive in`, `To be clear`, `Here's the thing`), no forced triads, no copula dodges (`serves as`, `stands as`), no shallow `-ing` riders, and no AI clichés (`delve`, `crucial`, `pivotal`, `testament`, `underscores`, `meticulous`, `holistic`, `synergistic`, `landscape`, `robust`, `tapestry`).
- **Supreme Zero Prompt Leakage (Outward Firewall)**: Never output internal workflow or gate confirmations (`VERIFIED FRESH`, `NON-DUPLICATE FILING`, `Non-Duplication Lock`, `1:1 Mirror`, `Strictly Excluded`, character-count annotations, postmaster workaround notes, privacy-masking notes) or raw dictated slang (`loophole`, `destroys`, `hypocrisy`, `break the neck`, `smoking gun`, `forensic proof`) inside any RTI text, PDF, or recipient email. Apply the **Senior Advocate Test**: would a High Court advocate who never saw the chat prompt write that sentence?
- **RBI / Bank Mail Gateway Hygiene (When Drafting Companion Emails)**: Keep subjects concise (`<= 120` chars), never put `noreply` or bounce-prone `cepd@rbi.org.in` in recipients (use verified `crpc@rbi.org.in`, `cepdco@rbi.org.in`, `cgmcepd@rbi.org.in`, `cpiocepd@rbi.org.in`, `cpiorbi@rbi.org.in` in `To:`, keep attachments under gateway caps, and mask sensitive footer PII such as mobile, PAN, Aadhaar, CKYC, and full account numbers unless specifically required).

---

## 8. Second Brain Lifecycle Tracking & Non-Duplication Schema

Store and update records sequentially in the user's active Second Brain project after every draft or filing update:

1. **Case Filing Record (`remember` or `append`)**:
   - Stage (`INITIAL_RTI` / `FIRST_APPEAL`) and current lifecycle status (`DRAFT_READY`, `FILED_PENDING_REPLY`, `CPIO_DISPOSED`, `FIRST_APPEAL_FILED`, `FAA_DISPOSED`, `READY_FOR_CIC_SECOND_APPEAL`).
   - Official Registration No. (`RBIND/R/E/...`, `RBIND/A/E/...`, `<BANK>/R/E/...`, or `[PENDING_SUBMISSION]` until confirmed).
   - Target Regulator / Public Authority (`Reserve Bank of India - ORBIO / CRPC / CEPD` or `<PSU Bank Name>`), Linked Regulated Entity, and Ombudsman CMS / CPGRAMS Complaint ID.
   - Exact point-by-point locked queries (`Q1..QN`) and strict non-duplication cutoff timestamp.
   - PDF filename, byte size, SHA-256 exhibit prefixes, and rejected files log.
2. **Master Non-Duplication Lock Update (`append`)**: Append every newly locked filing and registration number to the user's master RTI non-duplication lock entry.
3. **Directional Graph Links (`link`, sequentially)**:
   - `source: new_filing_id` -> `part_of_project` -> `project_hub_id` (if a project hub exists)
   - `source: first_appeal_id` -> `follows` -> `initial_rti_id` (both episodic)
   - `source: new_filing_id` -> `relates_to` -> `non_duplication_lock_id` / `case_dossier_id`
   - `source: new_filing_id` -> `caused_by` -> `impugned_order_or_failure_id`

---

## 9. Anonymized Templates

### A. Stage 1 Portal Text Skeleton (`2,750 to 2,980` chars, whitelist ASCII)

```text
Subject: CMS Audit Logs, Delegation & Recorded Reasons: [DATE] [ENTITY] [COMPLAINT_NO]

Applicant: [APPLICANT_NAME] (S/o [PARENT_NAME]), [CITY_STATE_PIN], [EMAIL].
Scope: Post-[CUTOFF_DATE] records and [ORDER_DATE] [CLAUSE] closure of [COMPLAINT_NO], distinct from prior RTIs [LIST_PRIOR_REGS_OR_NONE].

Furnish certified records u/s 2(f), 2(j) and reasons u/s 4(1)(d) RTI Act 2005 (or confirm non-existence in writing):

1. Complete CMS action log, internal file notings, and PDF access audit log recording every view/download of Applicant PDFs on [COMPLAINT_NO] ([START_DATE] to [END_DATE]) with user ID, IST timestamp, and review duration (or confirm zero views), plus name, designation, official email, and office phone u/s 4(1)(b)(ix)-(x) (Subhash Chandra Agarwal, B.S. Mathur) of every dealing officer, Reviewer, and approving officer, with written delegation order u/c 16(1)-(2) RB-IOS.
2. [MODULE 2 / 3 / 4: Asymmetric timeline SOP or undisclosed RE submissions u/c 14(3) and CRPC email ingestion logs, or confirm zero reply sought/received.]
3. [MODULE 5 / 6: Governing RBI circular authorizing impugned act, Art. 14 parity records, Sec 4(1)(d) recorded reasons (Kranti Associates), existing compensation calculation sheet u/s 21(3) CICRA / RBI/2023-24/72 / RBI/DoR/2024-25/122 / RBI/2019-20/67, or higher-authority ATRs.]
4. Sec 22 overrides Clause 14(1). Invoke Sec 5(3)-(5) Deemed CPIO liability, Sec 6(3)/DoPT OM 10/2/2008-IR 5-day transfer, DoPT OM 1/32/2013-IR, Sec 7(6) free supply, Sec 7(8)(i), Sec 8(2) (Bhagat Singh), Sec 10(2), Sec 18, Sec 19(5), Sec 19(8)(b), Sec 20(1)-(2) (Aditya Bandopadhyay). See [FILENAME].pdf.
```

### B. Stage 2 First Appeal Portal Text Skeleton (`2,750 to 2,980` chars, whitelist ASCII)

```text
First Appeal u/s 19(1) RTI Act 2005 to [FAA_NAME_AND_DESIGNATION], [PUBLIC_AUTHORITY]
RTI: [RTI_REG_NO] ([RTI_DATE]), CPIO Ref: [CPIO_REF] ([CPIO_DATE], [CPIO_NAME]), Linked CMS: [COMPLAINT_NO]

GROUND: Provided Incomplete, Misleading or False Information (Secs 18(1)(e) & 20(1)). CPIO disposal is non-speaking and contrary to statute:

1. Q1 - [DEFECT HEADING]: [Point-by-point contradiction quoting CPIO text vs enclosed file notings/RE proof; cite Sec 4(1)(b)(ix)-(x), Subhash Chandra Agarwal, Bhagat Singh, B.S. Mathur, Sec 7(8)(i), Sec 10(2), Sec 19(5), Sec 8(2).]
2. Q2 - [DEFECT HEADING]: [Cite Sec 5(3) duty to assist vs enclosed records; demand Sec 5(4)-(5) Deemed CPIO collection or signed non-existence certificate.]
3. Q3 - [DEFECT HEADING]: [Cite Sec 4(1)(d), Sec 22 override over Clause 14(1), CBSE v. Aditya Bandopadhyay for existing sheets/reasons.]

PRAYER: Grant VC/audio hearing and pass a speaking order within 30 days u/s 19(6) (DoPT OM 1/32/2013-IR, Kranti Associates) directing free certified supply u/s 7(6) or signed certification of non-existence. Non-compliance triggers CIC Second Appeal u/s 19(3) & Complaint u/s 18(1)(e)-(f) (Secs 18(3)-(4), Rs. 250/day up to Rs. 25,000 u/s 20(1), applicable conduct rules u/s 20(2), and compensation u/s 19(8)(b)).

[APPLICANT_NAME] (S/o [PARENT_NAME])
```
