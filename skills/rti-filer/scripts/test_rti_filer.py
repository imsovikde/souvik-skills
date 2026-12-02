#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline local test suite; zero network calls.
"""Comprehensive offline test suite for the universal rti-filer skill."""

import base64
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

import audit_rti_filing  # noqa: E402
import build_rti_pdf  # noqa: E402
import vector_engine  # noqa: E402

try:
    from PIL import Image
except ImportError:
    Image = None

try:
    import pypdf
except ImportError:
    pypdf = None


def make_synthetic_signature(dest: Path) -> Path:
    if Image is None:
        tiny_png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAIAAAACUFjqAAAADklEQVR4nGP8z4APMOGVAAAh"
            "aQF/6i3mAAAAAElFTkSuQmCC"
        )
        dest.write_bytes(tiny_png)
        return dest
    img = Image.new("RGB", (260, 80), (242, 240, 236))
    px = img.load()
    for x in range(25, 230):
        y = int(40 + 12 * ((x % 29) / 29.0 - 0.5))
        for dy in (-1, 0, 1):
            px[x, y + dy] = (18, 42, 130)
    img.save(dest, format="JPEG", quality=90)
    return dest


def fit_to_char_window(text: str, target_min: int = 2780, target_max: int = 2940) -> str:
    pad_sentence = " Kindly ensure certified point-wise indexing with CPIO name, designation, and dispatch log per DoPT OM 10/1/2013-IR."
    while len(text) < target_min:
        text += pad_sentence
    if len(text) > target_max:
        text = text[:target_max].rstrip()
    return text


def build_sample_html(
    template_path: Path,
    portal_text: str,
    header_title: str,
    public_authority: str,
    channel: str,
    is_first_appeal: bool = False,
) -> str:
    html = template_path.read_text(encoding="utf-8")
    if is_first_appeal:
        s2_cols = {
            "{{S2_COL1}}": "Point",
            "{{S2_COL2}}": "CPIO Reply Claim",
            "{{S2_COL3}}": "Primary Proof",
            "{{S2_COL4}}": "Statutory Breach",
            "{{S2_COL5_TH}}": '<th style="width: 20%;">Targeted Relief</th>',
            "{{SECTION_2_ROWS}}": (
                "<tr><td>Point 1</td><td>Claimed administrative privilege</td><td>Measurement Book index shows public record</td>"
                "<td>Sec 7(8)(i), Kranti Associates (2010) 9 SCC 496</td><td>Free point-wise disclosure u/s 7(6)</td></tr>"
                "<tr><td>Point 2</td><td>Redacted official name u/s 8(1)(j)</td><td>Sec 4(1)(b)(ix) public engineering directory</td>"
                "<td>Subhash Chandra Agarwal (2020) 5 SCC 481</td><td>Full official identity &amp; delegation order</td></tr>"
            ),
        }
    else:
        s2_cols = {
            "{{S2_COL1}}": "Point",
            "{{S2_COL2}}": "Record Sought",
            "{{S2_COL3}}": "Custodian",
            "{{S2_COL4}}": "Controlling Rule &amp; Alternative Clause",
            "{{S2_COL5_TH}}": "",
            "{{SECTION_2_ROWS}}": (
                "<tr><td>Point 1</td><td>Measurement Book &amp; Inspection Log</td><td>PIU / Div Engineer</td>"
                "<td>Sec 2(f), Sec 2(j)(i), Sec 7(1) Proviso, or written confirmation of nil inspection.</td></tr>"
                "<tr><td>Point 2</td><td>Officer Directory &amp; File Noting</td><td>Nodal CPIO</td>"
                "<td>Sec 4(1)(b)(ix)-(x), DoPT OM 1/20/2009-IR, CPIO SC v Subhash Chandra Agarwal.</td></tr>"
            ),
        }

    replacements = {
        "{{DOC_TITLE}}": header_title,
        "{{FOOTER_LEFT}}": "Generic Sample Applicant | Universal RTI Dossier",
        "{{HEADER_TITLE}}": header_title,
        "{{PUBLIC_AUTHORITY}}": public_authority,
        "{{FILING_CHANNEL}}": channel,
        "{{CASE_REF}}": "REF/SAMPLE/2026/001",
        "{{FILING_DATE}}": "02/12/2026",
        "{{FILING_SCOPE}}": "Section 6(1) / Section 7(1) Public Record Request",
        "{{RECORD_SUMMARY}}": "Sample synthetic public-record request covering road safety inspection, quality logs, and recorded reasons.",
        "{{POSTAL_HEADER_BLOCK}}": "",
        "{{SECTION_1_TITLE}}": "Verbatim Portal Submission Text",
        "{{SECTION_1_INTRO}}": "Verbatim text submitted inside the portal application box:",
        "{{VERBATIM_PORTAL_TEXT}}": portal_text,
        "{{SECTION_2_TITLE}}": "Point-Wise Statutory Scrutiny Matrix" if is_first_appeal else "Point-Wise Statutory Record Matrix",
        "{{SECTION_2_INTRO}}": "Summary mapping requested records and statutory authorities:",
        **s2_cols,
        "{{SECTION_3_TITLE}}": "Legal Basis & Pre-Emptive Exemption Safeguards",
        "{{SECTION_3_INTRO}}": "Statutory mandates governing custody, redaction, and transfer:",
        "{{SECTION_3_ROWS}}": (
            "<tr><td>48-Hour Urgency</td><td>Proviso to Sec 7(1), Art. 21</td>"
            "<td>Applies to documented carriageway structural and lighting life hazards.</td></tr>"
            "<tr><td>Officer Accountability</td><td>Sec 4(1)(b), Sec 8(2), Subhash Chandra Agarwal</td>"
            "<td>Official duties and public engineering delegations are outside personal privacy.</td></tr>"
        ),
        "{{APPLICANT_NAME}}": "Aarav Sharma",
        "{{APPLICANT_PARENT_CLAUSE}}": ", Citizen of India",
        "{{APPLICANT_ADDRESS_PUBLIC}}": "Sample Town, Sample District, State - 110001",
        "{{BSA_DEVICE_INFO}}": "Synthetic Workstation | SHA-256 verification active",
        "{{FILING_PLACE}}": "Sample District",
        "{{MASKED_CONTACT_BLOCK}}": "Mobile: +91 XXXXXX9001 | Email: applicant@example.com | Mode: Online Rs. 10",
        "{{SECTION_5_INTRO}}": "Chronological schedule of attached primary exhibits:",
        "{{SECTION_5_ROWS}}": "<tr><td>Ex-1</td><td>Primary Record Schedule (Synthetic)</td><td>1</td><td>abc123456789</td></tr>",
    }
    for k, v in replacements.items():
        html = html.replace(k, v)
    return html


class TestRtiFiler(unittest.TestCase):
    def test_01_central_infra_nhai_zero_doc_initial_rti_and_pdf(self) -> None:
        base_portal = (
            "Sub: Application u/s 6(1) read with 48-Hr Life and Liberty Proviso u/s 7(1) RTI Act 2005 - NHAI Sample Highway Safety & Culvert Maintenance\n\n"
            "Applicant: Aarav Sharma, Citizen of India. Matter concerns unlit broken carriageway, eroded shoulder, and cracked box culvert along National Highway sample corridor Km 40 to Km 65 under NHAI RO/PIU supervision, creating immediate accident hazards to commuters.\n\n"
            "Supply certified copies of the following existing public records u/s 2(f) and 2(j) within 48 hours u/s 7(1) proviso (or confirm non-existence in writing):\n\n"
            "1. Maintenance Contract & Inspection Register: Certified copy of Concession/O&M Work Order, Highway Patrol logbooks, and Independent Engineer joint inspection reports for Km 40 to Km 65 from 01/01/2026 to 02/12/2026, or written confirmation that nil physical inspections occurred.\n\n"
            "2. Safety Audit & Quality Testing: Certified copy of IRC:SP:88 road safety audit compliance notes, culvert structural stability report, lighting restoration work memos, and Defect Liability cure notices issued to contractor, or confirm zero safety notices exist on file.\n\n"
            "3. Accountable Officials & Delegation: Official name, designation, and official email of Inspecting Engineer, Project Director, and Supervising Officer per Sec 4(1)(b)(ix)-(x) and Supreme Court CPIO v Subhash Chandra Agarwal (2019), with Sec 10(2) severability and DoPT OM 1/20/2009-IR file notings.\n\n"
            "4. Custodian Transfer & Deemed CPIO Tracking: Where field PIU holds records, transfer within 5 days u/s 6(3) and DoPT OM 10/2/2008-IR with tracking intimation, logging Sec 5(4)-(5) internal custodians and preserving Sec 7(6) free supply."
        )
        portal_text = fit_to_char_window(base_portal)
        self.assertGreaterEqual(len(portal_text), 2750)
        self.assertLessEqual(len(portal_text), 2980)

        verdict, defects, stats = audit_rti_filing.audit_portal_text(
            portal_text, mode="rtionline", stage="initial"
        )
        self.assertEqual(verdict, "PASS", f"Unexpected NHAI Zero-Doc defects: {defects}")
        self.assertEqual(stats["disallowed_count"], 0)

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            sig = make_synthetic_signature(tdir / "sig.jpg")
            html_file = tdir / "draft.html"
            pdf_out = tdir / "NHAIRTI01.pdf"
            html_content = build_sample_html(
                ROOT_DIR / "assets" / "rti_filing_template.html",
                portal_text,
                "Initial RTI Application u/s 6(1) & 7(1) Proviso (Zero-Doc Highway Safety)",
                "National Highways Authority of India (NHAI)",
                "rtionline.gov.in (Central)",
                is_first_appeal=False,
            )
            html_file.write_text(html_content, encoding="utf-8")

            sig_uri = build_rti_pdf.flatten_signature_to_data_uri(sig)
            staged = build_rti_pdf.inject_signature_html(html_content, sig_uri)
            staged_html = tdir / "staged.html"
            staged_html.write_text(staged, encoding="utf-8")

            front_pdf = tdir / "front.pdf"
            build_rti_pdf.compile_html_to_pdf(staged_html, front_pdf)
            exhibit_pdf = tdir / "exhibit.pdf"
            build_rti_pdf.compile_html_to_pdf(staged_html, exhibit_pdf)
            included, _ = build_rti_pdf.deduplicate_exhibits([exhibit_pdf], tdir)
            info = build_rti_pdf.merge_and_fit_budget(front_pdf, included, pdf_out, max_bytes=950000)
            self.assertTrue(info["within_budget"], f"PDF over budget: {info['bytes']}")

            previews = build_rti_pdf.render_previews(pdf_out, tdir / "previews", max_pages=info["front_pages"])
            if previews and "threshold_pct" in previews[-1]:
                self.assertEqual(previews[-1]["threshold_pct"], 25)

            pdf_v, pdf_d, pdf_m = audit_rti_filing.audit_pdf_file(pdf_out, portal_text=portal_text)
            self.assertEqual(pdf_v, "PASS", f"PDF audit failed: {pdf_d}")
            self.assertGreaterEqual(pdf_m["selectable_chars"], 1000)

    def test_02_central_first_appeal_cpio_evasion_refutation(self) -> None:
        base_appeal = (
            "Sub: First Appeal u/s 19(1) RTI Act 2005 against Impugned CPIO Order in RTI Reg. No. SAMP/R/E/26/00102 dated 01/11/2026 (Ministry of Consumer Affairs)\n\n"
            "Appellant: Aarav Sharma, Citizen of India. Impugned Order No. SAMPLE/RTI/2026/44 dated 25/11/2026. Ground: Incomplete, misleading, and unreasoned denial within 30 days.\n\n"
            "1. Non-Speaking Order (Sec 7(8)(i) & Kranti Associates): CPIO recorded no reasons why public inspection records were withheld and omitted file notings required under DoPT OM 1/20/2009-IR and DoPT OM 1/32/2013-IR.\n\n"
            "2. Invalid Sec 8(1)(g)/(j) Redaction: CPIO redacted officer names and inspection team designations contrary to Sec 4(1)(b)(ix)-(x), Sec 8(2) larger public interest, Bhagat Singh v CIC (Del HC 2007), B.S. Mathur v PIO (Del HC 2011), and CPIO SC v Subhash Chandra Agarwal (2019).\n\n"
            "3. Breach of Sec 5(3), 5(4)-(5) & Sec 6(3): Instead of verifying whether Regional Lab held records u/s 5(4)-(5) or transferring within 5 days u/s 6(3) and DoPT OM 10/2/2008-IR, CPIO acted as a passive forwarder violating J.P. Aggarwal v UOI (Del HC 2011) and UOI v Vishwas Bhamburkar (Del HC 2013).\n\n"
            "4. Sec 22 Override & Delay Fee Forfeiture: Internal confidentiality SOPs yield to Sec 22 (RBI v Jayantilal N Mistry (2016) 3 SCC 525). Late partial supply mandates free disclosure u/s 7(6).\n\n"
            "Prayers u/s 19(1) & 19(6): Grant VC hearing, pass speaking order within 30 days, order free certified supply u/s 7(6), and record default notice preserving Sec 18, 19(3), 19(8)(b), and 20(1)-(2) remedies."
        )
        appeal_text = fit_to_char_window(base_appeal)
        v, d, _ = audit_rti_filing.audit_portal_text(appeal_text, mode="rtionline", stage="first-appeal")
        self.assertEqual(v, "PASS", f"First Appeal audit failed on 'why'/'whether' critique: {d}")

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            html_content = build_sample_html(
                ROOT_DIR / "assets" / "rti_filing_template.html",
                appeal_text,
                "First Appeal u/s 19(1) RTI Act 2005 (CPIO Evasion Refutation)",
                "Department of Consumer Affairs (Central)",
                "rtionline.gov.in (First Appeal)",
                is_first_appeal=True,
            )
            staged_html = tdir / "fa.html"
            staged_html.write_text(build_rti_pdf.inject_signature_html(html_content, None), encoding="utf-8")
            pdf_out = tdir / "FIRSTAP01.pdf"
            front_pdf = tdir / "front.pdf"
            build_rti_pdf.compile_html_to_pdf(staged_html, front_pdf)
            info = build_rti_pdf.merge_and_fit_budget(front_pdf, [], pdf_out, max_bytes=950000)
            self.assertTrue(info["within_budget"])
            pv, pd, _ = audit_rti_filing.audit_pdf_file(pdf_out, portal_text=appeal_text)
            self.assertEqual(pv, "PASS", f"First Appeal PDF audit failed: {pd}")

    def test_03_state_municipal_offline_postal_rti_handling(self) -> None:
        postal_text = (
            "From: Aarav Sharma, Citizen of India, Sample Town, PIN 400001 | Dispatch Mode: India Post Speed Post.\n"
            "To: State Public Information Officer (SPIO), Sample Municipal Corporation, Engineering & Drainage Wing, State - 400001.\n"
            "Sub: Offline Application u/s 6(1) RTI Act 2005 (Fee: Indian Postal Order Rs. 10 / Court-Fee Stamp Enclosed u/s 6 & State RTI Rules).\n\n"
            "1. Certified copies of Ward 14 storm-water drain desilting Work Order, Measurement Book pages, Contractor GPS tipper logbooks, and Junior Engineer site inspection sheets from 01/05/2026 to 30/11/2026, or written confirmation of nil record.\n"
            "2. Name, designation, and official contact of SPIO, Supervising Executive Engineer, and First Appellate Authority under Sec 4(1)(b)(ix)-(x) and DoPT/State proactive disclosure circulars.\n"
            + ("Certified ward register entries, measurement book vouchers, and muster roll disclosures u/s 2(f). " * 32)
        )
        self.assertGreater(len(postal_text), 3000)
        v, d, stats = audit_rti_filing.audit_portal_text(postal_text, mode="postal")
        self.assertEqual(v, "PASS", f"Postal State RTI >3000 chars failed under default mode=postal window: {d}")
        self.assertEqual(stats["mode"], "postal")

    def test_04_portal_whitelist_traps_slop_and_non_duplication_blocks(self) -> None:
        for bad_char in ['"', ";", "!", "[", "?", "\u2014", "\u20b9"]:
            sample = fit_to_char_window(
                "1. Supply certified copy of file noting dated 01/11/2026 " + bad_char + " per Sec 2(f). " + ("x " * 1500)
            )
            v, _, _ = audit_rti_filing.audit_portal_text(sample, mode="rtionline", stage="initial")
            self.assertEqual(v, "BLOCK", f"Did not block disallowed char {bad_char!r}")

        why_sample = fit_to_char_window(
            "1. Why did the officer delay the file noting for 20 days. " + ("Record copy demand per Sec 2(f). " * 90)
        )
        v_why, d_why, _ = audit_rti_filing.audit_portal_text(why_sample, mode="rtionline", stage="initial")
        self.assertEqual(v_why, "BLOCK")
        self.assertTrue(any(x["code"] == "OPINION_WHY_TRAP" for x in d_why))

        slop_sample = fit_to_char_window(
            "1. Supply certified copy of silver bullet and pivotal record per Sec 2(f). " + ("Record copy demand. " * 140)
        )
        v_slop, d_slop, _ = audit_rti_filing.audit_portal_text(slop_sample, mode="rtionline", stage="initial")
        self.assertEqual(v_slop, "BLOCK")
        self.assertTrue(any(x["code"] == "AI_SLOP" for x in d_slop))

        redress_sample = fit_to_char_window(
            "Please reopen my complaint and refund my money immediately. " + ("Supply file noting u/s 2(f). " * 110)
        )
        v_red, d_red, _ = audit_rti_filing.audit_portal_text(redress_sample, mode="rtionline", stage="initial")
        self.assertEqual(v_red, "BLOCK")
        self.assertTrue(any(x["code"] == "REDRESSAL_TRAP" for x in d_red))

        v_draft_65b, d_draft_65b = audit_rti_filing.audit_draft_text("Enclosed certificate under Section 65B Evidence Act.")
        self.assertEqual(v_draft_65b, "BLOCK")
        self.assertTrue(any(x["code"] == "SUPERSEDED_STATUTE" for x in d_draft_65b))

        v_draft_ipc, d_draft_ipc = audit_rti_filing.audit_draft_text("Complaint u/s 420 IPC and Cr.P.C. record.")
        self.assertEqual(v_draft_ipc, "BLOCK")
        self.assertTrue(any(x["code"] == "SUPERSEDED_STATUTE" for x in d_draft_ipc))

        # Pre-build HTML containing builder placeholders should pass audit_draft_text, while PAN+XXXX on same line must BLOCK
        v_sig_ok, d_sig_ok = audit_rti_filing.audit_draft_text("<html><body>{{SIGNATURE_IMG_TAG}}<p>Valid RTI draft.</p></body></html>")
        self.assertEqual(v_sig_ok, "PASS", f"Builder placeholder blocked in pre-build HTML audit: {d_sig_ok}")

        v_pan, d_pan = audit_rti_filing.audit_draft_text("Mobile: +91 XXXXXX9001 | PAN: ABCDE1234F")
        self.assertEqual(v_pan, "BLOCK")
        self.assertTrue(any(x["code"] == "RAW_PAN" for x in d_pan))

        with tempfile.TemporaryDirectory() as tmp:
            lock_p = Path(tmp) / "lock.json"
            lock_p.write_text(
                json.dumps({"locked_queries": ["Certified Measurement Book NHAI highway culvert inspection Km 40 Km 65"]}),
                encoding="utf-8",
            )
            dup_sample = fit_to_char_window(
                "1. Supply certified Measurement Book for NHAI highway culvert inspection Km 40 to Km 65. " + ("Record log demand u/s 2(f). " * 100)
            )
            v_dup, d_dup, _ = audit_rti_filing.audit_portal_text(
                dup_sample, mode="rtionline", stage="initial", lock_file=lock_p
            )
            self.assertEqual(v_dup, "BLOCK")
            self.assertTrue(any(x["code"] == "DUPLICATE_QUERY_RISK" for x in d_dup))

    def test_05_vector_quantization_safety_and_no_pii_or_slop_in_skill(self) -> None:
        raw = b"(Width 1.23456 m) Tj 100.123456 200.987654 m 150.333333 250.666666 l"
        q = vector_engine.quantize_content_stream(raw, "r025")
        self.assertIn(b"(Width 1.23456 m)", q, "Literal PDF text string must never be quantized")
        self.assertIn(b"150.25", q)

        banned_pii = [
            re.compile("Sou" + "vik\\s+" + "Dey", re.I),
            re.compile("imso" + "vik", re.I),
            re.compile("\\bro" + "hit\\b", re.I),
            re.compile("Bali" + "sai|Pancha\\s*Daria|Shank" + "arpur|Purba\\s*Medinipur|7214" + "23|790818" + "2250", re.I),
            re.compile("1Xfoz" + "Rt4|1qxWF" + "Hav|1eKqp" + "Lbw|1T05M" + "qF2", re.I),
        ]
        slop_re = re.compile("\\b(?:foren" + "sic|gold" + "fish|loop" + "hole)\\b", re.I)

        for path in ROOT_DIR.rglob("*"):
            if not path.is_file() or "__pycache__" in str(path) or path.suffix in {".pyc"}:
                continue
            txt = path.read_text(encoding="utf-8", errors="ignore")
            for pat in banned_pii:
                self.assertIsNone(pat.search(txt), f"Personal identifier leaked in {path}: {pat.pattern}")
            if path.suffix in {".md", ".html"}:
                self.assertNotIn("\u2014", txt, f"Em dash found in {path}")
                self.assertNotIn("\u2013", txt, f"En dash found in {path}")
                self.assertIsNone(slop_re.search(txt), f"Banned jargon/slop found in {path}: {slop_re.search(txt)}")

        corpus = (ROOT_DIR / "references" / "01-rti-act-dopt-and-state-corpus.md").read_text(encoding="utf-8")
        directory = (ROOT_DIR / "references" / "02-government-offices-and-evasion-matrix.md").read_text(encoding="utf-8")
        self.assertIn("Sec 24", corpus)
        self.assertIn("Right to Information Rules, 2012", corpus)
        self.assertIn("Rs. 100", corpus)
        self.assertIn("Rs. 5/page", corpus)
        self.assertIn("Gujarat", corpus)
        self.assertIn("West Bengal", corpus)
        self.assertIn("Ladakh", corpus)
        self.assertIn("Measurement Books (M-Books)", directory)
        self.assertIn("Nemo Judex in Causa Sua", directory)


if __name__ == "__main__":
    unittest.main(verbosity=2)
