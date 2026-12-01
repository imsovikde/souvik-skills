#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline local compliance audit; zero network calls.
"""
Deterministic Verification Gate for Financial-Sector Initial RTI & First Appeals (rtionline.gov.in).
Validates portal character bounds, ASCII whitelist, anti-deflection traps, Indian legal verification,
zero prompt leakage, humanizer anti-slop rules, and compiled under-1-MB selectable vector PDFs.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    import pypdf
except ImportError:
    pypdf = None

RTIO_ALLOWED_CHAR_RE = re.compile(r"^[A-Za-z0-9 \n,.\-_()/@:&\\?%]*$")
EM_DASH = "\u2014"
EN_DASH = "\u2013"
CURLY_QUOTES = ("\u2018", "\u2019", "\u201c", "\u201d")
ZERO_WIDTH_RE = re.compile(r"[\u200B\u200C\u200D\uFEFF\u202E]")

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

TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "gclid", "fbclid", "mc_eid", "ref", "source", "session_id", "trk",
}

OFFICIAL_DOMAINS = {
    "indiacode.gov.in", "www.indiacode.nic.in", "egazette.gov.in",
    "main.sci.gov.in", "sci.gov.in", "services.ecourts.gov.in", "ecourts.gov.in",
    "www.rbi.org.in", "rbi.org.in", "rbidocs.rbi.org.in",
    "rtionline.gov.in", "cic.gov.in", "dopt.gov.in",
    "www.sebi.gov.in", "sebi.gov.in", "irdai.gov.in", "ncdrc.nic.in",
}

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

LEAKAGE_PHRASES = [
    "verified fresh", "non-duplicate filing", "non-duplication lock",
    "1:1 mirror", "strictly excluded", "zero disallowed characters",
    "zero new attachments", "passing verification gate", "masked for privacy",
    "without postmaster rejection", "postmaster rejection", "break the neck",
    "smoking gun", "forensic proof", "loophole", "hypocrisy", "destroys",
]

AI_SLOP_PATTERNS = [
    re.compile(r"\b(?:delve|tapestry|testament|pivotal|crucial|meticulous(?:ly)?|holistic|synergistic)\b", re.IGNORECASE),
    re.compile(r"\b(?:serves\s+as|stands\s+as|functions\s+as|operates\s+as)\b", re.IGNORECASE),
    re.compile(r"\blet's\s+(?:dive|explore|break\s+this\s+down)\b", re.IGNORECASE),
]

REDRESSAL_TRAP_RE = re.compile(
    r"\b(?:please\s+reopen\s+(?:my\s+)?complaint|direct\s+the\s+bank\s+to\s+refund|refund\s+my\s+money|resolve\s+my\s+grievance)\b",
    re.IGNORECASE,
)


def audit_portal_text(text: str, min_chars: int = 2750, max_chars: int = 2980) -> tuple[str, list[dict], dict]:
    normalized = text.replace("\r\n", "\n")
    defects: list[dict] = []
    length = len(normalized)

    if length > 3000:
        defects.append({
            "code": "PORTAL_HARD_LIMIT_EXCEEDED",
            "severity": "BLOCK",
            "message": f"Portal text length {length} exceeds rtionline.gov.in hard 3,000-char limit.",
        })
    elif length < min_chars or length > max_chars:
        defects.append({
            "code": "PORTAL_TARGET_WINDOW",
            "severity": "BLOCK",
            "message": f"Portal text length {length} falls outside target window [{min_chars}, {max_chars}].",
        })

    disallowed = []
    for line_no, line in enumerate(normalized.split("\n"), 1):
        for col_no, ch in enumerate(line, 1):
            if not RTIO_ALLOWED_CHAR_RE.match(ch):
                disallowed.append({"line": line_no, "col": col_no, "char": ch, "codepoint": f"U+{ord(ch):04X}"})
    if disallowed:
        sample = ", ".join(f"{d['char']}({d['codepoint']})@L{d['line']}:{d['col']}" for d in disallowed[:8])
        defects.append({
            "code": "PORTAL_DISALLOWED_CHARS",
            "severity": "BLOCK",
            "message": f"{len(disallowed)} disallowed character(s) for rtionline.gov.in: {sample}",
        })

    for line_no, line in enumerate(normalized.split("\n"), 1):
        stripped = line.strip()
        if re.match(r"^(?:\d+\.|\([a-z0-9]+\))\s+", stripped):
            if re.search(r"\b(?:why|whether)\b", stripped, re.IGNORECASE) or re.search(
                r"\bhow\s+(?:did|was|were|is|are|can|could|does|do)\b", stripped, re.IGNORECASE
            ):
                defects.append({
                    "code": "OPINION_WHY_TRAP",
                    "severity": "BLOCK",
                    "line": line_no,
                    "message": "Interrogative opinion phrasing ('why'/'how'/'whether') inside query invites Sec 2(f) rejection.",
                    "excerpt": stripped[:90],
                })
        if REDRESSAL_TRAP_RE.search(stripped):
            defects.append({
                "code": "REDRESSAL_TRAP",
                "severity": "BLOCK",
                "line": line_no,
                "message": "Grievance-redressal phrasing detected inside RTI portal text; demand existing records u/s 2(f) instead.",
                "excerpt": stripped[:90],
            })

    lower_txt = normalized.lower()
    for phrase in LEAKAGE_PHRASES:
        if phrase in lower_txt:
            defects.append({
                "code": "PROMPT_LEAKAGE",
                "severity": "BLOCK",
                "message": f"Banned prompt-leakage or non-legal phrase detected: '{phrase}'.",
            })

    verdict = "BLOCK" if any(d["severity"] == "BLOCK" for d in defects) else "PASS"
    stats = {"char_count": length, "disallowed_count": len(disallowed)}
    return verdict, defects, stats


def audit_draft_text(text: str, strict: bool = False) -> tuple[str, list[dict]]:
    defects: list[dict] = []
    lines = text.splitlines()

    for idx, line in enumerate(lines, 1):
        if ZERO_WIDTH_RE.search(line):
            defects.append({"code": "ZERO_WIDTH_UNICODE", "severity": "BLOCK", "line": idx, "message": "Hidden zero-width character detected."})
        if EM_DASH in line or EN_DASH in line:
            defects.append({"code": "BANNED_DASH", "severity": "BLOCK", "line": idx, "message": "Banned em dash or en dash detected."})
        if any(q in line for q in CURLY_QUOTES):
            defects.append({"code": "CURLY_QUOTE", "severity": "BLOCK", "line": idx, "message": "Curly quotation mark detected; use straight ASCII quotes or omit."})
        for sec_re in SECRET_REGEXES:
            if sec_re.search(line):
                defects.append({"code": "SECRET_TOKEN", "severity": "BLOCK", "line": idx, "message": "Potential secret token exposed."})

        low = line.lower()
        for phrase in LEAKAGE_PHRASES:
            if phrase in low:
                defects.append({"code": "PROMPT_LEAKAGE", "severity": "BLOCK", "line": idx, "message": f"Banned leakage/slang phrase '{phrase}' detected."})
        for slop_re in AI_SLOP_PATTERNS:
            if slop_re.search(line):
                defects.append({"code": "AI_SLOP", "severity": "REVIEW", "line": idx, "message": f"AI-style wording matched '{slop_re.pattern}'."})

        for match in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", line):
            link_text = match.group(1).strip()
            url = match.group(2).strip()
            parsed = urlparse(url)
            if parsed.scheme in ("http", "https"):
                qs = parse_qs(parsed.query)
                found_tracking = [k for k in qs if k.lower() in TRACKING_PARAMS]
                if found_tracking:
                    defects.append({"code": "TRACKING_LINK", "severity": "BLOCK", "line": idx, "message": f"Tracking query params in URL: {found_tracking}"})
                outside = line[: match.start()] + link_text + line[match.end() :]
                if not ((url in outside) or (link_text == url) or (parsed.netloc in link_text)):
                    defects.append({"code": "HIDDEN_URL", "severity": "BLOCK", "line": idx, "message": "Markdown hyperlink hides URL destination."})
                domain = parsed.netloc.lower()
                if "gov.in" not in domain and "nic.in" not in domain and domain not in OFFICIAL_DOMAINS:
                    if any(term in low for term in ("circular", "act", "section", "ombudsman", "rule", "order")):
                        defects.append({"code": "UNOFFICIAL_DOMAIN", "severity": "REVIEW", "line": idx, "message": f"Unofficial legal domain '{domain}'."})

    header_re = re.compile(
        r"\b(?:the\s+)?(?:following\s+)?(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+"
        r"(grounds|reasons|documents|communications|notices|points|violations|issues|facts|events|claims|annexures)\s*(?::|\.)",
        re.IGNORECASE,
    )
    for idx, line in enumerate(lines):
        m = header_re.search(line)
        if m:
            num_str = m.group(1).lower()
            stated = int(num_str) if num_str.isdigit() else NUMBER_WORDS.get(num_str, 0)
            count = 0
            j = idx + 1
            while j < len(lines):
                cur = lines[j].strip()
                if not cur:
                    j += 1
                    continue
                if re.match(r"^(?:\d+[\.\)]|\([a-z0-9]+\)|[-*])\s+", cur):
                    count += 1
                    j += 1
                else:
                    break
            if count > 0 and stated != count:
                defects.append({"code": "COUNT_MISMATCH", "severity": "BLOCK", "line": idx + 1, "message": f"Stated count {stated} != listed items {count}."})

    vague_res = [
        re.compile(r"\bas\s+per\s+law\b", re.IGNORECASE),
        re.compile(r"\bas\s+per\s+prevailing\s+laws\b", re.IGNORECASE),
        re.compile(r"\bunder\s+relevant\s+provisions\b", re.IGNORECASE),
        re.compile(r"\bas\s+per\s+rbi\s+(?:guidelines|rules)\b", re.IGNORECASE),
    ]
    for idx, line in enumerate(lines, 1):
        for vp in vague_res:
            if vp.search(line) and not any(k in line for k in ("No.", "Act", "Circular", "Section", "Clause", "Regulation")):
                defects.append({"code": "VAGUE_CITATION", "severity": "BLOCK", "line": idx, "message": "Vague legal attribution without circular/section number."})

    ceiling_re = re.compile(r"\b(?:entitled\s+to|debt\s+of|due\s+as\s+a\s+right)\s+(?:Rs\.?|INR)?\s*30[,0-9\s]*(?:lakh)?\b", re.IGNORECASE)
    for idx, line in enumerate(lines, 1):
        if ceiling_re.search(line) and "ombudsman" in text.lower():
            defects.append({"code": "CEILING_AS_ENTITLEMENT", "severity": "BLOCK", "line": idx, "message": "Discretionary Ombudsman ceiling pleaded as automatic debt."})

    footer_start = max(0, int(len(lines) * 0.8))
    for idx in range(footer_start, len(lines)):
        line = lines[idx]
        if "xxxx" in line.lower() or "****" in line:
            continue
        if PAN_RE.search(line):
            defects.append({"code": "FOOTER_PII", "severity": "BLOCK", "line": idx + 1, "message": "Unmasked PAN detected in footer."})
        if AADHAAR_RE.search(line):
            defects.append({"code": "FOOTER_PII", "severity": "BLOCK", "line": idx + 1, "message": "Unmasked Aadhaar detected in footer."})
        if ACCOUNT_RE.search(line) and not any(w in line.lower() for w in ("cms", "n20", "sha", "sr ", "utr", "case", "complaint", "thread")):
            defects.append({"code": "FOOTER_PII", "severity": "REVIEW", "line": idx + 1, "message": "Long numeric identifier (11-18 digits) in footer; mask account/phone numbers."})

    if any(d["severity"] == "BLOCK" for d in defects):
        verdict = "BLOCK"
    elif any(d["severity"] == "REVIEW" for d in defects):
        verdict = "BLOCK" if strict else "REVIEW"
    else:
        verdict = "PASS"
    return verdict, defects


def audit_pdf_file(pdf_path: Path, portal_text: str | None = None, max_bytes: int = 950000, enforce_stem: bool = True) -> tuple[str, list[dict], dict]:
    defects: list[dict] = []
    if not pdf_path.exists():
        return "BLOCK", [{"code": "PDF_NOT_FOUND", "severity": "BLOCK", "message": f"Missing PDF: {pdf_path}"}], {}

    size_bytes = pdf_path.stat().st_size
    if size_bytes > max_bytes:
        defects.append({"code": "PDF_OVER_BUDGET", "severity": "BLOCK", "message": f"PDF size {size_bytes} exceeds budget {max_bytes} bytes."})

    if enforce_stem and not re.match(r"^[A-Z0-9]{1,12}$", pdf_path.stem):
        defects.append({
            "code": "FILENAME_RULE",
            "severity": "REVIEW",
            "message": f"Filename stem '{pdf_path.stem}' should be <=12 uppercase alphanumeric characters for rtionline.gov.in.",
        })

    header = pdf_path.read_bytes()[:16]
    if not header.startswith(b"%PDF-"):
        defects.append({"code": "INVALID_PDF_HEADER", "severity": "BLOCK", "message": "File lacks %PDF- magic header."})

    pages = 0
    total_chars = 0
    if pypdf is not None:
        reader = pypdf.PdfReader(str(pdf_path))
        pages = len(reader.pages)
        all_txt = []
        for idx, pg in enumerate(reader.pages, 1):
            t = pg.extract_text() or ""
            total_chars += len(t.strip())
            all_txt.append(t)
            if len(t.strip()) == 0 and len(getattr(pg, "images", [])) == 0:
                defects.append({"code": "BLANK_PAGE", "severity": "BLOCK", "message": f"Page {idx} is blank (0 text, 0 images)."})
        if pages > 0 and len((all_txt[0] or "").strip()) < 200:
            defects.append({"code": "LOW_SELECTABLE_TEXT", "severity": "BLOCK", "message": "Page 1 lacks selectable vector text."})

        joined_norm = re.sub(r"\s+", " ", " ".join(all_txt))
        if portal_text:
            portal_norm = re.sub(r"\s+", " ", portal_text.strip())
            if portal_norm[:120] not in joined_norm or portal_norm[-80:] not in joined_norm:
                defects.append({"code": "PORTAL_PDF_PARITY_MISMATCH", "severity": "BLOCK", "message": "Verbatim portal text does not match Section 1 inside PDF."})
        for phrase in LEAKAGE_PHRASES:
            if phrase in joined_norm.lower():
                defects.append({"code": "PDF_PROMPT_LEAKAGE", "severity": "BLOCK", "message": f"Banned phrase '{phrase}' found inside PDF text."})

    verdict = "BLOCK" if any(d["severity"] == "BLOCK" for d in defects) else ("REVIEW" if defects else "PASS")
    return verdict, defects, {"bytes": size_bytes, "pages": pages, "selectable_chars": total_chars}


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit Initial RTI / First Appeal text, draft, and PDF.")
    parser.add_argument("--portal-text", help="Path to portal submission text file (2,750-2,980 chars)")
    parser.add_argument("--draft-text", help="Path to markdown/HTML draft or companion email")
    parser.add_argument("--pdf", help="Path to compiled RTI/Appeal PDF (< 950,000 bytes)")
    parser.add_argument("--min-chars", type=int, default=2750)
    parser.add_argument("--max-chars", type=int, default=2980)
    parser.add_argument("--max-bytes", type=int, default=950000)
    parser.add_argument("--allow-custom-filename", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    all_defects: list[dict] = []
    meta: dict = {}
    portal_str = None

    if args.portal_text:
        p_path = Path(args.portal_text)
        portal_str = p_path.read_text(encoding="utf-8")
        _, d_list, stats = audit_portal_text(portal_str, args.min_chars, args.max_chars)
        all_defects.extend(d_list)
        meta["portal"] = stats

    if args.draft_text:
        d_txt = Path(args.draft_text).read_text(encoding="utf-8")
        _, d_list = audit_draft_text(d_txt, strict=args.strict)
        all_defects.extend(d_list)

    if args.pdf:
        _, d_list, pdf_stats = audit_pdf_file(
            Path(args.pdf),
            portal_text=portal_str,
            max_bytes=args.max_bytes,
            enforce_stem=not args.allow_custom_filename,
        )
        all_defects.extend(d_list)
        meta["pdf"] = pdf_stats

    has_block = any(d["severity"] == "BLOCK" for d in all_defects)
    has_review = any(d["severity"] == "REVIEW" for d in all_defects)
    verdict = "BLOCK" if has_block or (args.strict and has_review) else ("REVIEW" if has_review else "PASS")

    if args.json:
        print(json.dumps({"verdict": verdict, "total_defects": len(all_defects), "defects": all_defects, "meta": meta}, indent=2))
    else:
        print(f"VERDICT: {verdict} | DEFECTS: {len(all_defects)}")
        for d in all_defects:
            print(f"  [{d['severity']}] {d['code']}: {d['message']}")

    sys.exit(1 if verdict == "BLOCK" else (2 if verdict == "REVIEW" else 0))


if __name__ == "__main__":
    main()
