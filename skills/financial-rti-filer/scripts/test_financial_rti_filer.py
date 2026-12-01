#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline unit tests.
"""Unit and integration tests for financial-rti-filer."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import build_rti_pdf
from audit_rti_filing import audit_draft_text, audit_pdf_file, audit_portal_text
from build_rti_pdf import flatten_signature_to_data_uri, inject_signature_html, merge_and_fit_budget, sha256_prefix

try:
    from PIL import Image
except ImportError:
    Image = None


def make_valid_portal_text(target_len: int = 2850) -> str:
    base = (
        "Subject: CMS Audit Logs and Recorded Reasons for Complaint REF-2026-001\n\n"
        "Applicant: Example Applicant, State PIN 100001, applicant@example.com.\n"
        "Scope: Post-cutoff records distinct from prior RTI REF/R/26/00001.\n\n"
        "Furnish certified records u/s 2(f), 2(j) and reasons u/s 4(1)(d) RTI Act 2005:\n"
        "1. Complete CMS action log, file notings, and PDF access audit log for REF-2026-001 "
        "with official name, designation, email, and office phone u/s 4(1)(b)(ix)-(x) "
        "(Subhash Chandra Agarwal, B.S. Mathur), or confirm zero views in writing.\n"
        "2. Certified copies of all Regulated Entity submissions u/c 14(3) RB-IOS and "
        "CRPC email ingestion logs, or confirm zero reply sought in writing.\n"
        "3. Governing circular and existing compensation calculation sheet u/s 21(3) CICRA "
        "and RBI/DoR/2024-25/122 (CBSE v. Aditya Bandopadhyay, Kranti Associates).\n"
        "4. Sec 22 overrides Clause 14(1). Invoke Sec 5(3)-(5), Sec 6(3)/DoPT OM 10/2/2008-IR, "
        "Sec 7(6), Sec 7(8)(i), Sec 8(2) (Bhagat Singh), Sec 10(2), Sec 19(5), Sec 20(1)-(2).\n"
    )
    filler = "Certified record reference item verified from official correspondence archive. "
    while len(base) + len(filler) < target_len:
        base += filler
    rem = target_len - len(base)
    if rem > 0:
        base += ("A" * (rem - 1)) + "."
    return base[:target_len]


class TestFinancialRtiFiler(unittest.TestCase):
    def test_01_valid_portal_text_passes(self):
        txt = make_valid_portal_text(2860)
        verdict, defects, stats = audit_portal_text(txt)
        self.assertEqual(verdict, "PASS")
        self.assertEqual(defects, [])
        self.assertEqual(stats["char_count"], 2860)
        self.assertEqual(stats["disallowed_count"], 0)

    def test_02_disallowed_portal_chars_blocked(self):
        txt = make_valid_portal_text(2850)[:-3] + '";!'
        verdict, defects, stats = audit_portal_text(txt)
        self.assertEqual(verdict, "BLOCK")
        self.assertGreater(stats["disallowed_count"], 0)
        self.assertTrue(any(d["code"] == "PORTAL_DISALLOWED_CHARS" for d in defects))

    def test_03_why_and_redressal_traps_blocked(self):
        txt = make_valid_portal_text(2800) + "\n5. Why did the officer close this? Please reopen my complaint."
        verdict, defects, _ = audit_portal_text(txt, min_chars=2750, max_chars=2980)
        self.assertEqual(verdict, "BLOCK")
        self.assertTrue(any(d["code"] == "OPINION_WHY_TRAP" for d in defects))
        self.assertTrue(any(d["code"] == "REDRESSAL_TRAP" for d in defects))

    def test_04_prompt_leakage_and_banned_dash_blocked(self):
        draft = "VERIFIED FRESH INITIAL RTI \u2014 breaking the neck of the defense."
        verdict, defects = audit_draft_text(draft, strict=True)
        self.assertEqual(verdict, "BLOCK")
        codes = {d["code"] for d in defects}
        self.assertIn("BANNED_DASH", codes)
        self.assertIn("PROMPT_LEAKAGE", codes)

    def test_05_footer_pii_and_tracking_url_blocked(self):
        lines = ["Legal submission text."] * 10
        lines.append("See [RBI](https://www.rbi.org.in/?utm_source=test) (https://www.rbi.org.in/).")
        lines.append("Applicant PAN: ABCDE1234F")
        verdict, defects = audit_draft_text("\n".join(lines), strict=True)
        self.assertEqual(verdict, "BLOCK")
        codes = {d["code"] for d in defects}
        self.assertIn("TRACKING_LINK", codes)
        self.assertIn("FOOTER_PII", codes)

    def test_06_zero_pii_in_public_skill_files(self):
        import hashlib, re
        banned_sha256 = {'a59e52e7452ff4ca5a8ac6ef034e3c09b1124ff9fb06beeef58a51087312ad52', '649b5ff502bc6634bf4b50ad1fa865ec19c620ee9687301408c80beaadb45130', 'd8a4c97bed5b4704ed001019732e1a0566acbc750bf24798b0af6c2947a0b803', '5f7f25bbedc674dd837ff7ad9df4745bb960627f493e463185604d79e0cb436c', '3ba923a74d7dc7ebd23f43af459e88158caa385fc684b0816c08b4ccc5663398', 'c305c0a050df390a144891b2d2a2b2b73f82722096a74adc05ffe454dbfc2364', 'ee5d8fc63012b653551d6a849d709271d333e5b84ad45bf6d7f74782259f7a35', '78e11ec32b2082202abdfd8b6540c9d37dcf31e14e1feb01aa8dfd905c9c4374', '7541f0c5a26aaabe650efba69d796f2e18c8320b8cb7cb1cc6ff51035b84513f', '7cd67847b1c80aaeea1e5d7a9e2d0511859547ee5ba9ac933acd41bf915bd796', 'fe516f5ac9df1f65c1dcd507e07462feb8bb4ee22d24e11ac9b3da676ff6a13b', 'e7308bfafc5fa2378cb5adb7aa0d47b67c83422b52ef17a764bc8377bb4c4e0d', '15097e1bce10ac2031508e872a705e3525f882522864af7417070fd4ea322e12', 'e0c6607b13ad3794f93a9dddfdd1547ddca9022929551e8a22fba7043127ca1b', '658f277d706d266561b7617c9803d892ea9e577ea44a5d52d6753f0c35ff6be4', '0a48316656a2245b3397b995e939603adce18b46a61e9747c825331edc6f2ad4', '63d37f2fff21e957d1d8c60d2c57d72bc89a346742d14d0a0980668a89ef91a1', 'b50f59444eef99955a3ac7c721d41ff7fc544ecacd241c934a8e6bb6128f7deb', '50da8804a31bb8c8e7b1cdf88ee47f73f4d8c9b888b6564c8f78c96b1f098537', '1178d84f8f73f97b50a60a3b6ec98832db59d2c9e47a12ff437c81c9b1e6a309', '90f8d55cc47daff2c937a142c80517ee3a750e1bafd484259992e08314ba62a6'}
        check_lengths = [5, 6, 7, 8, 9, 10, 11, 13, 17, 19, 33, 36]
        structural_checks = [
            re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
            re.compile(r"\b1[A-Za-z0-9_-]{30,}\b"),
            re.compile(r"(?i)(?:c:\\users\\|c:/users/)[a-z0-9._-]+"),
            re.compile(r"[A-Za-z0-9._%+-]+@gmail\.com", re.I),
            re.compile(r"\b[6-9][0-9]{9}\b"),
        ]
        for path in SKILL_ROOT.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix not in {".md", ".html", ".py", ".yaml", ".json"}:
                continue
            content = path.read_text(encoding="utf-8", errors="replace")
            low = content.lower()
            for pat in structural_checks:
                for m in pat.finditer(content):
                    val = m.group(0)
                    if val != "ABCDE1234F" and not re.fullmatch(r"[0-9a-f]{64}", val):
                        self.fail(f"PII pattern '{val}' matched in {path.relative_to(SKILL_ROOT)}")
            for k in check_lengths:
                for i in range(0, max(0, len(low) - k + 1)):
                    sub = low[i : i + k]
                    if hashlib.sha256(sub.encode("utf-8")).hexdigest() in banned_sha256:
                        self.fail(f"Hashed restricted marker matched in {path.relative_to(SKILL_ROOT)}")

    def test_07_signature_flattening_and_pdf_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            if Image is not None:
                sig = Image.new("RGB", (120, 40), (242, 242, 242))
                for x in range(20, 100):
                    sig.putpixel((x, 20), (20, 30, 80))
                sig_path = tmp_dir / "sig.png"
                sig.save(sig_path)
                uri = flatten_signature_to_data_uri(sig_path)
                self.assertTrue(uri.startswith("data:image/png;base64,"))
                html = inject_signature_html("<body>{{SIGNATURE_IMG_TAG}}</body>", uri)
                self.assertIn("data:image/png;base64,", html)

            minimal_pdf = tmp_dir / "BANKRTI01.pdf"
            minimal_pdf.write_bytes(
                b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
                b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
                b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]>>endobj\n"
                b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n"
                b"0000000056 00000 n \n0000000111 00000 n \n"
                b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF\n"
            )
            self.assertEqual(len(sha256_prefix(minimal_pdf, 12)), 12)
            # Without pypdf text extraction in minimal blank test, allow size & filename verification
            verdict, defects, stats = audit_pdf_file(minimal_pdf, max_bytes=950000, enforce_stem=True)
            self.assertEqual(stats["bytes"], minimal_pdf.stat().st_size)
            self.assertFalse(any(d["code"] in {"PDF_OVER_BUDGET", "FILENAME_RULE", "INVALID_PDF_HEADER"} for d in defects))

    def test_08_merge_and_fit_budget_deduplicates_and_surfaces_api_errors(self):
        class DeprecationError(Exception):
            pass

        class BrokenWriter:
            def compress_identical_objects(self):
                raise DeprecationError("removed arg")

        with self.assertRaises(DeprecationError):
            build_rti_pdf._compress_identical_objects(BrokenWriter())

        if build_rti_pdf.pypdf is None:
            return

        from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject, NumberObject

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            front_pdf = tmp_dir / "front.pdf"
            fw = build_rti_pdf.pypdf.PdfWriter()
            fw.add_blank_page(595.28, 841.89)
            with open(front_pdf, "wb") as fp:
                fw.write(fp)

            payload = bytes((i * 73 + 19) % 256 for i in range(12000))
            exhibits = []
            for idx in range(3):
                ex_writer = build_rti_pdf.pypdf.PdfWriter()
                pg = ex_writer.add_blank_page(595.28, 841.89)
                stream = DecodedStreamObject()
                stream.set_data(payload)
                stream[NameObject("/Type")] = NameObject("/XObject")
                stream[NameObject("/Subtype")] = NameObject("/Form")
                stream[NameObject("/BBox")] = ArrayObject([NumberObject(0), NumberObject(0), NumberObject(100), NumberObject(100)])
                pg[NameObject("/Resources")] = DictionaryObject({NameObject("/XObject"): DictionaryObject({NameObject("/Fm0"): stream})})
                ex_path = tmp_dir / f"ex_{idx}.pdf"
                with open(ex_path, "wb") as fp:
                    ex_writer.write(fp)
                exhibits.append({"name": ex_path.name, "sha256": f"hash{idx}", "pdf_path": str(ex_path)})

            out_pdf = tmp_dir / "BANKRTI01.pdf"
            info = merge_and_fit_budget(front_pdf, exhibits, out_pdf, max_bytes=950000)
            self.assertTrue(info["within_budget"])
            self.assertEqual(info["total_pages"], 4)
            # Three 12 KB streams must collapse well below 2x payload size when pypdf supports deduplication (>= 5.0).
            if hasattr(build_rti_pdf.pypdf.PdfWriter, "compress_identical_objects"):
                self.assertLess(info["bytes"], 20000)


if __name__ == "__main__":
    unittest.main()
