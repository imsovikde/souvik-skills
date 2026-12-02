---
name: rti-filer
description: "Draft, verify, and compile filing-ready Initial RTI applications (Section 6(1), including Section 7(1) 48-hour Life and Liberty provisos) and First Appeals (Section 19(1)) against any Indian public authority under Section 2(h) across rtionline.gov.in, all 28 state and 8 UT RTI portals, and offline postal authorities. Supports Zero-Document autonomous public-record research, uploaded evidence with Gmail print-view links, handwritten signature flattening, Second Brain lifecycle tracking, Indian legal verification, voice-matched prose, and signed under-1-MB selectable vector PDFs. Use whenever preparing an Initial RTI or First Appeal against any Central Ministry, NHAI, PSU, regulatory body, municipal corporation, panchayat, state department, collectorate, police unit, university, court administration, or utility."
---

# Universal RTI Filer (Initial RTI & First Appeal)

End-to-end filing skill for **Section 6(1) Initial Right to Information (RTI) applications** (including the **Section 7(1) 48-hour Life and Liberty proviso**) and **Section 19(1) First Appeals** against any Indian Public Authority under **Section 2(h)** of the RTI Act, 2005 (`rtionline.gov.in`, all 28 State and 8 Union Territory [UT] portals, and offline India Post Speed Post authorities). This skill bundles its statutory legal-verification stack, Quicksand-Montserrat vector PDF assembly, vector stream compression, voice-matching checks, and deterministic Python portal validation inside this folder so it operates standalone without external skill dependencies.

*For Central or State Information Commission Second Appeals (`Section 19(3)`) and concurrent Complaints (`Section 18(1)`), use `rti-second-appeal`.*

## Supreme User Instruction Override

Any explicit instruction provided by the user at trigger time (specific departments, Life and Liberty urgency, extra factual points, custom PDF filename stems, state portal formatting, or companion notices) overrides default steps in this skill. Available validator/builder override flags include `--stage first-appeal`, `--mode state|postal`, `--allow-question-mark`, `--min-chars` / `--max-chars`, and `--allow-custom-filename`. If a requested instruction conflicts with a hard statutory maintainability rule (such as framing an open-ended `"why"` opinion question or grievance-reopening demand outside `Section 2(f)`), or breaches a hard portal limit (`rtionline.gov.in` 3,000-character limit, permitted character whitelist, or 1 MB PDF ceiling), explain the exact conflict in 1 to 3 concise sentences, present the legally valid alternative, and proceed once aligned.

## How to Use

### Trigger Scenarios
1. **Zero-Document Initial RTI (`Section 6(1)` / `Section 7(1)`)**: The user provides a topic, location, project, road, tender, scheme, inspection issue, or public authority without uploading documents (e.g., filing to the National Highways Authority of India [NHAI], Ministry of Road Transport and Highways [MoRTH], a Municipal Corporation, District Collectorate, Public Sector Undertaking [PSU], or University). Run targeted `.gov.in` / `.nic.in` web research (applying the bundled Section 5 verification protocol in `references/01-rti-act-dopt-and-state-corpus.md`) to retrieve governing statutes, technical manuals (Central Public Works Department [CPWD], Indian Roads Congress [IRC], General Financial Rules [GFR]), Comptroller and Auditor General (CAG) / Parliament records, tender IDs, and Section 4(1)(b) Central Public Information Officer (CPIO) directories. If live search yields no Work/Tender ID, anchor the request to exact highway/ward/year identifiers and demand the active Contract/Work Order ID as Point 1. Convert every finding into date-bound `Section 2(f)` record requests paired with written non-existence clauses.
2. **Uploaded-Proof Initial RTI (`Section 6(1)`)**: The user supplies complaint orders, notices, correspondence, photos, or Gmail/Drive records against a public authority or regulator. Retrieve chronological correspondence, emit `view=pt` Gmail print-view URLs when mail is connected, embed a flattened handwritten signature inside an under-1-MB selectable vector PDF, and enforce non-duplication locks.
3. **First Appeal (`Section 19(1)`)**: Audit an impugned CPIO reply, enclosure bundle, improper `Section 8` refusal, delayed `Section 6(3)` handling, or deemed refusal after 30 days (or 48 hours for Life and Liberty), verify 30-day limitation u/s `19(1)` (drafting sufficient-cause condonation u/s `19(1)` proviso if late), and draft point-by-point refutations before the First Appellate Authority (FAA).
4. **State Portal or Offline Postal Filing**: Generate a `Section 6(1)` or `Section 19(1)` packet formatted for the applicable State/UT portal or physical Speed Post dispatch with exact state fees (`Rs. 10` to `Rs. 100`), accepted instruments (Indian Postal Order [IPO], Demand Draft [DD], Court-Fee Stamp, Treasury Challan, or Below Poverty Line [BPL] exemption), `From`/`To` postal block (`{{POSTAL_HEADER_BLOCK}}`), and verification blocks.

### Prerequisites & Runtime Dependencies
- **Target Issue & Jurisdiction**: Description of the public record gap, project, or grievance plus target department/region (auto-resolved to Central `rtionline.gov.in` vs State/UT vs Postal if omitted).
- **Evidence (Optional for Initial RTI; Required for First Appeal)**: Uploaded documents, prior Initial RTI form PDF, CPIO reply PDF/text (for Stage 2), and email history.
- **Handwritten Signature (Optional)**: Uploaded image or runtime search across connected Google Drive / memory (`build_rti_pdf.py` strips paper background shading into transparent ink; if omitted, instruct the user to sign the printed PDF before manual/postal upload).
- **Connected Memory / Workspace Tools (Optional)**: Second Brain (or active memory resolver), Gmail (`view=pt` print links), and Google Drive (signature + Voice Card). All personal data resolves dynamically at runtime; zero personal identifiers appear inside skill files.
- **Local Toolchain**: Python 3.10+ with `pypdf` and `pillow` (required for multi-page PDF merge, structural audit, and EXIF-safe image exhibits), plus either `weasyprint` or headless Chrome/Chromium/Edge for HTML-to-PDF rendering. Optional `pypdfium2` enables PNG fill previews, and optional `pikepdf`/`fontTools`/`qpdf` improve vector compression. If PDF or browser dependencies are missing locally, inspect and install/fallback explicitly rather than skipping verification.

### Deliverables Produced
1. **Portal-Locked Text**: Copy-pasteable `2,750` to `2,980` character text for `rtionline.gov.in` adhering to the permitted character whitelist from the official Citizen Manual (`um_citizen.pdf`, zero quotes, semicolons, brackets, exclamation marks, em/en dashes, or rupee symbols), or state/postal copy under `--mode state|postal`.
2. **Signed Selectable Vector PDF (`< 950,000` bytes / `< 1 MB`)**: `<= 12` uppercase alphanumeric stem (unless `--allow-custom-filename`), Quicksand-Montserrat booktabs layout compiled from `assets/rti_filing_template.html`, 100% selectable text across body pages, Section 63(4) Bharatiya Sakshya Adhiniyam (BSA), 2023 Part A certificate with flattened handwritten signature, and SHA-256 deduplicated exhibits.
3. **Direct Printable Gmail Exhibit Links (When Gmail Is Used)**: Numbered list outside Markdown tables using authenticated `view=pt` URLs paired with sorted PDF filenames.
4. **Portal Dropdown, Offline Fee & CPIO Scrutiny Summary**: Exact `rtionline.gov.in` Ministry/Public Authority and First Appeal ground selection, State fee mode table (if State/Postal), 5-column Query-vs-Reply breach matrix (for First Appeals), and Second Brain sync confirmation.

---

## Bundled Reference Library

Read these companion files in `references/` before drafting or modifying templates:
- `references/01-rti-act-dopt-and-state-corpus.md`: RTI Act, 2005 Sections 1 to 31, RTI Rules 2012 Rules 1 to 15, chronological Department of Personnel and Training (DoPT) Office Memoranda (OMs), verified fees/portals across all 28 States and 8 UTs, 8-Level Legal Verification Stack, and 13 statutory trap guards.
- `references/02-government-offices-and-evasion-matrix.md`: All-India Section 2(h) Public Authority Directory (Union Ministries, Constitutional/Statutory/Regulatory Bodies, Central & State PSUs, Infrastructure/Urban/Panchayat Bodies, Police/Vigilance/Revenue/Judiciary Admin/Education/Health/Utilities) + CPIO evasion and Section 8 exemption refutation matrix + administrative-law doctrine guide.
- `references/03-zero-doc-research-portal-and-pdf-playbook.md`: Zero-Document deep-research workflow, `rtionline.gov.in` live character/field specifications, State/Postal workflows (including Template C postal letter format), Gmail `view=pt` formatting, Drive signature recovery, `assets/rti_filing_template.html` compilation & vector compression steps, voice matching firewall, Second Brain graph schema, and anonymized Stage 1/2/Postal skeletons.

---

## Mandatory Second Brain Lifecycle Protocol

Second Brain (or the active memory resolver) runs before drafting and after verification whenever connected:
1. **Pre-Draft Recall Gate**:
   - Call `list_recent`, `list_projects`, `brief`, and `recall` (with `hops=1`) to retrieve existing non-duplication locks (`[NON-DUPLICATION-RTI-LOCK]`, prior RTI numbers on the same project/authority), failure logs, user identity particulars, and Voice Card.
   - Always call `get(id)` in full on every truncated hit before relying on it.
   - **Zero-Duplication Rule**: Never repeat an already-filed Initial RTI query on the same complaint, work package, or office. Scope fresh requests strictly to unasked records, post-cutoff developments, or distinct custodians.
2. **Post-Verification Storage & Directional Linking**:
   - Store or append the finalized `INITIAL_RTI` or `FIRST_APPEAL` record sequentially inside the active case project, capturing: stage, registration number (or pending filing marker), target Public Authority u/s 2(h), filing mode (`rtionline.gov.in` / State Portal / Speed Post), Life and Liberty invocation status, locked query scope, PDF filename, SHA-256 exhibit manifest, and rejected duplicate files.
   - Link directionally (`part_of_project`, `follows`, `caused_by`, `relates_to`) to the case hub and non-duplication lock.
3. **When Memory Tools Are Unavailable**: State clearly that automated memory recall/logging did not run, confirm prior RTI history directly with the user, and record unverified non-duplication scope in the final summary.

---

## End-to-End Execution Workflow

### Phase 1: Context Gathering, Jurisdiction Routing & Research

1. **Identify Mode (Uploaded Proofs vs Zero-Document)**:
   - Read every uploaded file verbatim. Never guess missing registration numbers, dates, work IDs, or names.
   - If the user provides **no uploaded files** (Zero-Document Initial RTI), run targeted `.gov.in` / `.nic.in` web research (`references/03-zero-doc-research-portal-and-pdf-playbook.md`) to retrieve active CPIO/FAA details u/s 4(1)(b), governing statutory duties, tender/sanction identifiers, and record custody rules.
2. **Classify Public Authority Under Section 2(h)**:
   - Route strictly between **Central Government / Central PSU / UT Central body (`rtionline.gov.in`)** and **State / Municipal / State Police / State PSU (`State RTI Portal` or `Speed Post`)**. Central `rtionline.gov.in` rejects State/NCT Delhi matters without fee refund.
   - Check Section 24 / Second Schedule exemptions where law enforcement or security agencies are involved: anchor queries tightly to the **allegation of corruption or human rights violation** provisos (noting the 45-day deadline from receipt of request with Information Commission approval for human rights disclosures under Section 24(1)).
3. **Gmail Chronology & Signature Recovery (When Applicable)**:
   - Retrieve relevant Gmail correspondence chronologically (`view=pt` print links formatted as a numbered list outside Markdown tables with sorted Save-to-PDF names).
   - Locate a handwritten signature via user upload or Google Drive search; inspect visually for matching script and pass to `build_rti_pdf.py --signature`.
4. **Voice Matching & Hygiene Check**:
   - Load user Voice Card or writing samples at runtime; draft restrained, court-grade Indian statutory prose free of AI-slop words enforced by `scripts/audit_rti_filing.py`, em dashes (`U+2014`), en dashes (`U+2013`), curly quotes, and internal workflow labels.

### Phase 2: Statutory Verification & Stage Drafting

1. **Stage 1 (`Section 6(1)` Initial RTI & `Section 7(1)` Life and Liberty)**:
   - Frame every query as an existing material record demand under `Section 2(f)` and `Section 2(j)` (certified copies of file notings, inspection logs, Measurement Books, geo-tagged bills, sanction orders, e-Office audit logs, delegation orders, or test reports).
   - Attach an **alternative written non-existence clause** to every query (`"...or confirm non-existence / nil inspection / zero action taken in writing"`).
   - Invoke the **48-Hour Life and Liberty Proviso (`Section 7(1)`)** where factual danger to physical safety, potable water/sanitation/road collapse hazards, urgent detention/medical care, or basic subsistence is present (grounded in uploaded proof or verified public corridor/inspection records); state concrete physical harm plainly so CPIOs cannot downgrade urgency arbitrarily.
   - Keep `rtionline.gov.in` body copy within `2,750` to `2,980` characters using strictly permitted ASCII (`A-Z`, `a-z`, `0-9`, space, newline, `, . - _ ( ) / @ : & \ %`). Avoid `?` cleanly in all RTIs so text satisfies both `um_citizen.pdf` Initial RTI rules and non-interrogative `Section 2(f)` framing.
2. **Stage 2 (`Section 19(1)` First Appeal)**:
   - Inspect the original RTI, CPIO reply, enclosed file notings, 30-day First Appeal limitation u/s `19(1)` (with condonation request if past Day 30), and response timelines (`30 days` ordinary, `35 days` via Central Assistant PIO [CAPIO] u/s `5(2)`, `48 hours` Life and Liberty, `5 days` transfer u/s `6(3)`).
   - Construct the **5-Column Query-vs-Reply Scrutiny Matrix** inside `assets/rti_filing_template.html` by setting `{{S2_COL5_TH}}` to `<th style="width: 20%;">Targeted Relief</th>` (`Point | CPIO Reply | Contradictory Proof | Statutory Breach | Targeted Relief`) exposing mechanical `Section 8(1)(g)/(j)` officer blackouts (*Subhash Chandra Agarwal*), non-speaking denials u/s `7(8)(i)` (*Bhagat Singh*, *B.S. Mathur*, *Kranti Associates*), passive forwarding without application of mind (*J.P. Aggarwal*), false `"query unclear"` dismissals ignoring `Section 5(3)` assistance duties, omitted `Section 6(3)` transfers (*DoPT OM 10/2/2008-IR*), missed `Section 5(4)-(5)` deemed-CPIO accountability, and delayed disclosures waiving fees u/s `7(6)`.
   - Close with explicit prayers for a **speaking order within 30 days (max 45 days u/s 19(6))**, video-conference (VC) / audio personal hearing (*DoPT OM 1/32/2013-IR*, *Maneka Gandhi*), free certified supply u/s `7(6)` or sworn non-existence statement (*Vishwas Bhamburkar*), and notice under `Sections 18`, `19(3)`, `19(8)(b)`, and `20(1)-(2)`.

### Phase 3: 5-Stage Independent Adversarial Audit Cycle

Before emitting any final RTI, First Appeal, or PDF, run this 5-stage audit cycle (spawning isolated reviewer subagents where supported, or executing strict independent review passes in single-context hosts):
1. **Stage 1 - Fact and Statutory Reconciliation**: Reconcile uploaded evidence, live web research, Second Brain non-duplication locks, dates, reference numbers, and statutory citations.
2. **Stage 2 - CPIO Refusal Stress-Check**: Inspect every line for `2(f)` opinion/interrogative wording, `5(3)` ambiguity, `6(3)` misdirection, `7(9)` disproportionate diversion, `8(1)(a)-(j)` exemption hooks, `11` third-party objections, or `24` Schedule II blocks.
3. **Stage 3 - First Appellate Authority Stress-Check**: Test Stage 1 anticipation and Stage 2 appellate grounds against boilerplate affirmances and premature/late limitation defects.
4. **Stage 4 - Commission Maintainability Check**: Confirm every Stage 1/2 record is cleanly numbered, non-duplicative, self-contained, and documented for downstream escalation without embedding Stage 3 appeal templates.
5. **Stage 5 - Portal and PDF Format Verification**: Populate `assets/rti_filing_template.html`, compile the Quicksand-Montserrat PDF via `scripts/build_rti_pdf.py`, compress with bundled `scripts/vector_engine.py`, inspect front-matter PNG previews (`>= 85%` flowing page fill, `>= 25%` final front-matter page fill), and run Python gate checks until exit code `0`:

```bash
# Initial RTI (rtionline.gov.in):
python skills/rti-filer/scripts/build_rti_pdf.py --html draft.html --signature sig.png --exhibits ex1.pdf ex2.pdf --out RTIFILING01.pdf --preview-dir previews --json
python skills/rti-filer/scripts/audit_rti_filing.py --portal-text portal.txt --draft-text draft.html --pdf RTIFILING01.pdf --mode rtionline --stage initial --strict --json

# First Appeal (rtionline.gov.in):
python skills/rti-filer/scripts/audit_rti_filing.py --portal-text fa_portal.txt --draft-text fa_draft.html --pdf FIRSTAP01.pdf --mode rtionline --stage first-appeal --strict --json

# State Portal or Offline Speed Post:
python skills/rti-filer/scripts/audit_rti_filing.py --portal-text postal_rti.txt --draft-text postal_draft.html --pdf State_RTI_Draft.pdf --mode postal --allow-custom-filename --json
```
