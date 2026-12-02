#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline local execution; zero network calls.
"""
Deterministic Verification Gate for Universal Initial RTIs & First Appeals (rti-filer).
Validates rtionline.gov.in character bounds & um_citizen.pdf ASCII whitelist,
State/Postal flexibility, interrogative/grievance traps, Second Brain non-duplication,
zero prompt leakage, zero AI-slop, and <1 MB selectable vector PDF integrity.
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

# Verified from https://rtionline.gov.in/viewPDF.php?file=um_citizen.pdf (p. 8 & p. 16)
RTIO_INITIAL_CHAR_RE = re.compile(r"^[A-Za-z0-9 \n,.\-_()/@:&\\ %]*$")
RTIO_APPEAL_ALLOW_Q_RE = re.compile(r"^[A-Za-z0-9 \n,.\-_()/@:&\\ ?%]*$")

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
    "rtionline.gov.in", "rti.gov.in", "rti.dopt.gov.in", "cic.gov.in",
    "dopt.gov.in", "igod.gov.in", "nhai.gov.in", "morth.nic.in", "cag.gov.in",
    "sansad.in", "www.sebi.gov.in", "sebi.gov.in", "irdai.gov.in", "ncdrc.nic.in",
    "indiankanoon.org", "www.indiankanoon.org", "mail.google.com",
    "sbi.co.in", "www.sbi.co.in", "pnbindia.in", "www.pnbindia.in",
    "bankofbaroda.in", "canarabank.com", "licindia.in",
}

SAFE_ID_PREFIXES = (
    "cms", "n20", "sha", "sr ", "utr", "case", "complaint", "thread",
    "grievance", "ipo", "postal", "consignment", "tracking", "order",
    "tender", "challan", "rti", "pfms", "dd",
)

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

LEAKAGE_PHRASES = [
    "verified fresh", "non-duplicate filing", "non-duplication lock",
    "1:1 mirror", "strictly excluded", "zero disallowed characters",
    "zero new attachments", "passing verification gate", "masked for privacy",
    "without postmaster rejection", "postmaster rejection", "break the neck",
    "smoking gun", "binary fork trap", "7-module", "hostile goldfish",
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
    r"\b(?:please\s+reopen\s+(?:my\s+)?complaint|direct\s+the\s+bank\s+to\s+refund|"
    r"refund\s+my\s+money|resolve\s+my\s+(?:grievance|complaint)|award\s+me\s+damages\s+now)\b",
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
    "{{POSTAL_HEADER_BLOCK}}",
    "{{S2_COL5_TH}}",
    "{{BSA_DEVICE_INFO}}",
    "{{BSA_TIMESTAMP_IST}}",
    "{{APPLICANT_PARENT_CLAUSE}}",
}


def check_non_duplication(text: str, lock_path: Path | None) -> list[dict]:
    if not lock_path or not lock_path.exists():
        return []
    raw = lock_path.read_text(encoding="utf-8").strip()
    prior_items: list[str] = []
    if lock_path.suffix.lower() == ".json":
        data = json.loads(raw)
        if isinstance(data, list):
            prior_items = [str(x).strip() for x in data if str(x).strip()]
        elif isinstance(data, dict):
            prior_items = [str(x).strip() for x in data.get("locked_queries", []) if str(x).strip()]
    else:
        prior_items = [ln.strip("- *").strip() for ln in raw.splitlines() if len(ln.strip()) > 12]

    defects = []
    norm_text = re.sub(r"\s+", " ", text.lower())
    for item in prior_items:
        norm_item = re.sub(r"\s+", " ", item.lower())
        tokens = [w for w in re.findall(r"[a-z0-9]{4,}", norm_item)]
        if not tokens:
            continue
        matched = sum(1 for tok in tokens if tok in norm_text)
        ratio = matched / len(tokens)
        if norm_item in norm_text or (len(tokens) >= 4 and ratio >= 0.85):
            defects.append({
                "code": "DUPLICATE_QUERY_RISK",
                "severity": "BLOCK",
                "message": f"Draft overlaps heavily ({int(ratio * 100)}%) with locked prior query: '{item[:80]}'.",
            })
    return defects


def resolve_char_window(mode: str, min_chars: int | None, max_chars: int | None) -> tuple[int, int]:
    if mode == "rtionline":
        return (2750 if min_chars is None else min_chars, 2980 if max_chars is None else max_chars)
    return (250 if min_chars is None else min_chars, 15000 if max_chars is None else max_chars)


def audit_portal_text(
    text: str,
    mode: str = "rtionline",
    stage: str = "initial",
    allow_question_mark: bool = False,
    min_chars: int | None = None,
    max_chars: int | None = None,
    lock_file: Path | None = None,
) -> tuple[str, list[dict], dict]:
    eff_min, eff_max = resolve_char_window(mode, min_chars, max_chars)
    normalized = text.replace("\r\n", "\n")
    defects: list[dict] = []
    length = len(normalized)

    if mode == "rtionline":
        if length > 3000:
            defects.append({
                "code": "PORTAL_HARD_LIMIT_EXCEEDED",
                "severity": "BLOCK",
                "message": f"Portal text length {length} exceeds rtionline.gov.in hard 3,000-char limit.",
            })
        elif length < eff_min or length > eff_max:
            defects.append({
                "code": "PORTAL_TARGET_WINDOW",
                "severity": "BLOCK",
                "message": f"Portal text length {length} falls outside target window [{eff_min}, {eff_max}].",
            })

        char_re = RTIO_APPEAL_ALLOW_Q_RE if (stage == "first-appeal" and allow_question_mark) else RTIO_INITIAL_CHAR_RE
        disallowed = []
        for line_no, line in enumerate(normalized.split("\n"), 1):
            for col_no, ch in enumerate(line, 1):
                if not char_re.match(ch):
                    disallowed.append({"line": line_no, "col": col_no, "char": ch, "codepoint": f"U+{ord(ch):04X}"})
        if disallowed:
            sample = ", ".join(f"{d['char']}({d['codepoint']})@L{d['line']}:{d['col']}" for d in disallowed[:8])
            defects.append({
                "code": "PORTAL_DISALLOWED_CHARS",
                "severity": "BLOCK",
                "message": f"{len(disallowed)} disallowed character(s) for rtionline.gov.in: {sample}",
            })
    else:
        disallowed = []
        if length < eff_min or length > eff_max:
            defects.append({
                "code": "PORTAL_TARGET_WINDOW",
                "severity": "BLOCK",
                "message": f"Text length {length} falls outside configured mode window [{eff_min}, {eff_max}].",
            })

    for line_no, line in enumerate(normalized.split("\n"), 1):
        stripped = line.strip()
        if EM_DASH in stripped or EN_DASH in stripped:
            defects.append({"code": "BANNED_DASH", "severity": "BLOCK", "line": line_no, "message": "Banned em dash or en dash detected."})
        if ZERO_WIDTH_RE.search(stripped):
            defects.append({"code": "ZERO_WIDTH_UNICODE", "severity": "BLOCK", "line": line_no, "message": "Zero-width Unicode char detected."})
        if stage == "initial" and re.match(r"^(?:\d+\.|\([a-z0-9]+\))\s+", stripped):
            if re.search(r"\b(?:why|whether)\b", stripped, re.IGNORECASE) or re.search(
                r"\bhow\s+(?:did|was|were|is|are|can|could|does|do)\b", stripped, re.IGNORECASE
            ):
                defects.append({
                    "code": "OPINION_WHY_TRAP",
                    "severity": "BLOCK",
                    "line": line_no,
                    "message": "Interrogative opinion phrasing ('why'/'how'/'whether') invites Sec 2(f) rejection in Initial RTI.",
                    "excerpt": stripped[:90],
                })
        if REDRESSAL_TRAP_RE.search(stripped):
            defects.append({
                "code": "REDRESSAL_TRAP",
                "severity": "BLOCK",
                "line": line_no,
                "message": "Grievance-redressal phrasing detected; frame strictly around existing records u/s 2(f).",
                "excerpt": stripped[:90],
            })
        if BANNED_AI_SLOP_RE.search(stripped):
            defects.append({
                "code": "AI_SLOP",
                "severity": "BLOCK",
                "line": line_no,
                "message": "Banned AI-slop term detected in portal copy.",
            })
        if SUPERSEDED_STATUTE_RE.search(stripped):
            defects.append({
                "code": "SUPERSEDED_STATUTE",
                "severity": "BLOCK",
                "line": line_no,
                "message": "Superseded statute cited (replace Evidence Act 65B/IPC/CrPC with BSA 2023/BNS/BNSS).",
            })
        for phrase in LEAKAGE_PHRASES:
            if phrase in stripped.lower():
                defects.append({
                    "code": "PROMPT_LEAKAGE",
                    "severity": "BLOCK",
                    "line": line_no,
                    "message": f"Internal workflow term '{phrase}' leaked into copy.",
                })
        if PAN_RE.search(stripped):
            defects.append({"code": "RAW_PAN", "severity": "BLOCK", "line": line_no, "message": "Unmasked PAN detected in portal copy."})
        if AADHAAR_RE.search(stripped):
            defects.append({"code": "RAW_AADHAAR", "severity": "BLOCK", "line": line_no, "message": "Unmasked Aadhaar number detected in portal copy."})

    if any(ord(q) in {0x2018, 0x2019, 0x201C, 0x201D} for q in normalized):
        defects.append({
            "code": "CURLY_QUOTES",
            "severity": "BLOCK",
            "message": "Curly smart quotes detected; use plain ASCII.",
        })

    defects.extend(check_non_duplication(normalized, lock_file))

    verdict = "BLOCK" if any(d["severity"] == "BLOCK" for d in defects) else ("REVIEW" if defects else "PASS")
    stats = {"char_count": length, "disallowed_count": len(disallowed), "mode": mode, "stage": stage}
    return verdict, defects, stats


def audit_draft_text(text: str, strict: bool = False) -> tuple[str, list[dict]]:
    defects: list[dict] = []
    lines = text.splitlines()

    remaining_ph = [m.group(0) for m in re.finditer(r"\{\{[A-Z0-9_]+\}\}", text) if m.group(0) not in BUILDER_PLACEHOLDERS]
    if remaining_ph:
        defects.append({"code": "UNREPLACED_PLACEHOLDER", "severity": "BLOCK", "message": f"Unreplaced placeholder(s) remaining in draft: {remaining_ph[:5]}"})

    for idx, line in enumerate(lines, 1):
        if ZERO_WIDTH_RE.search(line):
            defects.append({"code": "ZERO_WIDTH_UNICODE", "severity": "BLOCK", "line": idx, "message": "Hidden zero-width character detected."})
        if EM_DASH in line or EN_DASH in line:
            defects.append({"code": "BANNED_DASH", "severity": "BLOCK", "line": idx, "message": "Banned em dash or en dash detected."})
        if any(q in line for q in CURLY_QUOTES):
            defects.append({"code": "CURLY_QUOTE", "severity": "BLOCK", "line": idx, "message": "Curly quotation mark detected."})
        for sec_re in SECRET_REGEXES:
            if sec_re.search(line):
                defects.append({"code": "SECRET_TOKEN", "severity": "BLOCK", "line": idx, "message": "Potential secret token exposed."})
        if SUPERSEDED_STATUTE_RE.search(line):
            defects.append({"code": "SUPERSEDED_STATUTE", "severity": "BLOCK", "line": idx, "message": "Superseded statute cited (use BSA 2023 Sec 63(4) / BNS / BNSS)."})

        low = line.lower()
        for phrase in LEAKAGE_PHRASES:
            if phrase in low:
                defects.append({"code": "PROMPT_LEAKAGE", "severity": "BLOCK", "line": idx, "message": f"Banned phrase '{phrase}' detected."})
        if BANNED_AI_SLOP_RE.search(line):
            defects.append({"code": "AI_SLOP", "severity": "BLOCK", "line": idx, "message": "Banned AI-slop word detected in draft."})
        for s_re in STRUCTURAL_SLOP_RE:
            if s_re.search(line):
                defects.append({"code": "AI_SLOP", "severity": "REVIEW", "line": idx, "message": "AI structural tell matched."})

        if "data:image/" not in low:
            if PAN_RE.search(line):
                defects.append({"code": "RAW_PAN", "severity": "BLOCK", "line": idx, "message": "Unmasked PAN detected in draft."})
            if AADHAAR_RE.search(line):
                defects.append({"code": "RAW_AADHAAR", "severity": "BLOCK", "line": idx, "message": "Unmasked Aadhaar detected in draft."})
            if "xxxx" not in low and "****" not in line:
                if ACCOUNT_RE.search(line) and not any(w in low for w in SAFE_ID_PREFIXES):
                    defects.append({"code": "RAW_NUMERIC_ID", "severity": "REVIEW", "line": idx, "message": "Long numeric identifier (11-18 digits) in draft; mask private bank/phone numbers."})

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
                if not any(suffix in domain for suffix in ("gov.in", "nic.in", "org.in")) and domain not in OFFICIAL_DOMAINS:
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
    ]
    for idx, line in enumerate(lines, 1):
        for vp in vague_res:
            if vp.search(line) and not any(k in line for k in ("No.", "Act", "Circular", "Section", "Clause", "Regulation")):
                defects.append({"code": "VAGUE_CITATION", "severity": "BLOCK", "line": idx, "message": "Vague legal attribution without section or rule citation."})

    if any(d["severity"] == "BLOCK" for d in defects):
        verdict = "BLOCK"
    elif any(d["severity"] == "REVIEW" for d in defects):
        verdict = "BLOCK" if strict else "REVIEW"
    else:
        verdict = "PASS"
    return verdict, defects


def audit_pdf_file(
    pdf_path: Path,
    portal_text: str | None = None,
    max_bytes: int = 950000,
    enforce_stem: bool = True,
) -> tuple[str, list[dict], dict]:
    defects: list[dict] = []
    if not pdf_path.exists():
        return "BLOCK", [{"code": "PDF_NOT_FOUND", "severity": "BLOCK", "message": f"Missing PDF: {pdf_path}"}], {}

    if pypdf is None:
        return "BLOCK", [{"code": "PDF_DEPENDENCY_MISSING", "severity": "BLOCK", "message": "pypdf is required to verify PDF structure and text."}], {}

    size_bytes = pdf_path.stat().st_size
    if size_bytes > max_bytes:
        defects.append({"code": "PDF_OVER_BUDGET", "severity": "BLOCK", "message": f"PDF size {size_bytes} exceeds budget {max_bytes} bytes."})

    if enforce_stem and not re.match(r"^[A-Z0-9]{1,12}$", pdf_path.stem):
        defects.append({
            "code": "FILENAME_RULE",
            "severity": "REVIEW",
            "message": f"Filename stem '{pdf_path.stem}' should be <=12 uppercase alphanumeric chars without spaces.",
        })

    if not pdf_path.read_bytes()[:16].startswith(b"%PDF-"):
        defects.append({"code": "INVALID_PDF_HEADER", "severity": "BLOCK", "message": "File lacks %PDF- magic header."})

    reader = pypdf.PdfReader(str(pdf_path))
    if reader.is_encrypted:
        defects.append({"code": "PDF_ENCRYPTED", "severity": "BLOCK", "message": "PDF must not be encrypted or password-protected."})
    pages = len(reader.pages)
    all_txt = []
    total_chars = 0
    for idx, pg in enumerate(reader.pages, 1):
        t = pg.extract_text() or ""
        total_chars += len(t.strip())
        all_txt.append(t)
        if len(t.strip()) == 0 and len(getattr(pg, "images", [])) == 0:
            defects.append({"code": "BLANK_PAGE", "severity": "BLOCK", "message": f"Page {idx} is blank (0 text, 0 images)."})
    if pages > 0 and len((all_txt[0] or "").strip()) < 200:
        defects.append({"code": "LOW_SELECTABLE_TEXT", "severity": "BLOCK", "message": "Page 1 lacks selectable vector text."})

    joined_raw = " ".join(all_txt)
    joined_norm = re.sub(r"\s+", " ", joined_raw)
    joined_alnum = re.sub(r"\s+", "", re.sub(r"[^A-Za-z0-9]", "", joined_raw)).lower()

    if portal_text:
        p_alnum = re.sub(r"\s+", "", re.sub(r"[^A-Za-z0-9]", "", portal_text)).lower()
        anchors = [p_alnum[:55], p_alnum[len(p_alnum) // 2 : len(p_alnum) // 2 + 55], p_alnum[-50:]]
        if not all(a in joined_alnum for a in anchors if a):
            defects.append({"code": "PORTAL_PDF_PARITY_MISMATCH", "severity": "BLOCK", "message": "Verbatim portal text does not match Section 1 inside PDF."})

    if EM_DASH in joined_raw or EN_DASH in joined_raw or any(q in joined_raw for q in CURLY_QUOTES) or ZERO_WIDTH_RE.search(joined_raw):
        defects.append({"code": "PDF_TYPOGRAPHY_DEFECT", "severity": "BLOCK", "message": "Em/en dash, curly quotes, or zero-width chars found inside PDF text."})
    if re.search(r"\{\{[A-Z0-9_]+\}\}", joined_raw):
        defects.append({"code": "PDF_UNREPLACED_PLACEHOLDER", "severity": "BLOCK", "message": "Unreplaced template placeholder found inside PDF."})
    if SUPERSEDED_STATUTE_RE.search(joined_norm):
        defects.append({"code": "PDF_SUPERSEDED_STATUTE", "severity": "BLOCK", "message": "Superseded statute cited inside PDF."})
    for phrase in LEAKAGE_PHRASES:
        if phrase in joined_norm.lower():
            defects.append({"code": "PDF_PROMPT_LEAKAGE", "severity": "BLOCK", "message": f"Banned phrase '{phrase}' found inside PDF text."})
    if BANNED_AI_SLOP_RE.search(joined_norm):
        defects.append({"code": "PDF_AI_SLOP", "severity": "BLOCK", "message": "Banned AI-slop word found inside PDF text."})

    verdict = "BLOCK" if any(d["severity"] == "BLOCK" for d in defects) else ("REVIEW" if defects else "PASS")
    return verdict, defects, {"bytes": size_bytes, "pages": pages, "selectable_chars": total_chars}


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit Initial RTI / First Appeal text, draft, and PDF.")
    parser.add_argument("--portal-text", help="Path to portal submission text file")
    parser.add_argument("--draft-text", help="Path to HTML/Markdown draft or companion letter")
    parser.add_argument("--pdf", help="Path to compiled RTI/Appeal PDF (< 950,000 bytes)")
    parser.add_argument("--mode", choices=["rtionline", "state", "postal"], default="rtionline")
    parser.add_argument("--stage", choices=["initial", "first-appeal"], default="initial")
    parser.add_argument("--allow-question-mark", action="store_true")
    parser.add_argument("--non-duplication-lock", help="Optional path to locked prior RTI queries (.json or .txt)")
    parser.add_argument("--min-chars", type=int, default=None)
    parser.add_argument("--max-chars", type=int, default=None)
    parser.add_argument("--max-bytes", type=int, default=950000)
    parser.add_argument("--allow-custom-filename", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if not any([args.portal_text, args.draft_text, args.pdf]):
        print("Error: Provide at least one of --portal-text, --draft-text, or --pdf.", file=sys.stderr)
        sys.exit(2)

    all_defects: list[dict] = []
    meta: dict = {}
    portal_str = None

    if args.portal_text:
        p_path = Path(args.portal_text)
        if not p_path.exists():
            print(f"Error: --portal-text file not found: {p_path}", file=sys.stderr)
            sys.exit(2)
        portal_str = p_path.read_text(encoding="utf-8")
        _, d_list, stats = audit_portal_text(
            portal_str,
            mode=args.mode,
            stage=args.stage,
            allow_question_mark=args.allow_question_mark,
            min_chars=args.min_chars,
            max_chars=args.max_chars,
            lock_file=Path(args.non_duplication_lock) if args.non_duplication_lock else None,
        )
        all_defects.extend(d_list)
        meta["portal"] = stats

    if args.draft_text:
        d_path = Path(args.draft_text)
        if not d_path.exists():
            print(f"Error: --draft-text file not found: {d_path}", file=sys.stderr)
            sys.exit(2)
        d_txt = d_path.read_text(encoding="utf-8")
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
