#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline local test suite; zero network calls.
"""Comprehensive offline test suite for the universal rti-second-appeal skill."""

import base64
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

import audit_second_appeal  # noqa: E402
import build_second_appeal_pdf  # noqa: E402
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


def fit_to_word_window(text: str, target_min: int = 466, target_max: int = 486) -> str:
    pad = (
        " The Appellant restricts this prayer strictly to existing certified public records "
        "under Section 2(f) and Section 19(3) of the RTI Act, 2005, read with Rule 8 of the "
        "RTI Rules, 2012, without seeking any fresh Section 6(1) point."
    )
    while len(text.split()) < target_min:
        text += pad
    words = text.split()
    if len(words) > target_max:
        text = " ".join(words[:target_max])
    return text


def populate_cic_html(template_path: Path, portal_summary: str) -> str:
    html = template_path.read_text(encoding="utf-8")
    replacements = {
        "{{DOC_TITLE}}": "Second Appeal Petition | Sample Ministry",
        "{{FOOTER_LEFT}}": "Aarav Sharma | Second Appeal u/s 19(3)",
        "{{APPEAL_TYPE_CAPTION}}": "Second Appeal Under Section 19(3) Of The RTI Act, 2005 (With Prayers Under Sections 7(6), 19(8)(b) &amp; 20)",
        "{{PUBLIC_AUTHORITY_NAME}}": "Central Public Works Department, Ministry of Housing and Urban Affairs",
        "{{INITIAL_RTI_REG_NO}}": "CPWDE/R/E/26/00112",
        "{{INITIAL_RTI_DATE}}": "14/09/2026",
        "{{FILING_DATE}}": "02/12/2026",
        "{{ADVANCE_SERVICE_DATE}}": "02/12/2026",
        "{{ADVANCE_SERVICE_RECIPIENTS}}": "cpio-cpwd-hq@nic.in, faa-cpwd-hq@nic.in",
        "{{APPELLANT_PARENT_CLAUSE}}": ", Citizen of India",
        "{{BSA_TIMESTAMP_IST}}": "10:15 IST",
        "{{BSA_DEVICE_INFO}}": "Desktop | Synthetic Workstation | Serial: SYN-01 | Owned & Controlled | Hash: SHA-256",
        "{{STATUTORY_PARTICULARS_ROWS}}": (
            "<tr><td>Disposed First Appeal Reg. No.</td><td>CPWDE/A/E/26/00041 (Disposed on 18/11/2026)</td></tr>"
            "<tr><td>Auto-Fetch Documents on dss.cic.gov.in</td><td>Yes - RTI Copy, CPIO Reply, First Appeal, and FAA Order auto-fetched from RTI Online</td></tr>"
            "<tr><td>Public Authority</td><td>Central Public Works Department (CPWD), Nirman Bhawan, New Delhi</td></tr>"
            "<tr><td>Prayer or Relief Enum</td><td>Information, Action</td></tr>"
        ),
        "{{CHRONOLOGY_ROWS}}": (
            "<tr><td>14/09/2026</td><td>Initial RTI Application CPWDE/R/E/26/00112 filed online seeking certified structural safety inspection logs.</td><td>Sec 6(1)</td></tr>"
            "<tr><td>14/10/2026</td><td>30-day statutory deadline expired without transfer or reasoned order; deemed refusal occurred.</td><td>Sec 7(1), Sec 7(2)</td></tr>"
            "<tr><td>16/10/2026</td><td>First Appeal CPWDE/A/E/26/00041 filed before First Appellate Authority.</td><td>Sec 19(1)</td></tr>"
            "<tr><td>18/11/2026</td><td>FAA dismissed appeal in two lines citing Section 8(1)(j) without recording reasons or severability.</td><td>Sec 19(6), Sec 10(1)</td></tr>"
        ),
        "{{BREACH_MATRIX_ROWS}}": (
            "<tr><td>1</td><td>Structural Safety &amp; Inspection Log</td><td>Blanket Sec 8(1)(j) denial</td><td>Sought Sec 8(2) override</td><td>Summary affirmance</td><td>Disclosure u/s 19(3), 7(6) &amp; 20(1)</td></tr>"
            "<tr><td>2</td><td>Officer Directory &amp; File Noting</td><td>No speaking order</td><td>Cited Sec 4(1)(b)(ix) &amp; OM 1/20/2009-IR</td><td>Ignored all citations</td><td>Free supply + Sec 19(8)(b) &amp; 20(2)</td></tr>"
        ),
        "{{GROUNDS_HTML}}": (
            "<p><strong>Ground 1 (Onus Under Section 19(5)):</strong> The CPIO failed to furnish any point-wise speaking "
            "order within 30 days under Section 7(1) and failed to discharge the statutory burden under Section 19(5). "
            "In <em>Bhagat Singh v. CIC</em> (Delhi HC, 2007), mere invocation of an exemption clause without cogent "
            "reasons violates the scheme of the RTI Act.</p>"
            "<p><strong>Ground 2 (Official Duties Outside Section 8(1)(j)):</strong> Structural stability certificates, "
            "measurement books, and official designations of supervising public engineers are public acts outside personal "
            "privacy under <em>CPIO, Supreme Court of India v. Subhash Chandra Agarwal</em> (2020) 5 SCC 481 / 2019 (16) SCALE 40.</p>"
        ),
        "{{PORTAL_SUMMARY_TEXT}}": portal_summary,
        "{{PRAYER_ITEMS}}": (
            "<li>Direct the CPIO under Section 19(3) to furnish certified copies of Points 1 to 2 free of cost under Section 7(6).</li>"
            "<li>Initiate penalty proceedings under Section 20(1) and disciplinary action under Section 20(2) for deemed refusal.</li>"
            "<li>Award token compensation under Section 19(8)(b) for statutory detriment caused by wrongful denial.</li>"
        ),
        "{{SCHEDULE_ROWS}}": (
            "<tr><td>P-01</td><td>Proof: Rule 8 External Inspection Chronology</td><td>Point 1 &amp; 2</td><td>p. 3-4 | sha256:sample</td></tr>"
        ),
        "{{INDEX_ROWS}}": (
            "<tr><td>1</td><td>Signed Second Appeal Petition &amp; Verification (Plain handwritten signature)</td><td>Part 1 Original</td><td>pp. 1-2</td></tr>"
            "<tr><td>2</td><td>External Proof: Site Inspection Chronology &amp; Advance Service Print</td><td>Part 2 Annexure</td><td>pp. 3-4</td></tr>"
        ),
        "{{APPELLANT_NAME}}": "Aarav Sharma",
        "{{APPELLANT_CITY}}": "New Delhi",
        "{{APPELLANT_ADDRESS_AND_CONTACT}}": "Sector 14, Dwarka, New Delhi 110075 | sample.citizen@example.com",
    }
    for key, val in replacements.items():
        html = html.replace(key, val)
    return html


def populate_sic_html(template_path: Path, portal_summary: str) -> str:
    html = template_path.read_text(encoding="utf-8")
    replacements = {
        "{{DOC_TITLE}}": "State Second Appeal | Karnataka Information Commission",
        "{{FOOTER_LEFT}}": "Aarav Sharma | State Second Appeal u/s 19(3)",
        "{{STATE_INFORMATION_COMMISSION_NAME}}": "Karnataka Information Commission (KIC), Bengaluru",
        "{{SIC_BENCH_ADDRESS}}": "Room 302, M.S. Building, Dr. Ambedkar Veedhi, Bengaluru 560001",
        "{{APPEAL_TYPE_CAPTION}}": "Second Appeal Under Section 19(3) Of The RTI Act, 2005 Before The State Information Commission",
        "{{PUBLIC_AUTHORITY_NAME}}": "Bruhat Bengaluru Mahanagara Palike (BBMP), Road Infrastructure Division",
        "{{INITIAL_RTI_REG_NO}}": "BBMP/RTI/2026/0089",
        "{{INITIAL_RTI_DATE}}": "05/09/2026",
        "{{FILING_DATE}}": "02/12/2026",
        "{{ADVANCE_SERVICE_DATE}}": "02/12/2026",
        "{{ADVANCE_SERVICE_RECIPIENTS}}": "spio-roads@bbmp-example.gov.in (and India Post Speed Post)",
        "{{APPELLANT_CITY}}": "Bengaluru",
        "{{APPELLANT_PARENT_CLAUSE}}": ", Citizen of India",
        "{{BSA_TIMESTAMP_IST}}": "10:15 IST",
        "{{BSA_DEVICE_INFO}}": "Desktop | Synthetic Workstation | Serial: SYN-01 | Owned & Controlled | Hash: SHA-256",
        "{{STATUTORY_PARTICULARS_ROWS}}": (
            "<tr><td>State Commission Jurisdiction</td><td>Karnataka Information Commission (Karnataka RTI Rules)</td></tr>"
            "<tr><td>State SPIO / FAA Details</td><td>Executive Engineer (SPIO) / Chief Engineer (FAA), BBMP</td></tr>"
        ),
        "{{CHRONOLOGY_ROWS}}": (
            "<tr><td>05/09/2026</td><td>Physical RTI filed via Speed Post with Rs. 10 IPO seeking municipal drain desilting logs.</td><td>Sec 6(1)</td></tr>"
            "<tr><td>06/10/2026</td><td>No SPIO reply issued within 30 days.</td><td>Sec 7(1), Sec 7(2)</td></tr>"
            "<tr><td>12/10/2026</td><td>First Appeal dispatched via Registered Post before Chief Engineer (FAA).</td><td>Sec 19(1)</td></tr>"
        ),
        "{{BREACH_MATRIX_ROWS}}": (
            "<tr><td>1</td><td>Drain Desilting Measurement Log</td><td>No SPIO reply past 30 days</td><td>Filed First Appeal u/s 19(1)</td><td>No FAA order past 45 days</td><td>Free disclosure u/s 7(6) &amp; 20(1) penalty</td></tr>"
        ),
        "{{GROUNDS_HTML}}": (
            "<p><strong>Ground 1 (Complete Statutory Silence):</strong> Neither the SPIO nor the State First Appellate "
            "Authority issued a speaking order within mandatory timelines under Section 7(1) and Section 19(6).</p>"
        ),
        "{{PORTAL_SUMMARY_TEXT}}": portal_summary,
        "{{PRAYER_ITEMS}}": (
            "<li>Direct the SPIO under Section 19(3) to disclose certified drain desilting measurement records free of cost under Section 7(6).</li>"
            "<li>Impose statutory penalty on the erring SPIO under Section 20(1).</li>"
        ),
        "{{SCHEDULE_ROWS}}": (
            "<tr><td>P-01</td><td>Stage 1/2 State Proof Exhibit PDF</td><td>Point 1</td><td>Appended Portrait A4</td></tr>"
        ),
        "{{INDEX_ROWS}}": (
            "<tr><td>1</td><td>Signed State Second Appeal Petition (Plain handwritten signature)</td><td>Part 1 Original</td><td>pp. 1-2</td></tr>"
            "<tr><td>2</td><td>Signed State Proof Exhibit PDF</td><td>Part 2 Annexure</td><td>pp. 3-4</td></tr>"
        ),
        "{{APPELLANT_NAME}}": "Aarav Sharma",
        "{{APPELLANT_ADDRESS_AND_CONTACT}}": "Indiranagar, Bengaluru 560038 | sample.citizen@example.com",
    }
    for key, val in replacements.items():
        html = html.replace(key, val)
    return html


def build_landscape_and_portrait_proof(work_dir: Path, name: str = "raw_proof.pdf") -> Path:
    html_p = work_dir / "src_proof.html"
    html_p.write_text(
        """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
@page { size: A4 landscape; margin: 15mm; }
body { font-family: Arial, sans-serif; color: #111; }
</style></head>
<body>
<h2>Municipal Inspection Register Excerpt (Wide Table Input)</h2>
<p>Public engineer measurement sheet verification entry logged on 14/09/2026 for Culvert KM 42.</p>
<table border="1" cellspacing="0" cellpadding="6" width="100%">
<tr><th>Work ID</th><th>Division</th><th>Inspection Date</th><th>Status</th></tr>
<tr><td>PWD-2026-42</td><td>Central Works Division</td><td>14/09/2026</td><td>Pending Disclosure u/s 7(6)</td></tr>
</table>
</body></html>""",
        encoding="utf-8",
    )
    raw_pdf = work_dir / name
    build_second_appeal_pdf.compile_html_to_pdf(html_p, raw_pdf)
    if pypdf is not None:
        r = pypdf.PdfReader(str(raw_pdf))
        w = pypdf.PdfWriter()
        pg0 = r.pages[0]
        w.add_page(pg0)
        pg1 = pypdf.PageObject.create_blank_page(width=595.28, height=841.89)
        pg1.merge_page(pg0)
        pg1.rotate(90)
        w.add_page(pg1)
        with open(raw_pdf, "wb") as fp:
            w.write(fp)
    return raw_pdf


class UniversalRtiSecondAppealTests(unittest.TestCase):
    def test_01_central_cic_autofetch_onefile_pdf14_and_attestation_split(self) -> None:
        summary = fit_to_word_window(
            "Second Appeal under Section 19(3) of the RTI Act, 2005, read with Rule 8 of the RTI Rules, 2012, "
            "challenging deemed refusal by CPIO CPWD and non-speaking summary rejection by First Appellate Authority "
            "under Section 8(1)(j) in disposed First Appeal CPWDE/A/E/26/00041 arising from Initial RTI "
            "CPWDE/R/E/26/00112 dated 14/09/2026. The Appellant seeks certified structural safety logs, "
            "measurement books, and designated engineer directories, which record public statutory functions and "
            "fall outside personal privacy under CPIO Supreme Court of India v Subhash Chandra Agarwal (2020) 5 SCC 481. "
            "The FAA failed to record cogent reasons under Section 19(6) and disregarded Section 19(5) onus. "
            "Advance copy served on CPIO and FAA under Regulation 10 CIC Management Regulations 2007 via email on 02/12/2026."
        )
        verdict, defects, metrics = audit_second_appeal.audit_portal_summary(summary, mode="cic")
        self.assertEqual(verdict, "PASS", f"CIC portal summary failed: {defects}")
        self.assertGreaterEqual(metrics["word_count"], 460)
        self.assertLessEqual(metrics["word_count"], 490)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            sig = make_synthetic_signature(tmp_dir / "sig.jpg")
            part1_html = tmp_dir / "part1_cic.html"
            part1_html.write_text(
                populate_cic_html(ROOT_DIR / "assets" / "cic_petition_template.html", summary),
                encoding="utf-8",
            )
            proof_a = build_landscape_and_portrait_proof(tmp_dir, "proof_wide.pdf")
            proof_dup = tmp_dir / "proof_duplicate.pdf"
            proof_dup.write_bytes(proof_a.read_bytes())

            sec_appl = tmp_dir / "Sec_Appl.pdf"
            proc = subprocess.run(
                [
                    sys.executable, "-B",
                    str(ROOT_DIR / "scripts" / "build_second_appeal_pdf.py"),
                    "--mode", "assemble",
                    "--part1-html", str(part1_html),
                    "--signature", str(sig),
                    "--signer-name", "Aarav Sharma",
                    "--filing-date", "02/12/2026",
                    "--external-proofs", str(proof_a), str(proof_dup),
                    "--out", str(sec_appl),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"CLI build failed: {proc.stderr}\n{proc.stdout}")
            data = json.loads(proc.stdout)
            self.assertTrue(data["within_size_limit"])
            self.assertEqual(len(data["included_proofs"]), 1, "Duplicate proof should be deduplicated by SHA-256")
            self.assertEqual(len(data["skipped_proofs"]), 1)

            raw = sec_appl.read_bytes()
            self.assertTrue(raw.startswith(b"%PDF-1.4"), "Output must start with strict %PDF-1.4 header")
            self.assertNotIn(b"/ObjStm", raw)
            self.assertNotIn(b"/XRef", raw)
            self.assertLess(len(raw), 4500000)

            p1_pages = data["part1_pages"]
            self.assertGreaterEqual(p1_pages, 1)
            v_pdf, d_pdf, m_pdf = audit_second_appeal.audit_sec_appl_pdf(sec_appl, part1_pages=p1_pages)
            self.assertEqual(v_pdf, "PASS", f"PDF audit failed: {d_pdf}")
            self.assertEqual(m_pdf["pages"], p1_pages + 2)

            if pypdf is not None:
                reader = pypdf.PdfReader(str(sec_appl))
                for idx, pg in enumerate(reader.pages, 1):
                    w = float(pg.mediabox.width)
                    h = float(pg.mediabox.height)
                    rot = int(pg.get("/Rotate", 0)) or 0
                    self.assertLess(w, h, f"Page {idx} must be upright Portrait A4")
                    self.assertEqual(rot, 0, f"Page {idx} must have /Rotate=0")
                    txt = pg.extract_text() or ""
                    if idx <= p1_pages:
                        self.assertNotIn("self-attested", txt.lower(), f"Part 1 page {idx} must NOT say Self-Attested")
                    else:
                        self.assertIn("self-attested", txt.lower(), f"Part 2 page {idx} must carry Self-Attested footer")

    def test_02_sic_state_commission_offline_appeal(self) -> None:
        summary = (
            "Second Appeal under Section 19(3) before the Karnataka Information Commission seeking disclosure "
            "of municipal road drain desilting measurement books sought via Initial RTI BBMP/RTI/2026/0089 "
            "dated 05/09/2026, free of cost under Section 7(6), with penalty under Section 20(1)."
        )
        v_sum, d_sum, _ = audit_second_appeal.audit_portal_summary(summary, mode="sic")
        self.assertEqual(v_sum, "PASS", f"SIC summary failed: {d_sum}")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            sig = make_synthetic_signature(tmp_dir / "sig.jpg")
            sic_html = tmp_dir / "part1_sic.html"
            sic_html.write_text(
                populate_sic_html(ROOT_DIR / "assets" / "sic_petition_template.html", summary),
                encoding="utf-8",
            )
            proof = build_landscape_and_portrait_proof(tmp_dir, "state_proof.pdf")
            out_pdf = tmp_dir / "SIC_Sec_Appl.pdf"
            proc = subprocess.run(
                [
                    sys.executable, "-B",
                    str(ROOT_DIR / "scripts" / "build_second_appeal_pdf.py"),
                    "--mode", "assemble",
                    "--part1-html", str(sic_html),
                    "--signature", str(sig),
                    "--signer-name", "Aarav Sharma",
                    "--filing-date", "02/12/2026",
                    "--stamp-rule-label", "Part 2 - External Supporting Proof | State RTI Rules u/s 27(2)",
                    "--external-proofs", str(proof),
                    "--out", str(out_pdf),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"SIC build failed: {proc.stderr}\n{proc.stdout}")
            data = json.loads(proc.stdout)
            v_pdf, d_pdf, _ = audit_second_appeal.audit_sec_appl_pdf(out_pdf, part1_pages=data["part1_pages"])
            self.assertEqual(v_pdf, "PASS", f"SIC PDF audit failed: {d_pdf}")

    def test_03_standalone_quicksand_montserrat_proof_build(self) -> None:
        tpl = (ROOT_DIR / "assets" / "proof_exhibit_template.html").read_text(encoding="utf-8")
        filled = (
            tpl.replace("{{DOC_TITLE}}", "Exhibit P-01: Printable Email Service Proof")
            .replace("{{FOOTER_LEFT}}", "Reg 10 Service Proof | Aarav Sharma")
            .replace("{{HEADER_TITLE}}", "Exhibit P-01: Regulation 10 Advance Service Proof")
            .replace("{{HEADER_META}}", "Date: 02/12/2026 | Statutory Provision: Reg 10, CIC Management Regulations, 2007")
            .replace("{{RELEVANCE_SUMMARY}}", "Compiled printable record of advance email service to CPIO and FAA.")
            .replace(
                "{{EVIDENCE_ROWS}}",
                "<tr><td>02/12/2026</td><td>https://mail.google.com/mail/u/0/?ui=2&amp;view=pt</td>"
                "<td>Confirms compliance with advance-service mandate prior to CIC filing.</td></tr>",
            )
            .replace("{{EXTRA_SECTIONS}}", "<div class='section-label'>Notes</div><p>Clean printable view verification record.</p>")
            .replace("{{BSA_DEVICE_INFO}}", "Desktop | Synthetic Workstation | Serial: SYN-01 | Owned & Controlled | Hash: SHA-256")
            .replace("{{APPELLANT_PARENT_CLAUSE}}", ", Citizen of India")
            .replace("{{APPELLANT_ADDRESS_PUBLIC}}", "Sector 14, Dwarka, New Delhi 110075")
            .replace("{{APPELLANT_CITY}}", "New Delhi")
            .replace("{{BSA_TIMESTAMP_IST}}", "10:15 IST")
            .replace("{{APPELLANT_NAME}}", "Aarav Sharma")
            .replace("{{FILING_DATE}}", "02/12/2026")
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            sig = make_synthetic_signature(tmp_dir / "sig.jpg")
            proof_html = tmp_dir / "proof_exhibit.html"
            proof_html.write_text(filled, encoding="utf-8")
            proof_pdf = tmp_dir / "Proof_Email_Print.pdf"
            proc = subprocess.run(
                [
                    sys.executable, "-B",
                    str(ROOT_DIR / "scripts" / "build_second_appeal_pdf.py"),
                    "--mode", "build-proof",
                    "--part1-html", str(proof_html),
                    "--signature", str(sig),
                    "--out", str(proof_pdf),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"Proof build failed: {proc.stderr}\n{proc.stdout}")
            data = json.loads(proc.stdout)
            self.assertEqual(len(data["sha256_prefix"]), 12)
            self.assertTrue(data["integrity"]["is_pdf_1_4"])
            v_sp, d_sp, _ = audit_second_appeal.audit_sec_appl_pdf(proof_pdf, standalone_proof=True)
            self.assertEqual(v_sp, "PASS", f"Standalone proof audit failed: {d_sp}")
            raw = proof_pdf.read_bytes()
            self.assertTrue(raw.startswith(b"%PDF-1.4"))
            if pypdf is not None:
                txt = "".join(pg.extract_text() or "" for pg in pypdf.PdfReader(str(proof_pdf)).pages)
                self.assertIn("Advance Service Proof", txt)

    def test_04_portal_500_word_nic_ascii_maintainability_and_pdf_blocks(self) -> None:
        v_short, d_short, _ = audit_second_appeal.audit_portal_summary("Short appeal text.", mode="cic")
        self.assertEqual(v_short, "BLOCK")
        self.assertTrue(any(x["code"] == "CIC_PORTAL_TARGET_WINDOW" for x in d_short))

        over_500 = " ".join(["record"] * 505)
        v_over, d_over, _ = audit_second_appeal.audit_portal_summary(over_500, mode="cic")
        self.assertEqual(v_over, "BLOCK")
        self.assertTrue(any(x["code"] == "CIC_PORTAL_HARD_WORD_LIMIT" for x in d_over))

        for ch in ["&", "\u20b9", ";", '"', "'", "\u2014"]:
            bad = fit_to_word_window(f"Second appeal challenging denial {ch} under Section 19(3).")
            v_ch, _, _ = audit_second_appeal.audit_portal_summary(bad, mode="cic")
            self.assertEqual(v_ch, "BLOCK", f"Did not block char {ch!r}")

        new_q = fit_to_word_window("The Appellant requests CIC to additionally provide fresh inspection policy copies.")
        v_nq, d_nq, _ = audit_second_appeal.audit_portal_summary(new_q, mode="cic")
        self.assertEqual(v_nq, "BLOCK")
        self.assertTrue(any(x["code"] == "MAINTAINABILITY_NEW_QUERY_RISK" for x in d_nq))

        red_q = fit_to_word_window("Please direct the bank to refund my money immediately.")
        v_rq, d_rq, _ = audit_second_appeal.audit_portal_summary(red_q, mode="cic")
        self.assertEqual(v_rq, "BLOCK")
        self.assertTrue(any(x["code"] == "APPEAL_REDRESSAL_TRAP" for x in d_rq))

        # Verify BSA bypass fixed (Section 65B still caught even when BSA is mentioned) AND NH-65B not false-flagged
        v_65b, d_65b = audit_second_appeal.audit_draft_prose(
            "Certificate under BSA 2023 and Section 65B attached for work on NH-65B.",
            mode="cic",
        )
        self.assertEqual(v_65b, "BLOCK")
        self.assertTrue(any(x["code"] == "SUPERSEDED_STATUTE_65B" for x in d_65b))

        # Verify builder signature placeholder passes raw HTML audit, while PAN sharing a line with XXXX is blocked
        v_sig, d_sig = audit_second_appeal.audit_draft_prose("<html><body>{{SIGNATURE_IMG_TAG}}<p>Valid Sec 19(3) appeal.</p></body></html>")
        self.assertEqual(v_sig, "PASS", f"Builder signature token blocked in pre-build HTML audit: {d_sig}")

        v_pan, d_pan = audit_second_appeal.audit_draft_prose("Mobile: +91 XXXXXX9001 | PAN: ABCDE1234F")
        self.assertEqual(v_pan, "BLOCK")
        self.assertTrue(any(x["code"] == "UNMASKED_PAN" for x in d_pan))

        v_nh, d_nh = audit_second_appeal.audit_draft_prose(
            "Clean inspection appeal for NH-65B highway corridor and Gmail thread-f:190123456789012345.",
            mode="cic",
        )
        self.assertEqual(v_nh, "PASS", f"False positive on NH-65B or thread-f ID: {d_nh}")

        v_up, d_up = audit_second_appeal.audit_draft_prose(
            "Please upload the 4 auto-fetched documents separately in cpio slot alongside Sec 65B certificate.",
            mode="cic",
        )
        self.assertEqual(v_up, "BLOCK")
        codes = {x["code"] for x in d_up}
        self.assertIn("AUTO_FETCH_CONTRADICTION", codes)
        self.assertIn("SUPERSEDED_STATUTE_65B", codes)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            bad_html = tmp_dir / "bad_part1.html"
            bad_html.write_text(
                "<!DOCTYPE html><html><body><h1>Second Appeal</h1><p>Self-Attested</p></body></html>",
                encoding="utf-8",
            )
            bad_pdf = tmp_dir / "bad.pdf"
            build_second_appeal_pdf.compile_html_to_pdf(bad_html, bad_pdf)
            v_p1, d_p1, _ = audit_second_appeal.audit_sec_appl_pdf(bad_pdf, part1_pages=1)
            self.assertEqual(v_p1, "BLOCK")
            self.assertTrue(any(x["code"] in {"PART1_HAS_SELF_ATTESTED", "PDF_NOT_1_4"} for x in d_p1))

    def test_05_vector_safety_zero_pii_no_slop_and_separation_check(self) -> None:
        raw = b"(Width 1.23456 m) Tj 100.123456 200.987654 m 150.333333 250.666666 l"
        q = vector_engine.quantize_content_stream(raw, "r025")
        self.assertIn(b"(Width 1.23456 m)", q)
        self.assertIn(b"150.25", q)

        banned_pii = [
            re.compile("Sou" + "vik\\s+" + "Dey", re.I),
            re.compile("imso" + "vik", re.I),
            re.compile("\\bro" + "hit\\b", re.I),
            re.compile("Bali" + "sai|Pancha\\s*Daria|Shank" + "arpur|Purba\\s*Medinipur|7214" + "23|790818" + "2250", re.I),
            re.compile("1Xfoz" + "Rt4|1qxWF" + "Hav|1eKqp" + "Lbw|1T05M" + "qF2", re.I),
        ]
        slop_re = re.compile("\\b(?:foren" + "sic|gold" + "fish|loop" + "hole|7-strike)\\b", re.I)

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

        ref1 = (ROOT_DIR / "references" / "01-second-appeal-statutory-and-rules.md").read_text(encoding="utf-8")
        ref2 = (ROOT_DIR / "references" / "02-sc-hc-cic-precedents-and-evasion-refutations.md").read_text(encoding="utf-8")
        ref3 = (ROOT_DIR / "references" / "03-portal-onefile-and-pleading-playbook.md").read_text(encoding="utf-8")
        combined_refs = ref1 + "\n" + ref2 + "\n" + ref3
        self.assertNotIn("um_citizen.pdf", combined_refs, "Stage 1 rtionline manual leaked into Second Appeal references")

        for marker in ["Rule 8", "Rule 9 (Return of Appeal)", "Rule 10 (Process of Appeal", "Rule 11 (Procedure for Deciding Appeals)", "Regulation 10", "18(1)", "19(3)", "19(8)(b)", "20(1)"]:
            self.assertIn(marker, ref1)
        for case in [
            "Girish Ramchandra Deshpande",
            "Anjali Bhardwaj",
            "Subhash Chandra Agarwal",
            "Namit Sharma",
            "Aditya Bandopadhyay",
            "Manipur",
            "2024 INSC 513",
        ]:
            self.assertIn(case, ref2)
        for field in ["Information", "Action", "Clarification", "Others", "RTI_OTHER_DOCUMENT_1", "NewApplications.page"]:
            self.assertIn(field, ref3)
        skel = ref3.split("```text")[-1].split("```")[0]
        self.assertNotIn(";", skel, "Semicolon banned in NIC ASCII skeleton")
        self.assertNotIn("[", skel, "Brackets banned in NIC ASCII skeleton")
        self.assertNotIn("|", skel, "Pipe banned in NIC ASCII skeleton")
        self.assertTrue((ROOT_DIR / "assets" / "sic_petition_template.html").exists())
        self.assertTrue((ROOT_DIR / "scripts" / "vector_engine.py").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
