#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Offline deterministic test suite using Python standard library.
"""Automated tests for cic-second-appeal: 500-word NIC gate, ASCII whitelist, auto-fetch check, PDF 1.4/split-attestation checks, and zero-PII audit."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
AUDIT_PATH = SKILL_DIR / "scripts" / "audit_cic_filing.py"
BUILD_PATH = SKILL_DIR / "scripts" / "build_cic_pdf.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


audit_mod = load_module("audit_cic_filing", AUDIT_PATH)
build_mod = load_module("build_cic_pdf", BUILD_PATH)


def build_valid_cic_portal_words(word_count: int = 472) -> str:
    head = (
        "Appeal under Section 19(3) and Complaint under Section 18(1) RTI Act 2005 against CPIO and FAA "
        "Reserve Bank of India regarding Initial RTI dated 01/01/2026 and First Appeal dated 01/02/2026 "
        "disposed within 90 days limitation u/s 19(3). Rule 8 advance service completed. "
        "Point 1 seeks CMS audit logs u/s 2(f) and 4(1)(d) and official names u/s 4(1)(b)(ix)-(x) citing "
        "Subhash Chandra Agarwal, Bhagat Singh, B.S. Mathur, and Aditya Bandopadhyay. Zero new queries added. "
        "Prayer: direct free supply u/s 7(6), inquire u/s 18(1) and 18(3), impose Rs. 250/day penalty u/s 20(1), "
        "and award compensation u/s 19(8)(b). "
    )
    filler = "Verify existing file notings and dak logs per Initial RTI points without exemption misuse u/s 19(5). "
    words = head.split()
    f_words = filler.split()
    idx = 0
    while len(words) < word_count:
        words.append(f_words[idx % len(f_words)])
        idx += 1
    return " ".join(words[:word_count])


class TestCicSecondAppealSkill(unittest.TestCase):
    def test_01_valid_portal_word_window(self):
        text = build_valid_cic_portal_words(475)
        status, defects, metrics = audit_mod.audit_cic_portal_text(text)
        self.assertEqual(status, "PASS", f"Expected PASS, got {defects}")
        self.assertEqual(metrics["word_count"], 475)
        self.assertEqual(metrics["disallowed_count"], 0)

    def test_02_rejects_over_500_words(self):
        text = build_valid_cic_portal_words(505)
        status, defects, _ = audit_mod.audit_cic_portal_text(text)
        self.assertEqual(status, "BLOCK")
        self.assertTrue(any(d["code"] == "CIC_PORTAL_HARD_WORD_LIMIT" for d in defects))

    def test_03_rejects_ampersand_rupee_pipe_angles_and_emdash(self):
        bad = build_valid_cic_portal_words(470) + " CPIO & FAA withheld \u20b9100 | <test> \u2014 error"
        status, defects, metrics = audit_mod.audit_cic_portal_text(bad)
        self.assertEqual(status, "BLOCK")
        self.assertGreater(metrics["disallowed_count"], 0)
        self.assertTrue(any(d["code"] == "NIC_PORTAL_DISALLOWED_CHAR" for d in defects))

    def test_04_blocks_new_queries_and_auto_fetch_contradiction(self):
        new_q = build_valid_cic_portal_words(465) + " Additionally furnish new records outside original RTI."
        status, defects, _ = audit_mod.audit_cic_portal_text(new_q)
        self.assertEqual(status, "BLOCK")
        self.assertTrue(any(d["code"] == "MAINTAINABILITY_NEW_QUERY_RISK" for d in defects))

        bad_advise = "Please upload the Initial RTI separately and upload the FAA Order separately to the portal."
        st2, dfs2 = audit_mod.audit_draft_prose(bad_advise)
        self.assertEqual(st2, "BLOCK")
        self.assertTrue(any(d["code"] == "AUTO_FETCH_CONTRADICTION" for d in dfs2))

    def test_05_blocks_bsa_regression_and_leakage(self):
        st, dfs = audit_mod.audit_draft_prose("Certificate u/s 65B Evidence Act VERIFIED FRESH.")
        self.assertEqual(st, "BLOCK")
        codes = {d["code"] for d in dfs}
        self.assertIn("SUPERSEDED_STATUTE_65B", codes)
        self.assertIn("PROMPT_LEAKAGE", codes)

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
        for path in SKILL_DIR.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix not in {".md", ".html", ".py", ".yaml", ".json"}:
                continue
            content = path.read_text(encoding="utf-8", errors="replace")
            low = content.lower()
            for pat in structural_checks:
                for m in pat.finditer(content):
                    val = m.group(0)
                    if val != "ABCDE1234F" and not re.fullmatch(r"[0-9a-f]{64}", val):
                        self.fail(f"PII pattern '{val}' matched in {path.relative_to(SKILL_DIR)}")
            for k in check_lengths:
                for i in range(0, max(0, len(low) - k + 1)):
                    sub = low[i : i + k]
                    if hashlib.sha256(sub.encode("utf-8")).hexdigest() in banned_sha256:
                        self.fail(f"Hashed restricted marker matched in {path.relative_to(SKILL_DIR)}")

    def test_07_required_skill_artifacts_exist(self):
        for rel in [
            "SKILL.md",
            "agents/openai.yaml",
            ".claude-plugin/plugin.json",
            "references/statutory-rulebook.md",
            "references/cic-second-appeal-playbook.md",
            "assets/cic_petition_template.html",
            "assets/proof_exhibit_template.html",
            "scripts/build_cic_pdf.py",
            "scripts/audit_cic_filing.py",
        ]:
            self.assertTrue((SKILL_DIR / rel).exists(), f"Missing required asset: {rel}")

    def test_08_write_strict_pdf14_deduplicates_objects_and_surfaces_api_errors(self):
        class DeprecationError(Exception):
            pass

        class BrokenWriter:
            pdf_header = "%PDF-1.4"
            pages = []

            def compress_identical_objects(self):
                raise DeprecationError("removed arg")

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(DeprecationError):
                build_mod.write_strict_pdf14(BrokenWriter(), Path(tmp) / "broken.pdf")

        if build_mod.pypdf is None:
            return

        from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject, NumberObject

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            payload = bytes((i * 73 + 19) % 256 for i in range(12000))
            writer = build_mod.pypdf.PdfWriter()
            for idx in range(3):
                ex_writer = build_mod.pypdf.PdfWriter()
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
                writer.add_page(build_mod.pypdf.PdfReader(str(ex_path)).pages[0])

            out_pdf = tmp_dir / "Sec_Appl.pdf"
            written = build_mod.write_strict_pdf14(writer, out_pdf)
            raw = out_pdf.read_bytes()
            self.assertTrue(raw.startswith(b"%PDF-1.4"))
            self.assertNotIn(b"/ObjStm", raw)
            self.assertNotIn(b"/XRef", raw)
            # Three 12 KB streams must collapse well below 2x payload size when pypdf supports deduplication (>= 5.0).
            if hasattr(writer, "compress_identical_objects"):
                self.assertLess(written, 20000)


if __name__ == "__main__":
    unittest.main()
