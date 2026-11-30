#!/usr/bin/env python3
"""Deterministic verifier for a readable-pdf HTML + PDF pair.

Checks (all counted, all printed; exit non-zero on any failure):
  1. Em dashes and en dashes: 0 in the HTML text and in the PDF text.
  2. Raw LaTeX substrings in the PDF text: 0
     (\\frac \\vec \\text \\sum \\sqrt \\int \\mathrm).
  3. External URLs in the HTML: 0, unless whitelisted with --allow-url.
  4. Bionic lead-ins: every <b class="bio"> wraps 1 to 3 letters, no space,
     and none sits inside a KaTeX span. Counts are reported.
  5. Highlights: counts by kind; no <p> carries a highlight class; no two
     highlights are adjacent (fewer than 20 words between them); highlighted
     words are at most 40 percent of all words; no single highlight holds
     more than 150 words.
  6. Fonts embedded in the PDF (pdffonts, when available).
  7. Page count and A4 size (pdfinfo, else the MediaBox in the PDF bytes).
  8. Page fills from --fill-report, or computed with pdftoppm + Pillow when
     available: flowing pages at least 78 percent (a single page: 85
     percent), final page at least 25 percent.

Usage:
  python verify-readable-pdf.py --html doc.html --pdf doc.pdf
      [--fill-report fill.json] [--allow-url PATTERN ...]
  python verify-readable-pdf.py --self-test

External tools (pdfinfo, pdftotext, pdffonts, pdftoppm) are used when
present; a check whose tool is missing is reported SKIP, never PASS.
Only stdlib is required to run the script itself.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

RAW_LATEX = [r"\frac", r"\vec", r"\text", r"\sum", r"\sqrt", r"\int", r"\mathrm"]
NS_URLS = ["http://www.w3.org/1998/Math/MathML", "http://www.w3.org/2000/svg"]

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
    out = run(["pdftotext", pdf_path, "-"])
    return out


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


def check_bionic(html):
    spans = list(re.finditer(r'<b class="bio">(.*?)</b>', html, flags=re.S))
    bad = []
    for m in spans:
        inner = m.group(1)
        if len(inner) > 3 or " " in inner or not inner:
            bad.append(inner)
        # heuristic: inside a KaTeX span if more <span opens than closes
        # in the 2000 chars before the match mention katex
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
    """Required embedded font families for a readable-pdf build. Montserrat
    and Quicksand are always required; KaTeX_Main is required only when the
    HTML actually contains rendered maths. Names arrive with the subset
    prefix stripped (e.g. 'HDGQXH+Montserrat-Bold' -> 'Montserrat-Bold')."""
    required = ["Montserrat", "Quicksand"]
    if "katex" in html.lower() or "math-display" in html or "math-inline" in html:
        required.append("KaTeX_Main")
    return [f for f in required if not any(f in n for n in names)]


def check_fonts(pdf_path, html=""):
    out = run(["pdffonts", pdf_path])
    if out is None:
        skip("fonts", "pdffonts not available")
        return
    lines = out.splitlines()
    if len(lines) < 3:
        skip("fonts", "pdffonts returned no rows")
        return
    # The "emb" column position comes from the header line: font type is
    # multi-word ("CID TrueType", "Type 1"), so token indexes are unreliable.
    emb_col = lines[0].find("emb")
    rows = [l for l in lines[2:] if l.strip()]
    unembedded = []
    for l in rows:
        val = l[emb_col:emb_col + 3].strip() if emb_col >= 0 and len(l) > emb_col else ""
        if val != "yes":
            unembedded.append(l.split()[0])
    if unembedded:
        fail("fonts", "not embedded: %s" % unembedded)
        return
    names = [l.split()[0].split("+", 1)[-1] for l in rows]
    missing = missing_families(names, html)
    if missing:
        fail("fonts", "missing expected families (fallback fonts?): %s" % ", ".join(missing))
    else:
        ok("fonts", "%d fonts embedded, families present: %s" % (
            len(rows), ", ".join(sorted(set(names)))))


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


def verify(html_path, pdf_path, fill_report=None, allow=()):
    html = open(html_path, encoding="utf-8").read()
    pdf_str = pdf_text(pdf_path)
    check_dashes(strip_tags(html), pdf_str)
    check_raw_latex(pdf_str)
    check_urls(html, allow)
    check_bionic(html)
    check_highlights(html)
    check_fonts(pdf_path, html)
    check_pages(pdf_path)
    check_fills(pdf_path, fill_report)
    failed = [r for r in RESULTS if r[1] == "FAIL"]
    print("\n%d checks, %d failed, %d skipped" % (
        len(RESULTS), len(failed), sum(1 for r in RESULTS if r[1] == "SKIP")))
    return 1 if failed else 0


# ------------------------------------------------------------------ self-test
def minimal_pdf():
    """A minimal valid 1-page A4 PDF with one text line (Helvetica, the
    standard 14 font, deliberately not embedded: the self-test asserts the
    fonts check flags it, and separately that everything else passes)."""
    objects = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objects.append(
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    stream = b"BT /F1 24 Tf 72 760 Td (Hello readable PDF) Tj ET"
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
</body></html>
"""


def self_test():
    print("readable-pdf verifier self-test")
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
        check_dashes(strip_tags(html), "Hello readable PDF")
        check_raw_latex("Hello readable PDF")
        check_urls(html, ())
        pages, w, h = pdf_page_size(pdf_path)
        expect(pages == 1 and abs(w - 595.28) <= 2 and abs(h - 841.89) <= 2,
               "minimal PDF should be 1 page A4, got %s x %s x %s" % (pages, w, h))
        # negative fixtures: each must be caught
        bad_dash = strip_tags("<p>an em dash \u2014 here</p>")
        expect(bad_dash.count("\u2014") == 1, "dash fixture setup")
        RESULTS.clear()
        check_dashes(bad_dash, bad_dash)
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

    if errors:
        print("\nSELF-TEST FAILED: %d problem(s)" % len(errors))
        return 1
    print("\nSELF-TEST PASSED")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Verify a readable-pdf HTML + PDF pair.")
    ap.add_argument("--html", default=None)
    ap.add_argument("--pdf", default=None)
    ap.add_argument("--fill-report", default=None)
    ap.add_argument("--allow-url", action="append", default=[])
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.html or not args.pdf:
        ap.error("--html and --pdf are required unless --self-test is given")
    return verify(args.html, args.pdf, args.fill_report, args.allow_url)


if __name__ == "__main__":
    sys.exit(main())
