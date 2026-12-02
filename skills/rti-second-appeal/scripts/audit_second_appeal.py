#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline local verification; zero network calls.
"""
Deterministic Verification Gate for Universal Second Appeals (Section 19(3)) and
Complaints (Section 18(1)) on dss.cic.gov.in and State Information Commissions.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    import pypdf
except ImportError:
    pypdf = None

EM_DASH = "\u2014"
EN_DASH = "\u2013"
RUPEE_SIGN = "\u20b9"
CURLY_QUOTES = ("\u2018", "\u2019", "\u201c", "\u201d")
ZERO_WIDTH_RE = re.compile(r"[\u200B\u200C\u200D\uFEFF\u202E]")

# Strict plain NIC/CIC ASCII verified on dss.cic.gov.in + quotes ban
NIC_DISALLOWED_CHARS = set("&|<>₹;[]{}*~^`\\\"'")

SECRET_REGEXES = [
    re.compile(r"s" + r"k-[A-Za-z0-9]{20,}"),
    re.compile(r"g" + r"hp_[A-Za-z0-9]{36}"),
    re.compile(r"n" + r"pm_[A-Za-z0-9]{36}"),
    re.compile(r"A" + r"KIA[0-9A-Z]{16}"),
    re.compile(r"A" + r"Iza[0-9A-Za-z_-]{35}"),
]

PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
AADHAAR_RE = re.compile(r"\b[2-9][0-9]{3}\s?[0-9]{4}\s?[0-9]{4}\b")
ACCOUNT_RE = re.compile(r"\b[0-9]{11,18}\b")

SAFE_ID_PREFIXES = (
    "cms", "n20", "sha", "utr", "case", "complaint", "thread-f", "permthid",
    "grievance", "ipo", "postal", "consignment", "tracking", "order",
    "tender", "challan", "rti", "pfms", "diary", "reg",
)

TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "gclid", "fbclid", "mc_eid", "ref", "source", "session_id", "trk",
}

OFFICIAL_DOMAINS = {
    "indiacode.gov.in", "www.indiacode.nic.in", "egazette.gov.in",
    "main.sci.gov.in", "sci.gov.in", "services.ecourts.gov.in", "ecourts.gov.in",
    "www.rbi.org.in", "rbi.org.in", "rbidocs.rbi.org.in",
    "rtionline.gov.in", "dss.cic.gov.in", "cic.gov.in", "dopt.gov.in", "igod.gov.in",
    "www.sebi.gov.in", "sebi.gov.in", "irdai.gov.in", "ncdrc.nic.in",
    "indiankanoon.org", "www.indiankanoon.org", "mail.google.com",
    "sbi.co.in", "www.sbi.co.in", "pnbindia.in", "www.pnbindia.in",
    "bankofbaroda.in", "canarabank.com", "licindia.in",
}

LEAKAGE_PHRASES = [
    "verified fresh", "non-duplicate filing", "non-duplication lock",
    "1:1 mirror", "strictly excluded", "zero disallowed characters",
    "zero new attachments", "passing verification gate", "masked for privacy",
    "without postmaster rejection", "postmaster rejection", "break the neck",
    "smoking gun", "binary fork trap", "7-strike", "hostile goldfish",
    "elephant pass", "loophole", "hypocrisy", "destroys",
]

BANNED_AI_SLOP_RE = re.compile(
    r"\b(?:forensic(?:ally)?|delve|tapestry|testament|underscore[sd]?|pivotal|crucial|"
    r"vital|paramount|meticulous(?:ly)?|holistic|synergistic|synergy|robust|seamless(?:ly)?|"
    r"leverage[sd]?|utiliz(?:e[sd]?|ing)|landscape|realm|catalyst|egregious|systemic\s+failure|"
    r"silver\s+bullet|weaponiz(?:e[sd]?|ing))\b",
    re.IGNORECASE,
)

STRUCTURAL_SLOP_RE = [
    re.compile(r"\b(?:serves\s+as|stands\s+as|functions\s+as|operates\s+as)\b", re.IGNORECASE),
    re.compile(r"\blet's\s+(?:dive|explore|break\s+this\s+down)\b", re.IGNORECASE),
    re.compile(r"\bnot\s+just\s+[^,.]{1,50},\s+but\s+also\b", re.IGNORECASE),
]

REDRESSAL_TRAP_RE = re.compile(
    r"\b(?:please\s+reopen\s+(?:my\s+)?complaint|direct\s+the\s+bank\s+to\s+refund|refund\s+my\s+money|resolve\s+my\s+(?:bank\s+)?dispute)\b",
    re.IGNORECASE,
)

NEW_QUERY_RISK_RE = re.compile(
    r"\b(?:additionally\s+(?:furnish|provide|supply)|fresh\s+(?:query|information\s+sought)|new\s+rti\s+point|also\s+supply\s+new)\b",
    re.IGNORECASE,
)

SUPERVISOR_UPLOAD_BAD_RE = re.compile(
    r"(?:\bupload\s+(?:the\s+)?(?:initial\s+rti|cpio\s+reply|first\s+appeal|faa\s+order)\s+separately\b"
    r"|\bupload\s+(?:the\s+)?(?:4|four)\s+auto-?fetched\b"
    r"|\battach\s+(?:copy\s+of\s+)?initial\s+rti\s+in\s+cpio\s+slot\b)",
    re.IGNORECASE,
)

SUPERSEDED_STATUTE_RE = re.compile(
    r"(?:\b(?:Section|Sec\.?|u/s)\s*65-?B\b"
    r"|\b(?:Indian\s+Penal\s+Code|IPC\s+Section)\b"
    r"|\b(?:Section|Sec\.?|u/s)\s*\d+[A-Z]?\s+(?:of\s+(?:the\s+)?)?IPC\b"
    r"|\b(?:Cr\.?P\.?C\.?|Code\s+of\s+Criminal\s+Procedure)\b)",
    re.IGNORECASE,
)

BUILDER_PLACEHOLDERS = {
    "{{SIGNATURE_IMG_TAG}}",
    "{{BSA_DEVICE_INFO}}",
    "{{BSA_TIMESTAMP_IST}}",
    "{{APPELLANT_PARENT_CLAUSE}}",
    "{{SCHEDULE_ROWS}}",
}


def audit_portal_summary(
    text: str,
    mode: str = "cic",
    min_words: int = 460,
    max_words: int = 490,
) -> tuple[str, list[dict], dict]:
    normalized = text.replace("\r\n", "\n").strip()
    defects: list[dict] = []
    words = normalized.split() if normalized else []
    word_count = len(words)

    if mode == "cic":
        if word_count > 500:
            defects.append({
                "code": "CIC_PORTAL_HARD_WORD_LIMIT",
                "severity": "BLOCK",
                "message": f"CIC portal word count {word_count} exceeds dss.cic.gov.in hard 500-word cap.",
            })
        elif word_count < min_words or word_count > max_words:
            defects.append({
                "code": "CIC_PORTAL_TARGET_WINDOW",
                "severity": "BLOCK",
                "message": f"CIC portal word count {word_count} falls outside target window [{min_words}, {max_words}].",
            })

    disallowed = []
    if mode == "cic":
        for line_no, line in enumerate(normalized.split("\n"), 1):
            for col_no, ch in enumerate(line, 1):
                if ord(ch) > 127 or ch in NIC_DISALLOWED_CHARS or (ch in (EM_DASH, EN_DASH, RUPEE_SIGN)):
                    disallowed.append({"line": line_no, "col": col_no, "char": ch, "codepoint": f"U+{ord(ch):04X}"})

        if disallowed:
            defects.append({
                "code": "NIC_PORTAL_DISALLOWED_CHAR",
                "severity": "BLOCK",
                "message": f"Found {len(disallowed)} character(s) rejected/corrupted on portal (use 'and' not '&', 'Rs.' not rupee glyph, zero quotes, plain ASCII).",
                "samples": disallowed[:12],
            })
    else:
        if EM_DASH in normalized or EN_DASH in normalized or any(q in normalized for q in CURLY_QUOTES) or ZERO_WIDTH_RE.search(normalized):
            defects.append({
                "code": "SIC_TYPOGRAPHY_DEFECT",
                "severity": "BLOCK",
                "message": "Em/en dashes, curly quotes, or zero-width chars banned in SIC appeal copy.",
            })

    if NEW_QUERY_RISK_RE.search(normalized):
        defects.append({
            "code": "MAINTAINABILITY_NEW_QUERY_RISK",
            "severity": "BLOCK",
            "message": "Detected phrasing suggesting fresh Sec 6(1) queries inside Second Appeal summary; Sec 19(3) bars new queries.",
        })

    if REDRESSAL_TRAP_RE.search(normalized):
        defects.append({
            "code": "APPEAL_REDRESSAL_TRAP",
            "severity": "BLOCK",
            "message": "Detected non-RTI grievance redressal phrasing; restrict prayers to Sec 19(3), Sec 18(1), Sec 19(8)(b), and Sec 20.",
        })

    metrics = {"word_count": word_count, "char_count": len(normalized), "disallowed_count": len(disallowed), "mode": mode}
    return ("PASS" if not defects else "BLOCK"), defects, metrics


def audit_draft_prose(text: str, mode: str = "cic", allow_raw_pii: bool = False) -> tuple[str, list[dict]]:
    defects: list[dict] = []
    remaining_ph = [m.group(0) for m in re.finditer(r"\{\{[A-Z0-9_]+\}\}", text) if m.group(0) not in BUILDER_PLACEHOLDERS]
    if remaining_ph:
        defects.append({"code": "UNREPLACED_PLACEHOLDER", "severity": "BLOCK", "message": f"Unreplaced placeholder(s) remaining in draft: {remaining_ph[:5]}"})
    if EM_DASH in text or EN_DASH in text:
        defects.append({"code": "BANNED_DASH_CHAR", "severity": "BLOCK", "message": "Em or en dash found; replace with plain ASCII hyphen '-'."})
    if any(q in text for q in CURLY_QUOTES):
        defects.append({"code": "CURLY_QUOTES", "severity": "BLOCK", "message": "Smart/curly quotes found."})
    if ZERO_WIDTH_RE.search(text):
        defects.append({"code": "ZERO_WIDTH_CHAR", "severity": "BLOCK", "message": "Zero-width Unicode characters detected."})
    if mode == "cic" and SUPERVISOR_UPLOAD_BAD_RE.search(text):
        defects.append({"code": "AUTO_FETCH_CONTRADICTION", "severity": "BLOCK", "message": "Never advise uploading auto-fetched RTI/CPIO/FA/FAA documents separately on dss.cic.gov.in."})

    lower = text.lower()
    for phrase in LEAKAGE_PHRASES:
        if phrase in lower:
            defects.append({"code": "PROMPT_LEAKAGE", "severity": "BLOCK", "message": f"Internal workflow term '{phrase}' leaked into deliverable."})
    m_slop = BANNED_AI_SLOP_RE.search(text)
    if m_slop:
        defects.append({"code": "AI_SLOP_TERM", "severity": "BLOCK", "message": f"Banned AI filler term '{m_slop.group(0)}' detected."})
    for pat in STRUCTURAL_SLOP_RE:
        m = pat.search(text)
        if m:
            defects.append({"code": "AI_SLOP_STRUCTURE", "severity": "BLOCK", "message": f"AI rhetorical template '{m.group(0)}' detected."})
    for s_pat in SECRET_REGEXES:
        if s_pat.search(text):
            defects.append({"code": "SECRET_TOKEN_EXPOSURE", "severity": "BLOCK", "message": "Secret/credential token pattern detected."})

    if SUPERSEDED_STATUTE_RE.search(text):
        defects.append({"code": "SUPERSEDED_STATUTE_65B", "severity": "BLOCK", "message": "Replace repealed Evidence Act Section 65B with Section 63(4), Bharatiya Sakshya Adhiniyam (BSA), 2023."})

    if not allow_raw_pii:
        for idx, line in enumerate(text.splitlines(), 1):
            low = line.lower()
            if "data:image/" in low:
                continue
            if PAN_RE.search(line):
                defects.append({"code": "UNMASKED_PAN", "severity": "BLOCK", "line": idx, "message": "Unmasked PAN detected."})
            if AADHAAR_RE.search(line):
                defects.append({"code": "UNMASKED_AADHAAR", "severity": "BLOCK", "line": idx, "message": "Unmasked 12-digit Aadhaar-like number detected."})
            if "xxxx" not in low and "****" not in line:
                if ACCOUNT_RE.search(line) and not any(pfx in low for pfx in SAFE_ID_PREFIXES):
                    defects.append({"code": "UNMASKED_ACCOUNT", "severity": "BLOCK", "line": idx, "message": "Unmasked 11-18 digit numeric identifier detected; verify context or mask sensitive account/phone IDs."})

    for m in re.finditer(r"https?://[^\s\)\]>\"']+", text):
        parsed = urlparse(m.group(0))
        qs = parse_qs(parsed.query)
        bad_params = set(qs.keys()) & TRACKING_PARAMS
        if bad_params:
            defects.append({"code": "URL_TRACKING_PARAM", "severity": "BLOCK", "message": f"Tracking parameters {sorted(bad_params)} in URL."})
        domain = (parsed.hostname or "").lower()
        if domain and not domain.endswith((".gov.in", ".nic.in", ".org.in")) and domain not in OFFICIAL_DOMAINS:
            defects.append({"code": "UNOFFICIAL_URL_DOMAIN", "severity": "WARN", "message": f"Citation URL uses non-allowlisted domain '{domain}'."})

    blocks = [d for d in defects if d["severity"] == "BLOCK"]
    return ("PASS" if not blocks else "BLOCK"), defects


def audit_sec_appl_pdf(
    pdf_path: Path,
    part1_pages: int | None = None,
    max_bytes: int = 4500000,
    standalone_proof: bool = False,
) -> tuple[str, list[dict], dict]:
    defects: list[dict] = []
    if not pdf_path.exists():
        return "BLOCK", [{"code": "PDF_MISSING", "severity": "BLOCK", "message": f"PDF not found: {pdf_path}"}], {}
    if pypdf is None:
        return "BLOCK", [{"code": "PDF_DEPENDENCY_MISSING", "severity": "BLOCK", "message": "pypdf is required to validate Sec_Appl.pdf structure and text."}], {}

    raw = pdf_path.read_bytes()
    size_bytes = len(raw)
    header = raw.splitlines()[0].decode("latin-1", errors="ignore") if raw else ""
    metrics = {"bytes": size_bytes, "max_bytes": max_bytes, "header": header}

    if size_bytes > max_bytes:
        defects.append({"code": "PDF_SIZE_OVER_LIMIT", "severity": "BLOCK", "message": f"PDF size {size_bytes} bytes exceeds strict {max_bytes} byte (<4.5 MB) limit."})
    if not raw.startswith(b"%PDF-1.4"):
        defects.append({"code": "PDF_NOT_1_4", "severity": "BLOCK", "message": f"Sec_Appl.pdf must start with '%PDF-1.4'; found '{header}'."})
    if b"/ObjStm" in raw:
        defects.append({"code": "PDF_HAS_OBJSTM", "severity": "BLOCK", "message": "Forbidden /ObjStm object stream found in Sec_Appl.pdf."})
    if b"/XRef" in raw:
        defects.append({"code": "PDF_HAS_XREF_STREAM", "severity": "BLOCK", "message": "Forbidden /XRef cross-reference stream found in Sec_Appl.pdf."})
    if b"/Encrypt" in raw:
        defects.append({"code": "PDF_ENCRYPTED", "severity": "BLOCK", "message": "Encrypted PDF disallowed."})

    reader = pypdf.PdfReader(str(pdf_path))
    metrics["pages"] = len(reader.pages)
    landscape = []
    part1_self_attest = []
    part2_missing_attest = []
    part2_placeholder_attest = []
    part1_text_pages = 0
    limit_p1 = len(reader.pages) if standalone_proof else (part1_pages if part1_pages is not None else len(reader.pages))
    all_txt = []

    for idx, pg in enumerate(reader.pages, 1):
        w = float(pg.mediabox.width)
        h = float(pg.mediabox.height)
        rot = int(pg.get("/Rotate", 0)) or 0
        if w > h or rot != 0:
            landscape.append({"page": idx, "width": w, "height": h, "rotate": rot})
        txt = pg.extract_text() or ""
        all_txt.append(txt)
        low_txt = txt.lower()
        if idx <= limit_p1:
            if len(txt.strip()) > 30:
                part1_text_pages += 1
            if not standalone_proof and ("self-attested" in low_txt or "self attested" in low_txt):
                part1_self_attest.append(idx)
        else:
            if "self-attested" not in low_txt:
                part2_missing_attest.append(idx)
            if "appellant name" in low_txt or "dd/mm/yyyy" in low_txt:
                part2_placeholder_attest.append(idx)

    metrics["part1_text_pages"] = part1_text_pages
    if landscape:
        defects.append({"code": "PDF_NON_PORTRAIT_PAGE", "severity": "BLOCK", "message": f"Non-portrait or rotated pages found: {landscape}"})
    if standalone_proof and part1_text_pages < len(reader.pages):
        defects.append({"code": "PROOF_LOW_SELECTABLE_TEXT", "severity": "BLOCK", "message": f"Only {part1_text_pages}/{len(reader.pages)} standalone proof pages have selectable text."})
    elif part1_pages and part1_text_pages < part1_pages:
        defects.append({"code": "PART1_RASTERIZED_TEXT", "severity": "BLOCK", "message": f"Only {part1_text_pages}/{part1_pages} Part 1 pages have selectable text."})
    if part1_self_attest:
        defects.append({"code": "PART1_HAS_SELF_ATTESTED", "severity": "BLOCK", "message": f"Part 1 petition pages MUST NOT say Self-Attested; found on pages {part1_self_attest}."})
    if part2_missing_attest:
        defects.append({"code": "PART2_MISSING_SELF_ATTESTED", "severity": "BLOCK", "message": f"Part 2 proof pages missing mandatory 'Self-Attested' footer stamp: {part2_missing_attest}."})
    if part2_placeholder_attest:
        defects.append({"code": "PART2_PLACEHOLDER_STAMP", "severity": "BLOCK", "message": f"Part 2 footer contains unreplaced placeholder name/date on pages {part2_placeholder_attest}."})

    joined = " ".join(all_txt)
    if BANNED_AI_SLOP_RE.search(joined):
        defects.append({"code": "PDF_AI_SLOP", "severity": "BLOCK", "message": "Banned AI-slop term detected inside PDF text."})
    if EM_DASH in joined or EN_DASH in joined or any(q in joined for q in CURLY_QUOTES) or ZERO_WIDTH_RE.search(joined):
        defects.append({"code": "PDF_TYPOGRAPHY_DEFECT", "severity": "BLOCK", "message": "Em/en dash, curly quotes, or zero-width chars detected inside PDF text."})
    if SUPERSEDED_STATUTE_RE.search(joined):
        defects.append({"code": "PDF_SUPERSEDED_65B", "severity": "BLOCK", "message": "Superseded Section 65B citation detected inside PDF text."})
    if re.search(r"\{\{[A-Z0-9_]+\}\}", joined):
        defects.append({"code": "PDF_UNREPLACED_PLACEHOLDER", "severity": "BLOCK", "message": "Unreplaced {{PLACEHOLDER}} string found inside PDF."})
    for phrase in LEAKAGE_PHRASES:
        if phrase in joined.lower():
            defects.append({"code": "PDF_PROMPT_LEAKAGE", "severity": "BLOCK", "message": f"Banned internal workflow phrase '{phrase}' found inside PDF text."})

    blocks = [d for d in defects if d["severity"] == "BLOCK"]
    return ("PASS" if not blocks else "BLOCK"), defects, metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic audit gate for CIC/SIC Second Appeals.")
    parser.add_argument("--portal-text", help="Path to 460-490 word NIC/CIC portal summary text file.")
    parser.add_argument("--draft-text", help="Path to petition HTML/Markdown or advance-service email draft.")
    parser.add_argument("--pdf", help="Path to assembled Sec_Appl.pdf.")
    parser.add_argument("--mode", choices=["cic", "sic"], default="cic")
    parser.add_argument("--part1-pages", type=int, help="Exact page count of Part 1 petition inside Sec_Appl.pdf (0 only for pre-stamped Part 2 proof bundles).")
    parser.add_argument("--standalone-proof", action="store_true", help="Audit a standalone Quicksand-Montserrat proof PDF (--mode build-proof) without Part 2 self-attest stamps.")
    parser.add_argument("--min-words", type=int, default=460)
    parser.add_argument("--max-words", type=int, default=490)
    parser.add_argument("--max-bytes", type=int, default=4500000)
    parser.add_argument("--allow-raw-pii", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if not any([args.portal_text, args.draft_text, args.pdf]):
        print("Error: Provide at least one of --portal-text, --draft-text, or --pdf.", file=sys.stderr)
        return 2

    if args.pdf and not args.standalone_proof and args.part1_pages is None:
        print("Error: --part1-pages is required when auditing Sec_Appl.pdf (or pass --standalone-proof for pre-assembly proof PDFs).", file=sys.stderr)
        return 2

    overall_defects: list[dict] = []
    report: dict = {"status": "PASS", "checks": {}}

    if args.portal_text:
        p_path = Path(args.portal_text)
        if not p_path.exists():
            print(f"Error: --portal-text file not found: {p_path}", file=sys.stderr)
            return 2
        p_txt = p_path.read_text(encoding="utf-8")
        st, dfs, met = audit_portal_summary(p_txt, mode=args.mode, min_words=args.min_words, max_words=args.max_words)
        report["checks"]["portal_text"] = {"status": st, "metrics": met, "defects": dfs}
        overall_defects.extend(dfs)
        st2, dfs2 = audit_draft_prose(p_txt, mode=args.mode, allow_raw_pii=args.allow_raw_pii)
        report["checks"]["portal_hygiene"] = {"status": st2, "defects": dfs2}
        overall_defects.extend(dfs2)

    if args.draft_text:
        d_path = Path(args.draft_text)
        if not d_path.exists():
            print(f"Error: --draft-text file not found: {d_path}", file=sys.stderr)
            return 2
        d_txt = d_path.read_text(encoding="utf-8")
        st, dfs = audit_draft_prose(d_txt, mode=args.mode, allow_raw_pii=args.allow_raw_pii)
        report["checks"]["draft_prose"] = {"status": st, "defects": dfs}
        overall_defects.extend(dfs)

    if args.pdf:
        st, dfs, met = audit_sec_appl_pdf(Path(args.pdf), args.part1_pages, args.max_bytes, standalone_proof=args.standalone_proof)
        report["checks"]["pdf"] = {"status": st, "metrics": met, "defects": dfs}
        overall_defects.extend(dfs)

    blocks = [d for d in overall_defects if d["severity"] == "BLOCK"]
    warns = [d for d in overall_defects if d["severity"] == "WARN"]
    report["status"] = "BLOCK" if blocks or (args.strict and warns) else ("WARN" if warns else "PASS")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"AUDIT STATUS: {report['status']} | BLOCK={len(blocks)} | WARN={len(warns)}")
        for d in overall_defects:
            print(f"  [{d['severity']}] {d['code']}: {d['message']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
