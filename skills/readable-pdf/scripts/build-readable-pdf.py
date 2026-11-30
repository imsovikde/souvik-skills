r"""Build a readable PDF from Markdown, following the readable-pdf skill.

Pipeline: MD -> dash cleaning -> math extraction -> local KaTeX pre-render
(throwOnError) -> python-markdown (tables) -> Bionic lead-ins + highlight
classes -> HTML from assets/template.html + inlined KaTeX CSS -> WeasyPrint
-> PDF -> page-fill measurement. Zero network fetches. Zero hand-typed
numbers: all figures come from the source Markdown.

Usage:
  python build-readable-pdf.py --input doc.md --out-dir out/ \
      --palette science --katex-dir ./node_modules/katex \
      --fonts-dir ./fonts --bionic-terms terms.json \
      --highlight-rows rows.json

Options:
  --title, --metadata, --verdict, --footer-left
      Header text. Defaults: title from the first h1, metadata
      "Readable PDF | <today>", verdict empty (verdict line omitted),
      footer-left equal to the title.
  --palette
      science (default), legal, finance, tech, executive.
  --katex-dir
      KaTeX install dir (default: $KATEX_DIR or ./node_modules/katex).
      Its dist/katex.min.css is inlined; override with --katex-css.
  --fonts-dir
      Directory holding the four Montserrat/Quicksand woff2 files plus the
      KaTeX woff2 files. It must sit next to the output HTML as "fonts/"
      for WeasyPrint to resolve it; if it is elsewhere, the build still runs
      on system fallback fonts and the log says so.
  --bionic-terms
      JSON file {"terms": [["plain text", "bionic html"], ...]}. Each term is
      replaced at every occurrence and counted. Heading lead words are
      Bionicised automatically; this file covers method names, defined terms
      and key figures.
  --highlight-rows
      JSON file {"rows": ["substring", ...]}. Each table row containing a
      listed substring gets class "hl". Each substring must match exactly
      one row, or the build fails.
  --no-pdf, --no-fill
      Stop after HTML, or skip page-fill measurement.

Requires: python-markdown, Pillow, WeasyPrint, node, pdftoppm (for fills).
Run under a Python that has them, for example a venv.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
DEFAULT_TEMPLATE = os.path.join(SKILL_DIR, "assets", "template.html")
DEFAULT_RENDER_JS = os.path.join(HERE, "render_math.cjs")

PALETTES = {
    "science": ("#114B5F", "#2C5E8A"),
    "legal": ("#7A1C24", "#1E3A5F"),
    "finance": ("#0F2C59", "#1B6B93"),
    "tech": ("#1E293B", "#2563EB"),
    "executive": ("#18181B", "#1E3A8A"),
}

LOG = []


def log(msg):
    LOG.append(msg)
    print(msg)


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description="Build a readable PDF from Markdown.")
    ap.add_argument("--input", required=True, help="input Markdown file")
    ap.add_argument("--out-dir", required=True, help="output directory")
    ap.add_argument("--title", default=None)
    ap.add_argument("--metadata", default=None)
    ap.add_argument("--verdict", default=None)
    ap.add_argument("--footer-left", default=None)
    ap.add_argument("--palette", default="science", choices=sorted(PALETTES))
    ap.add_argument("--katex-dir", default=None)
    ap.add_argument("--katex-css", default=None)
    ap.add_argument("--fonts-dir", default=None)
    ap.add_argument("--template", default=DEFAULT_TEMPLATE)
    ap.add_argument("--bionic-terms", default=None)
    ap.add_argument("--highlight-rows", default=None)
    ap.add_argument("--no-pdf", action="store_true")
    ap.add_argument("--no-fill", action="store_true")
    args = ap.parse_args()

    if args.palette not in PALETTES:
        fail("unknown palette %r (choose: %s)" % (args.palette, ", ".join(sorted(PALETTES))))
    primary, accent = PALETTES[args.palette]

    try:
        import markdown
    except ImportError:
        fail("python-markdown is missing; install it (pip install markdown) and re-run")

    os.makedirs(args.out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.input))[0]
    html_path = os.path.join(args.out_dir, stem + ".html")
    pdf_path = os.path.join(args.out_dir, stem + ".pdf")
    fill_path = os.path.join(args.out_dir, "fill.json")
    log_path = os.path.join(args.out_dir, "build_log.md")

    # ---------------------------------------------------------------- read + clean
    md = open(args.input, encoding="utf-8").read()
    n_em = md.count("\u2014") + md.count("\u2013")
    md = md.replace("\u2014", " - ").replace("\u2013", "-")
    md = re.sub(r"  +", " ", md)
    n_bt = md.count("`")
    md = md.replace("`", "**")
    log("em/en dashes removed: %d; backticks converted to bold: %d" % (n_em, n_bt))
    assert "\u2014" not in md and "\u2013" not in md, "dash leak"

    # ------------------------------------------------------- extract math segments
    display_tex, inline_tex = [], []

    def _disp(m):
        display_tex.append(m.group(1).strip())
        return "@@D%d@@" % (len(display_tex) - 1)

    def _inl(m):
        inline_tex.append(m.group(1).strip())
        return "@@I%d@@" % (len(inline_tex) - 1)

    md = re.sub(r"\$\$(.+?)\$\$", _disp, md, flags=re.S)
    md = re.sub(r"\$([^$\n]+?)\$", _inl, md)
    log("display equations: %d, inline segments: %d" % (len(display_tex), len(inline_tex)))
    assert "$" not in md, "unextracted $ remains"

    # ------------------------------------------------------------- render with KaTeX
    katex_dir = args.katex_dir or os.environ.get("KATEX_DIR") or os.path.join(os.getcwd(), "node_modules", "katex")
    katex_css_path = args.katex_css or os.path.join(katex_dir, "dist", "katex.min.css")
    if not os.path.isfile(katex_css_path):
        fail("KaTeX CSS not found at %s; pass --katex-dir or --katex-css" % katex_css_path)
    items = [{"id": "D%d" % i, "tex": t, "display": True} for i, t in enumerate(display_tex)]
    items += [{"id": "I%d" % i, "tex": t, "display": False} for i, t in enumerate(inline_tex)]
    inp = os.path.join(args.out_dir, "katex_in.json")
    outp = os.path.join(args.out_dir, "katex_out.json")
    json.dump(items, open(inp, "w", encoding="utf-8"))
    cmd = ["node", DEFAULT_RENDER_JS, inp, outp, katex_dir]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        fail("KaTeX render failed (throwOnError)")
    katex = json.load(open(outp, encoding="utf-8"))
    log("KaTeX render errors: 0 (throwOnError, %d segments)" % len(katex))

    # ------------------------------------------------------------- markdown to HTML
    body = markdown.markdown(md, extensions=["tables"])
    for i in range(len(display_tex)):
        pat = re.compile(r"<p>\s*@@D%d@@\s*</p>" % i)
        body, n = pat.subn('<div class="math-display hl">%s</div>' % katex["D%d" % i], body)
        if n == 0:
            body = body.replace("@@D%d@@" % i, '<div class="math-display hl">%s</div>' % katex["D%d" % i])
    for i in range(len(inline_tex)):
        body = body.replace("@@I%d@@" % i, '<span class="math-inline">%s</span>' % katex["I%d" % i])
    assert "@@" not in body, "unsubstituted math placeholder"

    # ------------------------------------------------- callout blockquotes -> highlights
    n_callout = {"hl": 0, "hl-warn": 0}

    def _callout(m, cls, label):
        n_callout[cls] += 1
        return '<div class="%s callout"><p><strong>%s:</strong>%s</p></div>' % (cls, label, m.group(2))

    body = re.sub(
        r"<blockquote>\s*<p><strong>(Key result|Definition|Formula):</strong>(.*?)</p>\s*</blockquote>",
        lambda m: _callout(m, "hl", m.group(1)),
        body, flags=re.S)
    body = re.sub(
        r"<blockquote>\s*<p><strong>(Caution):</strong>(.*?)</p>\s*</blockquote>",
        lambda m: _callout(m, "hl-warn", m.group(1)),
        body, flags=re.S)
    log("callout highlights: hl x%d, hl-warn x%d" % (n_callout["hl"], n_callout["hl-warn"]))

    # ------------------------------------------------- Bionic lead-ins (subtle, counted)
    bionic_counts = {"terms": 0, "headings": 0}
    if args.bionic_terms:
        terms = json.load(open(args.bionic_terms, encoding="utf-8"))["terms"]
        for old, new in terms:
            n = body.count(old)
            if n == 0:
                log("BIONIC MISS (not applied): %r" % old)
            body = body.replace(old, new)
            bionic_counts["terms"] += n
            if n:
                log("bionic term: %r x%d" % (old[:40], n))

    def _heading_bio(m):
        tag, attrs, text = m.group(1), m.group(2), m.group(3)
        mm = re.match(r"^((?:\d+\.)+\s*)?([A-Za-z]+)(.*)$", text, flags=re.S)
        if not mm:
            return m.group(0)
        num, word, rest = mm.group(1) or "", mm.group(2), mm.group(3)
        lead = word[:3]
        bionic_counts["headings"] += 1
        return "<%s%s>%s<b class=\"bio\">%s</b>%s%s</%s>" % (
            tag, attrs, num, lead, word[len(lead):], rest, tag)

    body = re.sub(r"<(h[23])([^>]*)>(.*?)</h[23]>", _heading_bio, body, flags=re.S)
    log("bionic: terms x%d, heading lead words x%d (total x%d)" % (
        bionic_counts["terms"], bionic_counts["headings"],
        bionic_counts["terms"] + bionic_counts["headings"]))

    # ------------------------------------------------- highlighter rows in tables
    n_hl_rows = 0
    if args.highlight_rows:
        patterns = json.load(open(args.highlight_rows, encoding="utf-8"))["rows"]
        for pat in patterns:
            matches = []
            for tm in re.finditer(r"<tr>.*?</tr>", body, flags=re.S):
                if pat in tm.group(0):
                    matches.append(tm)
            if len(matches) != 1:
                fail("highlight-rows pattern %r matched %d rows, expected exactly 1" % (pat, len(matches)))
            row = matches[0].group(0)
            body = body.replace(row, row.replace("<tr>", '<tr class="hl">', 1), 1)
            n_hl_rows += 1
            log("highlighter row: %r" % pat[:40])
    log("highlighted table rows: %d" % n_hl_rows)

    # ------------------------------------------------------------- header + assemble
    title = args.title
    h1_m = re.search(r"<h1>(.*?)</h1>", body, flags=re.S)
    if h1_m and not title:
        title = re.sub(r"<[^>]+>", "", h1_m.group(1)).strip()
    if h1_m:
        body = body[:h1_m.start()] + body[h1_m.end():]
    if not title:
        fail("no title: pass --title or start the document with an h1")
    today = datetime.date.today().strftime("%d %B %Y")
    metadata = args.metadata or ("Readable PDF | " + today)
    footer_left = args.footer_left or title
    verdict = args.verdict or ""
    verdict_html = ""
    if verdict:
        verdict_html = "<p><b>EXECUTIVE VERDICT:</b> %s</p>" % verdict

    template = open(args.template, encoding="utf-8").read()
    katex_css = open(katex_css_path, encoding="utf-8").read()
    html = template
    # count=1 each (except TITLE, which fills both <title> and the h1):
    # the template comment must never contain a placeholder literal, or
    # the body would be inserted twice (once inside the comment)
    html = html.replace("{{TITLE}}", title)
    html = html.replace("{{METADATA}}", metadata, 1)
    html = html.replace("{{VERDICT}}", verdict, 1)
    html = html.replace("{{FOOTER_LEFT}}", footer_left, 1)
    html = html.replace("{{BODY}}", body, 1)
    if not verdict:
        html = re.sub(r'\s*<p><b>EXECUTIVE VERDICT:</b>\s*</p>', "", html)
    html = html.replace("</title>", "</title>\n<style>" + katex_css + "</style>", 1)
    html = re.sub(r"--primary: #[0-9A-Fa-f]{6};", "--primary: %s;" % primary, html, count=1)
    html = re.sub(r"--accent: #[0-9A-Fa-f]{6};", "--accent: %s;" % accent, html, count=1)
    assert "{{" not in html, "unfilled template placeholder"

    fonts_dir = args.fonts_dir
    if fonts_dir and not os.path.isdir(fonts_dir):
        log("WARNING: fonts dir %s not found; falling back to system fonts" % fonts_dir)
    elif fonts_dir:
        have = sorted(os.listdir(fonts_dir))
        need = ["Montserrat-SemiBold.woff2", "Montserrat-Bold.woff2",
                "Quicksand-Regular.woff2", "Quicksand-Bold.woff2"]
        missing = [f for f in need if f not in have]
        if missing:
            log("WARNING: fonts dir missing %s; falling back to system fonts for those faces" % ", ".join(missing))
        else:
            log("fonts: 4 document woff2 files present in %s" % fonts_dir)

    open(html_path, "w", encoding="utf-8").write(html)
    log("HTML written: %d bytes" % len(html.encode()))
    assert "\u2014" not in html and "\u2013" not in html, "dash leak in HTML"
    assert "<code>" not in html, "code tag in HTML"
    # guard against the body being inserted twice (a placeholder literal
    # hiding in a template comment would do exactly that): each display
    # equation block appears once, plus the two CSS rules that mention it
    assert html.count("math-display") == len(display_tex) + 2, \
        "math-display count %d, expected %d (body duplicated?)" % (
            html.count("math-display"), len(display_tex) + 2)
    html_ns = html.replace("http://www.w3.org/1998/Math/MathML", "").replace("http://www.w3.org/2000/svg", "")
    assert "http" not in html_ns and "https" not in html_ns, "external URL in HTML"

    if args.no_pdf:
        open(log_path, "w", encoding="utf-8").write(
            "# Build log\n\n" + "\n".join("- " + x for x in LOG) + "\n")
        print("BUILD DONE (HTML only)")
        return

    # ---------------------------------------------------------------- compile PDF
    try:
        from weasyprint import HTML as WPHTML
    except ImportError:
        fail("WeasyPrint is missing; install it (pip install weasyprint) and re-run")
    base_url = os.path.dirname(os.path.abspath(html_path))
    WPHTML(filename=html_path, base_url=base_url).write_pdf(pdf_path)
    log("PDF written: %s" % pdf_path)

    # ------------------------------------------------------------ measure page fill
    fills = []
    if args.no_fill:
        log("page-fill measurement skipped (--no-fill)")
    else:
        try:
            import glob as _glob
            from PIL import Image
            r = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True)
            pages = int(re.search(r"Pages:\s+(\d+)", r.stdout).group(1))
            inspect_dir = os.path.join(args.out_dir, "inspect")
            os.makedirs(inspect_dir, exist_ok=True)
            subprocess.run(["pdftoppm", "-png", "-r", "150", pdf_path,
                            os.path.join(inspect_dir, "page")], check=True)
            for f in sorted(_glob.glob(os.path.join(inspect_dir, "page-*.png"))):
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
            for i, fl in enumerate(fills, 1):
                log("page %d/%d fill %.1f%%" % (i, len(fills), fl * 100))
            ok_flow = all(fl >= 0.78 for fl in fills[:-1]) if len(fills) > 1 else fills[0] >= 0.85
            ok_final = fills[-1] >= 0.25
            log("page-fill flowing >=78%%: %s | final >=25%%: %s" % (ok_flow, ok_final))
            if not (ok_flow and ok_final):
                fail("page-fill gate failed")
        except FileNotFoundError as e:
            log("WARNING: page-fill measurement skipped, tool missing: %s" % e)
    json.dump({"pages": len(fills), "fills": fills}, open(fill_path, "w", encoding="utf-8"))

    open(log_path, "w", encoding="utf-8").write(
        "# Build log\n\n" + "\n".join("- " + x for x in LOG) + "\n")
    print("BUILD DONE")


if __name__ == "__main__":
    main()
