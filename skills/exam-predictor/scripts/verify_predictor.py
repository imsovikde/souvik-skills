#!/usr/bin/env python3
"""Deterministic verifier for a predictor HTML + PDF pair.

Checks (all counted, all printed; exit non-zero on any failure):
  1. Page size: A4, page count reported.
  2. Fonts embedded in the PDF (pdffonts, when available) PLUS the
     font-family assertion: Montserrat and Quicksand must be embedded, and
     KaTeX_Main when the HTML contains maths. A fallback-font build fails.
  3. Math rendered: KaTeX spans present, zero unrendered $ delimiters,
     zero unsubstituted @@ placeholders in the HTML.
  4. No raw LaTeX substrings in the PDF text
     (\\frac \\vec \\text \\sum \\sqrt \\int \\mathrm).
  5. No control characters in the HTML or the PDF text.
  6. No tabs in the HTML or the PDF text.
  7. Page fill from --fill-report, or computed with pdftoppm + Pillow:
     flowing pages at least 78 percent (a single page: 85 percent),
     final page at least 25 percent.
  8. Bionic lead-ins: every <b class="bio"> wraps 1 to 3 letters, no
     space, none inside a KaTeX span. Counts are reported.
  9. Highlight density: counts by kind; no <p> carries a highlight
     class; no two highlights adjacent (fewer than 20 words between
     them); highlighted words at most 40 percent of all words; no
     single highlight holds more than 150 words.
  10. No horizontal overflow: no body word crosses into the right page
      margin (pdftotext -bbox); a clipped ledger Final column fails.
      The footer strip in the bottom margin is excluded by design.
  Hygiene checks (also counted): em/en dashes 0, external URLs 0,
  honest verification statement present verbatim.
  17. Manifest (only when --manifest is given): the manifest uses
      setter_score, its points (seven base signals plus N1) conserve
      to the SETTER score, final_score equals min(100.00, setter_score),
      format_fallback is a bool, the mechanism is SETTER v2 with N1
      frozen at 2.00, and no tab10 reference appears anywhere in it.

Usage:
  python verify_predictor.py --html doc.html --pdf doc.pdf
      [--fill-report fill.json] [--allow-url PATTERN ...]
      [--expect-math] [--honest-statement "..."] [--manifest manifest.json]
  python verify_predictor.py --self-test

External tools (pdfinfo, pdftotext, pdffonts, pdftoppm) are used when
present; a check whose tool is missing is reported SKIP, never PASS.
Only stdlib is required to run the script itself.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

RAW_LATEX = [r"\frac", r"\vec", r"\text", r"\sum", r"\sqrt", r"\int", r"\mathrm"]
NS_URLS = ["http://www.w3.org/1998/Math/MathML", "http://www.w3.org/2000/svg"]

HONEST_STATEMENT = (
    "This is a precedence prediction, not a guarantee. What was verified to 100% is: "
    "100% of blueprint slots covered, 100% of scores recomputed and conserved, "
    "100% of stems checked against sources, 100% of classifications double-checked. "
    "No method can guarantee that all 50 stems will appear verbatim on the private exam paper."
)

RESULTS = []


def record(name, status, detail):
    RESULTS.append((name, status, detail))
    print("[%s] %s: %s" % (status, name, detail))


def fail(name, detail):
    record(name, "FAIL", detail)


def ok(name, detail):
    record(name, "PASS", detail)


def skip(name, detail):
    record(name, "SKIP", detail)


def strip_tags(html):
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def word_count(text):
    return len([w for w in text.split() if w.strip()])


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return r.stdout if r.returncode == 0 else None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


def pdf_text(pdf_path):
    return run(["pdftotext", pdf_path, "-"])


def check_dashes(html_text, pdf_text_str):
    n_html = html_text.count("\u2014") + html_text.count("\u2013")
    if n_html:
        fail("dashes-html", "%d em/en dashes in HTML text" % n_html)
    else:
        ok("dashes-html", "0 em/en dashes")
    if pdf_text_str is None:
        skip("dashes-pdf", "pdftotext not available")
        return
    n_pdf = pdf_text_str.count("\u2014") + pdf_text_str.count("\u2013")
    if n_pdf:
        fail("dashes-pdf", "%d em/en dashes in PDF text" % n_pdf)
    else:
        ok("dashes-pdf", "0 em/en dashes")


def check_raw_latex(pdf_text_str):
    if pdf_text_str is None:
        skip("raw-latex", "pdftotext not available")
        return
    hits = {s: pdf_text_str.count(s) for s in RAW_LATEX if s in pdf_text_str}
    if hits:
        fail("raw-latex", "raw LaTeX in PDF text: %s" % hits)
    else:
        ok("raw-latex", "0 raw LaTeX substrings")


def check_control_chars(html_text, pdf_text_str):
    bad = [c for c in html_text if ord(c) < 32 and c not in ("\n", "\r", "\t")]
    if bad:
        fail("control-chars-html", "%d control characters in HTML" % len(bad))
    else:
        ok("control-chars-html", "0 control characters in HTML")
    if pdf_text_str is None:
        skip("control-chars-pdf", "pdftotext not available")
        return
    bad_pdf = [c for c in pdf_text_str if ord(c) < 32 and c not in ("\n", "\r", "\t", "\f")]
    if bad_pdf:
        fail("control-chars-pdf", "%d control characters in PDF text" % len(bad_pdf))
    else:
        ok("control-chars-pdf", "0 control characters in PDF text")


def check_tabs(html, pdf_text_str):
    if "\t" in html:
        fail("tabs-html", "tab characters in HTML")
    else:
        ok("tabs-html", "0 tabs in HTML")
    if pdf_text_str is None:
        skip("tabs-pdf", "pdftotext not available")
        return
    if "\t" in pdf_text_str:
        fail("tabs-pdf", "tab characters in PDF text")
    else:
        ok("tabs-pdf", "0 tabs in PDF text")


def check_math_rendered(html, expect_math):
    n_katex = len(re.findall(r'class="katex"', html))
    n_display = html.count("math-display")
    n_inline = html.count("math-inline")
    problems = []
    if "$" in re.sub(r"<[^>]+>", "", html):
        problems.append("unrendered $ delimiter remains in HTML text")
    if "@@" in html:
        problems.append("unsubstituted @@ math placeholder remains")
    if expect_math and n_katex == 0:
        problems.append("maths expected but no KaTeX spans found")
    if problems:
        fail("math-rendered", "; ".join(problems))
    else:
        ok("math-rendered", "%d KaTeX spans (%d display, %d inline), 0 leaks"
           % (n_katex, n_display, n_inline))


def check_urls(html, allow):
    cleaned = html
    for ns in NS_URLS:
        cleaned = cleaned.replace(ns, "")
    found = re.findall(r"https?://[^\s\"'<>]+", cleaned)
    found = [u for u in found if not any(re.search(p, u) for p in allow)]
    if found:
        fail("external-urls", "%d external URLs: %s" % (len(found), found[:3]))
    else:
        ok("external-urls", "0 external URLs")


def check_honest_statement(html_text, statement):
    if statement in html_text:
        ok("honest-statement", "honest verification statement present verbatim")
    else:
        fail("honest-statement", "honest verification statement missing or altered")


def check_bionic(html):
    spans = list(re.finditer(r'<b class="bio">(.*?)</b>', html, flags=re.S))
    bad = []
    for m in spans:
        inner = m.group(1)
        if len(inner) > 3 or " " in inner or not inner:
            bad.append(inner)
        window = html[max(0, m.start() - 2000):m.start()]
        opens = len(re.findall(r"<span[^>]*class=\"katex", window))
        closes = window.count("</span>")
        if opens > closes and "katex" in window[window.rfind("<span"):]:
            bad.append(inner + " (inside KaTeX)")
    if bad:
        fail("bionic", "%d bad lead-ins: %s" % (len(bad), bad[:5]))
    else:
        ok("bionic", "%d lead-ins, all 1-3 letters, none inside maths" % len(spans))
    return len(spans)


def highlight_elements(html):
    """Yield (start, end, kind, inner_text) for each .hl / .hl-warn element."""
    out = []
    for m in re.finditer(r'<(div|tr)[^>]*class="([^"]*\bhl(?:-warn)?\b[^"]*)"[^>]*>', html):
        tag, cls = m.group(1), m.group(2)
        kind = "hl-warn" if "hl-warn" in cls else "hl"
        close = "</%s>" % tag
        end = html.find(close, m.end())
        if end == -1:
            continue
        inner = html[m.end():end]
        out.append((m.start(), end + len(close), kind, strip_tags(inner)))
    return out


def check_highlights(html):
    elems = highlight_elements(html)
    n_hl = sum(1 for e in elems if e[2] == "hl")
    n_warn = sum(1 for e in elems if e[2] == "hl-warn")
    if re.search(r'<p[^>]*class="[^"]*\bhl(?:-warn)?\b', html):
        fail("highlight-paragraph", "a <p> element carries a highlight class")
        return
    total_words = word_count(strip_tags(html))
    hl_words = sum(word_count(e[3]) for e in elems)
    problems = []
    for i in range(len(elems) - 1):
        between = strip_tags(html[elems[i][1]:elems[i + 1][0]])
        if word_count(between) < 20:
            problems.append("highlights %d and %d are %d words apart" % (
                i + 1, i + 2, word_count(between)))
    for i, e in enumerate(elems):
        if word_count(e[3]) > 150:
            problems.append("highlight %d holds %d words (cap 150)" % (i + 1, word_count(e[3])))
    if total_words and hl_words / total_words > 0.40:
        problems.append("highlighted words are %.1f%% of all words (cap 40%%)" % (
            100.0 * hl_words / total_words))
    if problems:
        fail("highlights", "; ".join(problems))
    else:
        ok("highlights", "%d hl + %d hl-warn, %d/%d words highlighted (%.1f%%), none adjacent" % (
            n_hl, n_warn, hl_words, total_words,
            100.0 * hl_words / total_words if total_words else 0.0))
    return n_hl, n_warn


def missing_families(names, html):
    """Required embedded font families for a predictor build. Montserrat
    and Quicksand are always required; KaTeX_Main is required only when
    the HTML actually contains rendered maths. Names arrive with the
    subset prefix stripped (e.g. 'HDGQXH+Montserrat-Bold' ->
    'Montserrat-Bold'). A fallback-font build (no Montserrat, no
    Quicksand) is flagged here and fails the fonts check."""
    required = ["Montserrat", "Quicksand"]
    if "katex" in html.lower() or "math-display" in html or "math-inline" in html:
        required.append("KaTeX_Main")
    return [f for f in required if not any(f in n for n in names)]


def evaluate_pdffonts_output(out, html=""):
    lines = out.splitlines()
    if len(lines) < 3:
        skip("fonts", "pdffonts returned no rows")
        return "SKIP"
    emb_col = lines[0].find("emb")
    rows = [l for l in lines[2:] if l.strip()]
    unembedded = []
    for l in rows:
        val = l[emb_col:emb_col + 3].strip() if emb_col >= 0 and len(l) > emb_col else ""
        if val != "yes":
            unembedded.append(l.split()[0])
    if unembedded:
        fail("fonts", "not embedded: %s" % unembedded)
        return "FAIL"
    names = [l.split()[0].split("+", 1)[-1] for l in rows]
    missing = missing_families(names, html)
    if missing:
        fail("fonts", "missing expected families (fallback fonts?): %s" % ", ".join(missing))
        return "FAIL"
    ok("fonts", "%d fonts embedded, families present: %s" % (
        len(rows), ", ".join(sorted(set(names)))))
    return "PASS"


def check_fonts(pdf_path, html=""):
    out = run(["pdffonts", pdf_path])
    if out is None:
        skip("fonts", "pdffonts not available")
        return "SKIP"
    return evaluate_pdffonts_output(out, html)


def pdf_page_size(pdf_path):
    out = run(["pdfinfo", pdf_path])
    if out:
        m = re.search(r"Pages:\s+(\d+)", out)
        s = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", out)
        if m and s:
            return int(m.group(1)), float(s.group(1)), float(s.group(2))
    data = open(pdf_path, "rb").read()
    m = re.search(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]", data)
    count = len(re.findall(rb"/Type\s*/Page[^s]", data))
    if m:
        return max(count, 1), float(m.group(3)) - float(m.group(1)), float(m.group(4)) - float(m.group(2))
    return None, None, None


def check_pages(pdf_path):
    pages, w, h = pdf_page_size(pdf_path)
    if pages is None:
        fail("pages", "could not read page count")
        return
    if w is not None and not (abs(w - 595.28) <= 2 and abs(h - 841.89) <= 2):
        fail("pages", "%d pages, size %.2f x %.2f pt, not A4" % (pages, w, h))
    else:
        ok("pages", "%d pages, A4 (%.2f x %.2f pt)" % (pages, w or 0, h or 0))
    return pages


def measure_fills(pdf_path):
    try:
        from PIL import Image
        import glob as _glob
    except ImportError:
        return None
    out = run(["pdfinfo", pdf_path])
    if out is None:
        return None
    m = re.search(r"Pages:\s+(\d+)", out)
    if not m:
        return None
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(["pdftoppm", "-png", "-r", "150", pdf_path,
                            os.path.join(d, "page")], capture_output=True)
        if r.returncode != 0:
            return None
        fills = []
        for f in sorted(_glob.glob(os.path.join(d, "page-*.png"))):
            im = Image.open(f).convert("L")
            w, h = im.size
            top = int(h * 25 / 297)
            bot = int(h * 272 / 297)
            px = im.crop((0, top, w, bot)).load()
            first = last = None
            step = 4
            for y in range(0, bot - top, step):
                if any(px[x, y] < 200 for x in range(0, w, step)):
                    if first is None:
                        first = y
                    last = y
            fills.append(0.0 if first is None else (last - first) / (bot - top))
        return fills


def check_fills(pdf_path, fill_report):
    fills = None
    if fill_report:
        try:
            data = json.load(open(fill_report, encoding="utf-8"))
            fills = data.get("fills")
        except (OSError, ValueError) as e:
            fail("page-fill", "cannot read fill report: %s" % e)
            return
    if fills is None:
        fills = measure_fills(pdf_path)
    if not fills:
        skip("page-fill", "no fill report and pdftoppm/Pillow unavailable")
        return
    flowing = fills[:-1] if len(fills) > 1 else fills
    threshold = 0.85 if len(fills) == 1 else 0.78
    bad_flow = [i + 1 for i, f in enumerate(flowing) if f < threshold]
    bad_final = fills[-1] < 0.25
    if bad_flow or bad_final:
        fail("page-fill", "flowing pages failing: %s; final %.1f%%" % (
            bad_flow, fills[-1] * 100))
    else:
        ok("page-fill", "%d pages, flowing %.1f-%.1f%%, final %.1f%%" % (
            len(fills), min(flowing) * 100, max(flowing) * 100, fills[-1] * 100))



def evaluate_bbox_output(out):
    worst = None  # (excess, xMax, limit, word)
    for m in re.finditer(
            r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', out, re.S):
        w = float(m.group(1))
        h = float(m.group(2))
        limit = w - 44.0
        words = re.findall(
            r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" '
            r'yMax="([\d.]+)">([^<]*)</word>', m.group(3))
        for _x0, _y0, x1, y1, text in words:
            if float(y1) >= h - 50:
                continue  # footer strip, in the bottom margin by design
            excess = float(x1) - limit
            if worst is None or excess > worst[0]:
                worst = (excess, float(x1), limit, text)
    if worst is None:
        skip("no-overflow", "no body words found")
        return "SKIP"
    excess, xmax, limit, text = worst
    if excess > 0:
        fail("no-overflow", "word %r reaches xMax %.1f pt, %.1f pt past "
             "the %.1f pt content edge" % (text, xmax, excess, limit))
        return "FAIL"
    ok("no-overflow", "max body word xMax %.1f pt, inside the %.1f pt "
       "content edge" % (xmax, limit))
    return "PASS"


def check_no_overflow(pdf_path):
    """No body word may cross into the right page margin. The content
    box ends at page width minus the 17 mm right margin (48.19 pt);
    the check allows 4 pt of tolerance. Words in the bottom 50 pt
    strip are the footer, which lives in the margin by design, and
    are excluded. Catches a ledger table that is too wide: on 30 Nov
    2026 the maths ledger reached xMax 597.5 pt on a 595.28 pt page,
    clipping the Final column, while every other page stayed under
    551.3 pt."""
    out = run(["pdftotext", "-bbox", pdf_path, "-"])
    if out is None:
        skip("no-overflow", "pdftotext not available")
        return "SKIP"
    return evaluate_bbox_output(out)


def check_manifest_setter(manifest_path):
    """The manifest must use setter_score and contain no tab10
    reference anywhere. Every record must carry setter_score with a
    points breakdown of the seven base signals plus N1 that sums to
    it, final_score equal to min(100.00, setter_score), and a boolean
    format_fallback; the manifest mechanism must be SETTER v2 with
    the frozen N1 weight of 2.00. Returns True on PASS, False on
    FAIL."""
    try:
        raw = open(manifest_path, encoding="utf-8").read()
        manifest = json.loads(raw)
    except (OSError, ValueError) as e:
        fail("manifest-setter", "cannot read manifest: %s" % e)
        return False
    problems = []
    if "tab10" in raw.lower():
        problems.append("manifest contains a tab10 reference")
    meta = manifest.get("meta", {})
    if meta.get("mechanism") != "SETTER":
        problems.append("manifest mechanism is not SETTER")
    if meta.get("mechanism_version") != "v2":
        problems.append("manifest mechanism_version is not v2")
    frozen = dict(meta.get("frozen_signals", []))
    if frozen != {"N1": 2.0}:
        problems.append("manifest frozen signals are not {N1: 2.0}")
    weights = dict(meta.get("weights", []))
    if weights and abs(sum(weights.values()) - 100.0) > 1e-9:
        problems.append("manifest weights do not sum to 100.00")
    records = manifest.get("records", [])
    if not records:
        problems.append("manifest holds no records")
    for r in records:
        if "tab10_score" in r:
            problems.append("rank %s carries tab10_score" % r.get("precedence_rank"))
        if "setter_score" not in r:
            problems.append("rank %s has no setter_score" % r.get("precedence_rank"))
            continue
        pts = r.get("points_breakdown", {})
        if set(pts) != {"S1", "S2", "S3", "S4", "S5", "S6", "S7", "N1"}:
            problems.append("rank %s points are not the seven SETTER signals plus N1"
                            % r.get("precedence_rank"))
        elif abs(round(sum(pts.values()), 2) - r["setter_score"]) > 1e-6:
            problems.append("rank %s points sum %s != setter_score %s"
                            % (r.get("precedence_rank"),
                               round(sum(pts.values()), 2), r["setter_score"]))
        if "N1" not in r.get("s_values", {}):
            problems.append("rank %s has no N1 value" % r.get("precedence_rank"))
        if not isinstance(r.get("format_fallback"), bool):
            problems.append("rank %s format_fallback is not a bool"
                            % r.get("precedence_rank"))
        if "final_score" in r:
            expect_final = round(min(100.0, r["setter_score"]), 2)
            if abs(r["final_score"] - expect_final) > 1e-6:
                problems.append("rank %s final %s != min(100, setter) %s"
                                % (r.get("precedence_rank"), r["final_score"],
                                   expect_final))
    if problems:
        fail("manifest-setter", "; ".join(problems[:5]))
        return False
    ok("manifest-setter", "%d records, setter_score conserved, N1 frozen at 2.00, "
       "0 tab10 references" % len(records))
    return True


def verify(html_path, pdf_path, fill_report=None, allow=(), expect_math=False,
           honest_statement=HONEST_STATEMENT, manifest_path=None):
    html = open(html_path, encoding="utf-8").read()
    html_text = strip_tags(html)
    pdf_str = pdf_text(pdf_path)
    check_dashes(html_text, pdf_str)
    check_raw_latex(pdf_str)
    check_control_chars(html_text, pdf_str)
    check_tabs(html, pdf_str)
    check_math_rendered(html, expect_math)
    check_urls(html, allow)
    check_honest_statement(html_text, honest_statement)
    check_bionic(html)
    check_highlights(html)
    check_fonts(pdf_path, html)
    check_pages(pdf_path)
    check_no_overflow(pdf_path)
    check_fills(pdf_path, fill_report)
    if manifest_path:
        check_manifest_setter(manifest_path)
    failed = [r for r in RESULTS if r[1] == "FAIL"]
    print("\n%d checks, %d failed, %d skipped" % (
        len(RESULTS), len(failed), sum(1 for r in RESULTS if r[1] == "SKIP")))
    return 1 if failed else 0

# ------------------------------------------------------------------ self-test
def minimal_pdf(x=72):
    """A minimal valid 1-page A4 PDF with one text line (Helvetica, the
    standard 14 font, deliberately not embedded: the self-test asserts
    the fonts check flags it, and separately that everything else
    passes)."""
    objects = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objects.append(
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    stream = ("BT /F1 24 Tf %d 760 Td (Hello predictor PDF) Tj ET" % x).encode()
    objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i, obj)
    xref = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, xref)
    return bytes(out)


GOOD_HTML = """<!DOCTYPE html><html><head><style>
.hl { background: #E6F2F5; } .hl-warn { background: #FDF0E6; }
b.bio { font-weight: 700; }
</style></head><body>
<h2>1. <b class="bio">The</b> big idea</h2>
<p>This is a plain paragraph about the score out of one hundred, written in
simple words so anyone can follow it without a technical background.</p>
<div class="math-display hl"><span class="katex">x = 1</span></div>
<p>Another paragraph follows the equation, adding more plain explanation in
short sentences, one idea at a time, so the reader never feels lost.</p>
<div class="hl callout"><p><strong>Key result:</strong> the total is 86.49.</p></div>
<p>A third paragraph keeps the document readable and gives the callout room
to breathe, with enough ordinary words between the highlighted blocks.</p>
<div class="hl-warn callout"><p><strong>Caution:</strong> do not trust a single source.</p></div>
<p>A final paragraph closes the fixture with plain words and no surprises.</p>
<p>""" + HONEST_STATEMENT + """</p>
</body></html>
"""


def self_test():
    print("predictor verifier self-test")
    errors = []

    def expect(cond, msg):
        if not cond:
            errors.append(msg)
            print("  SELF-TEST FAIL: " + msg)

    with tempfile.TemporaryDirectory() as d:
        html_path = os.path.join(d, "fixture.html")
        pdf_path = os.path.join(d, "fixture.pdf")
        open(html_path, "w", encoding="utf-8").write(GOOD_HTML)
        open(pdf_path, "wb").write(minimal_pdf())

        html = GOOD_HTML
        expect(check_bionic(html) == 1, "expected 1 Bionic lead-in in fixture")
        n_hl, n_warn = check_highlights(html)
        expect((n_hl, n_warn) == (2, 1), "expected 2 hl + 1 hl-warn in fixture")
        check_dashes(strip_tags(html), "Hello predictor PDF")
        check_raw_latex("Hello predictor PDF")
        check_urls(html, ())
        check_math_rendered(html, expect_math=True)
        check_honest_statement(strip_tags(html), HONEST_STATEMENT)
        check_control_chars(strip_tags(html), "Hello predictor PDF")
        check_tabs(html, "Hello predictor PDF")
        pages, w, h = pdf_page_size(pdf_path)
        expect(pages == 1 and abs(w - 595.28) <= 2 and abs(h - 841.89) <= 2,
               "minimal PDF should be 1 page A4, got %s x %s x %s" % (pages, w, h))
        # negative fixtures: each must be caught
        RESULTS.clear()
        check_dashes(strip_tags("<p>an em dash \u2014 here</p>"), "an em dash \u2014 here")
        expect(any(r[1] == "FAIL" for r in RESULTS), "dash check must fail on an em dash")
        RESULTS.clear()
        check_raw_latex("some text \\frac{1}{2} here")
        expect(any(r[1] == "FAIL" for r in RESULTS), "raw-LaTeX check must fail on \\frac")
        RESULTS.clear()
        check_bionic('<b class="bio">Read</b>able text')
        expect(any(r[1] == "FAIL" for r in RESULTS), "Bionic check must fail on a 4-letter lead-in")
        RESULTS.clear()
        check_highlights('<p class="hl">a whole paragraph highlighted</p>')
        expect(any(r[1] == "FAIL" for r in RESULTS), "highlight check must fail on a <p> highlight")
        RESULTS.clear()
        check_control_chars("text\x01with control", "clean")
        expect(any(r[1] == "FAIL" for r in RESULTS), "control-char check must fail on \\x01")
        RESULTS.clear()
        check_tabs("text\twith tab", "clean")
        expect(any(r[1] == "FAIL" for r in RESULTS), "tab check must fail on a tab")
        RESULTS.clear()
        check_math_rendered("<p>price $5 and $10</p>", expect_math=False)
        expect(any(r[1] == "FAIL" for r in RESULTS), "math check must fail on unrendered $")
        RESULTS.clear()
        check_honest_statement("some other text", HONEST_STATEMENT)
        expect(any(r[1] == "FAIL" for r in RESULTS), "honest-statement check must fail when absent")
        # font-family rule: a fallback-font build must be caught, a correct
        # build must pass, and KaTeX is required only when maths is present
        expect(missing_families(
            ["Montserrat-Bold", "Quicksand", "Quicksand-Bold"], "") == [],
            "correct document fonts must pass")
        expect(missing_families(
            ["Noto-Sans", "Liberation-Serif"], "") == ["Montserrat", "Quicksand"],
            "fallback fonts must be flagged as missing Montserrat and Quicksand")
        expect(missing_families(
            ["Montserrat-Bold", "Quicksand"], '<span class="katex">x</span>') == ["KaTeX_Main"],
            "maths without KaTeX_Main must be flagged")
        # fallback-font fixture at the pdffonts parser level (always runs
        # deterministically regardless of Poppler availability)
        pdffonts_header = (
            "name                                 type              encoding         emb sub uni object ID\n"
            "------------------------------------ ----------------- ---------------- --- --- --- ---------\n"
        )
        RESULTS.clear()
        evaluate_pdffonts_output(
            pdffonts_header + "Helvetica                            Type 1            Standard         no  no  no       4  0\n",
            html,
        )
        expect(any(r[1] == "FAIL" and r[0] == "fonts" for r in RESULTS),
               "fonts parser must fail on unembedded Helvetica fixture")
        RESULTS.clear()
        evaluate_pdffonts_output(
            pdffonts_header
            + "AAAAAA+Montserrat-Bold               TrueType          Identity-H       yes yes yes      5  0\n"
            + "BBBBBB+Quicksand-Regular             TrueType          Identity-H       yes yes yes      6  0\n"
            + "CCCCCC+KaTeX_Main-Regular            TrueType          Identity-H       yes yes yes      7  0\n",
            html,
        )
        expect(any(r[1] == "PASS" and r[0] == "fonts" for r in RESULTS),
               "fonts parser must pass on embedded Montserrat+Quicksand+KaTeX_Main")
        RESULTS.clear()
        font_status = check_fonts(pdf_path, html)
        if shutil.which("pdffonts"):
            expect(any(r[1] == "FAIL" and r[0] == "fonts" for r in RESULTS),
                   "fonts check must fail on the fallback-font (Helvetica-only) fixture")
        else:
            expect(font_status == "SKIP", "fonts check must report SKIP when pdffonts is unavailable")
        # manifest fixtures: a SETTER manifest must pass, a manifest
        # carrying a tab10 reference must fail
        good_manifest = {
            "schema": "exam-predictor-manifest/3",
            "meta": {"mechanism": "SETTER", "mechanism_version": "v2",
                     "frozen_signals": [["N1", 2.0]],
                     "weights": [["S1", 30.0], ["S2", 20.0], ["S3", 15.0],
                                 ["S4", 5.0], ["S5", 10.0], ["S6", 10.0],
                                 ["S7", 10.0]]},
            "records": [{"precedence_rank": 1, "setter_score": 50.25,
                         "final_score": 50.25, "format_fallback": False,
                         "s_values": {"S1": 0.5, "S2": 0.5, "S3": 0.5,
                                      "S4": 0.5, "S5": 0.5, "S6": 0.5,
                                      "S7": 0.5, "N1": 0.125},
                         "points_breakdown": {"S1": 15.0, "S2": 10.0, "S3": 7.5,
                                              "S4": 2.5, "S5": 5.0, "S6": 5.0,
                                              "S7": 5.0, "N1": 0.25}}],
        }
        good_path = os.path.join(d, "good_manifest.json")
        open(good_path, "w", encoding="utf-8").write(json.dumps(good_manifest))
        RESULTS.clear()
        expect(check_manifest_setter(good_path) is True,
               "manifest check must pass on a SETTER manifest")
        expect(any(r[1] == "PASS" and r[0] == "manifest-setter" for r in RESULTS),
               "manifest check must record a PASS on a SETTER manifest")
        bad_manifest = json.loads(json.dumps(good_manifest))
        bad_manifest["records"][0]["tab10_score"] = 50.0
        bad_path = os.path.join(d, "bad_manifest.json")
        open(bad_path, "w", encoding="utf-8").write(json.dumps(bad_manifest))
        RESULTS.clear()
        expect(check_manifest_setter(bad_path) is False,
               "manifest check must fail on a manifest carrying tab10_score")
        expect(any(r[1] == "FAIL" and r[0] == "manifest-setter" for r in RESULTS),
               "manifest check must record a FAIL on a tab10 manifest")
        # overflow fixtures: test deterministic bbox parser unconditionally,
        # and subprocess pdftotext check whenever pdftotext is installed.
        RESULTS.clear()
        evaluate_bbox_output(
            '<page width="595.28" height="841.89"><word xMin="510.0" yMin="100.0" xMax="597.5" yMax="112.0">Clipped</word></page>'
        )
        expect(any(r[1] == "FAIL" and r[0] == "no-overflow" for r in RESULTS),
               "overflow parser must fail on a word past the content edge")
        RESULTS.clear()
        evaluate_bbox_output(
            '<page width="595.28" height="841.89"><word xMin="48.0" yMin="100.0" xMax="240.0" yMax="112.0">Normal</word></page>'
        )
        expect(any(r[1] == "PASS" and r[0] == "no-overflow" for r in RESULTS),
               "overflow parser must pass when words stay inside content edge")
        RESULTS.clear()
        open(pdf_path, "wb").write(minimal_pdf(x=520))
        ov_bad = check_no_overflow(pdf_path)
        if shutil.which("pdftotext"):
            expect(any(r[1] == "FAIL" and r[0] == "no-overflow" for r in RESULTS),
                   "overflow check must fail on a word past the content edge")
        else:
            expect(ov_bad == "SKIP", "overflow check must report SKIP when pdftotext is unavailable")
        RESULTS.clear()
        open(pdf_path, "wb").write(minimal_pdf())
        ov_ok = check_no_overflow(pdf_path)
        if shutil.which("pdftotext"):
            expect(any(r[1] == "PASS" and r[0] == "no-overflow" for r in RESULTS),
                   "overflow check must pass on the minimal PDF")
        else:
            expect(ov_ok == "SKIP", "overflow check must report SKIP when pdftotext is unavailable")

    if errors:
        print("\nSELF-TEST FAILED: %d problem(s)" % len(errors))
        return 1
    print("\nSELF-TEST PASSED")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Verify a predictor HTML + PDF pair.")
    ap.add_argument("--html", default=None)
    ap.add_argument("--pdf", default=None)
    ap.add_argument("--fill-report", default=None)
    ap.add_argument("--allow-url", action="append", default=[])
    ap.add_argument("--expect-math", action="store_true")
    ap.add_argument("--honest-statement", default=HONEST_STATEMENT)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.html or not args.pdf:
        ap.error("--html and --pdf are required unless --self-test is given")
    return verify(args.html, args.pdf, args.fill_report, args.allow_url,
                  args.expect_math, args.honest_statement, args.manifest)


if __name__ == "__main__":
    sys.exit(main())
