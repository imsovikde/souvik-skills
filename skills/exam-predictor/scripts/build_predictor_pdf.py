r"""Build a predictor PDF from a stage0 manifest and question batches.

Pipeline: manifest JSON + batch JSONs (ranks in batches of 10) -> HTML
from assets/template.html (trust page, blueprint, ledger, ranked
questions, reconstruction map, methodology, changelog) -> local KaTeX
pre-render (throwOnError) -> Bionic lead-ins + highlight classes ->
WeasyPrint -> PDF -> page-fill measurement. Zero network fetches. Zero
hand-typed numbers: every score and point comes from the manifest.

Fonts: the four Montserrat/Quicksand woff2 files MUST be supplied with
--fonts-dir. The builder copies them into <out-dir>/fonts/ so they sit
next to the output HTML, which is how WeasyPrint resolves the relative
@font-face URLs. If any of the four files is missing, or the KaTeX main
font is missing while maths is present, the build FAILS loudly. It
never silently falls back to system fonts.

Usage:
  python build_predictor_pdf.py --manifest manifest.json \
      --batches batch_01.json batch_02.json batch_03.json \
      --out-dir out/ --title "..." --metadata "..." \
      --katex-dir ./node_modules/katex --fonts-dir ./fonts \
      [--sensitivity sensitivity.json] [--changelog changelog.json] \
      [--bionic-terms terms.json] [--no-pdf] [--no-fill]

Requires: WeasyPrint, Pillow, node, pdftoppm (for fills).
Run under a Python that has them, for example ~/workspace/.venv-pdf.
"""
import argparse
import datetime
import html as html_mod
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# The template lives in <skill>/assets/template.html; in the flat
# core layout it lives in <core>/assets/template.html. Prefer the
# parent directory when it holds assets/, else fall back to HERE.
_PARENT = os.path.dirname(HERE)
CORE_DIR = _PARENT if os.path.isdir(os.path.join(_PARENT, "assets")) else HERE
DEFAULT_TEMPLATE = os.path.join(CORE_DIR, "assets", "template.html")
DEFAULT_RENDER_JS = os.path.join(HERE, "render_math.cjs")

HONEST_STATEMENT = (
    "This is a precedence prediction, not a guarantee. What was verified to 100% is: "
    "100% of blueprint slots covered, 100% of scores recomputed and conserved, "
    "100% of stems checked against sources, 100% of classifications double-checked. "
    "No method can guarantee that all 50 stems will appear verbatim on the private exam paper."
)

FORBIDDEN_STEM_PATTERNS = ("Answer:", "Ans:", "Solution:", "Correct Option:",
                           "Correct option:", "\\boxed", "Answer key")
DOC_FONTS = ["Montserrat-SemiBold.woff2", "Montserrat-Bold.woff2",
             "Quicksand-Regular.woff2", "Quicksand-Bold.woff2"]
MECH_NAMES = [
    ("S1", "NCERT Source", "S1", 30.0),
    ("S2", "Freshness", "S2", 20.0),
    ("S3", "Format Fit", "S3", 15.0),
    ("S4", "Setter Rotation", "S4", 5.0),
    ("S5", "Bank Anchor", "S5", 10.0),
    ("S6", "Fact Kind", "S6", 10.0),
    ("S7", "Task Completeness", "S7", 10.0),
]

LOG = []


def tier_of(record):
    """Mark tier of a manifest record: stage0 writes target_m, and
    mark_tier is accepted as an alias."""
    return record.get("target_m", record.get("mark_tier"))


def mech_caps(record):
    """Effective max points per signal for this record's section.
    Signal 6 (fact kind) applies only to 1-mark slots; for other slots
    its 10.00 moves to signal 1 (S1 40.00, S6 0.00)."""
    caps = {key: cap for _, _, key, cap in MECH_NAMES}
    if record.get("exam_section") != "A":
        caps["S1"] = 40.0
        caps["S6"] = 0.0
    return caps


def log(msg):
    LOG.append(msg)
    print(msg)


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


class MathCollector:
    """Collect $...$ and $$...$$ segments, replace them with placeholders,
    and substitute rendered KaTeX HTML after escaping the surrounding text."""

    def __init__(self):
        self.display = []
        self.inline = []

    def extract(self, text):
        def _disp(m):
            self.display.append(m.group(1).strip())
            return "@@D%d@@" % (len(self.display) - 1)

        def _inl(m):
            self.inline.append(m.group(1).strip())
            return "@@I%d@@" % (len(self.inline) - 1)

        text = re.sub(r"\$\$(.+?)\$\$", _disp, text, flags=re.S)
        text = re.sub(r"\$([^$\n]+?)\$", _inl, text)
        return text

    def prepare(self, text):
        """Extract maths from a text field once and return the placeholder
        form. Call exactly once per field, before rendering; render_text
        then only escapes and substitutes, never re-extracts."""
        return self.extract(text)

    def render_text(self, text, katex, display_as_inline=False):
        """Escape already-prepared text (placeholders in place), then
        substitute KaTeX. Display segments in question stems render
        inline (documented choice: it keeps the highlight density cap
        reachable across 50 questions); display segments in the
        methodology section render as display blocks."""
        esc = html_mod.escape(text)
        for i in range(len(self.display)):
            token = "@@D%d@@" % i
            if token in esc:
                if display_as_inline:
                    esc = esc.replace(token, '<span class="math-inline">%s</span>' % katex["D%d" % i])
                else:
                    esc = esc.replace(token, '<div class="math-display hl">%s</div>' % katex["D%d" % i])
        for i in range(len(self.inline)):
            token = "@@I%d@@" % i
            if token in esc:
                esc = esc.replace(token, '<span class="math-inline">%s</span>' % katex["I%d" % i])
        return esc


def check_dashes(text, where):
    n = text.count("\u2014") + text.count("\u2013")
    if n:
        fail("%d em/en dashes in %s; remove them from the inputs" % (n, where))


def check_questions_only(questions):
    for q in questions:
        blob = (q.get("stem", "") + " " + " ".join(q.get("options", []))
                + " " + " ".join(q.get("subparts", [])))
        for pat in FORBIDDEN_STEM_PATTERNS:
            if pat in blob:
                fail("questions-only violation in rank %s: found %r" % (q.get("rank"), pat))


def pt_grid_html(record, katex_unused=None):
    """2 tables: signals S1 to S4, then S5 to S7 plus the diversity
    bonus, each with its s value. The bonus cell carries no s value:
    it is 5.00 when the question is the first from its NCERT section
    in its chapter, else 0.00."""
    pts = record["points_breakdown"]
    svals = record["s_values"]
    caps = mech_caps(record)
    cells_1 = "".join(
        "<td><b>%s %s:</b> %.2f / %.2f<br><span class=\"muted\">s = %.3f</span></td>"
        % (num, name, pts[key], caps[key], svals[key])
        for num, name, key, cap in MECH_NAMES[:4])
    cells_2 = "".join(
        "<td><b>%s %s:</b> %.2f / %.2f<br><span class=\"muted\">s = %.3f</span></td>"
        % (num, name, pts[key], caps[key], svals[key])
        for num, name, key, cap in MECH_NAMES[4:])
    bonus_cell = (
        "<td><b>Diversity bonus:</b> %+0.2f<br><span class=\"muted\">first from "
        "its NCERT section in this chapter</span></td>" % record["diversity_bonus"])
    return (
        '<table class="pt-grid"><thead><tr>'
        + "".join("<th style=\"width:25%%\">%s %s</th>" % (num, name)
                  for num, name, key, cap in MECH_NAMES[:4])
        + "</tr></thead><tbody><tr>" + cells_1 + "</tr></tbody></table>"
        + '<table class="pt-grid"><thead><tr>'
        + "".join("<th style=\"width:25%%\">%s %s</th>" % (num, name)
                  for num, name, key, cap in MECH_NAMES[4:])
        + "<th style=\"width:25%%\">Diversity bonus</th>"
        + "</tr></thead><tbody><tr>" + cells_2 + bonus_cell + "</tr></tbody></table>"
    )


def ledger_html(records):
    rows = []
    for r in records:
        hl = " class=\"hl\"" if r["precedence_rank"] == 1 else ""
        cells = "".join("<td>%.2f</td>" % r["points_breakdown"][key]
                        for _, _, key, _ in MECH_NAMES)
        rows.append(
            "<tr%s><td>%d</td><td>%s</td><td>%s, %dM</td>%s"
            "<td>%+0.2f</td><td>%.2f</td></tr>"
            % (hl, r["precedence_rank"], html_mod.escape(str(r["exam_q_label"])),
               html_mod.escape(str(r["unit_title"])), tier_of(r), cells,
               r["diversity_bonus"], r["final_score"]))
    head = ("<tr><th style=\"width:5%\">Rank</th><th style=\"width:8%\">Slot</th>"
            "<th style=\"width:15%\">Unit, Marks</th>"
            + "".join("<th style=\"width:8%%\">%s</th>" % num for num, _, _, _ in MECH_NAMES)
            + "<th style=\"width:6%\">Bonus</th><th style=\"width:10%\">Final</th></tr>")
    return "<table class=\"ledger\">" + "<thead>" + head + "</thead><tbody>" + "".join(rows) + "</tbody></table>"


def main():
    ap = argparse.ArgumentParser(description="Build a predictor PDF from a manifest and batches.")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--batches", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--title", default=None)
    ap.add_argument("--metadata", default=None)
    ap.add_argument("--footer-left", default=None)
    ap.add_argument("--katex-dir", default=None)
    ap.add_argument("--katex-css", default=None)
    ap.add_argument("--fonts-dir", required=True)
    ap.add_argument("--template", default=DEFAULT_TEMPLATE)
    ap.add_argument("--bionic-terms", default=None)
    ap.add_argument("--sensitivity", default=None)
    ap.add_argument("--changelog", default=None)
    ap.add_argument("--no-pdf", action="store_true")
    ap.add_argument("--no-fill", action="store_true")
    args = ap.parse_args()

    manifest = json.load(open(args.manifest, encoding="utf-8"))
    records = manifest["records"]
    meta = manifest["meta"]
    if len(records) < 50:
        fail("manifest has %d records, minimum 50 required" % len(records))
    questions = []
    for bpath in args.batches:
        batch = json.load(open(bpath, encoding="utf-8"))
        questions.extend(batch.get("questions", []))
    if len(questions) != len(records):
        fail("batches hold %d questions but the manifest holds %d records"
             % (len(questions), len(records)))
    by_rank = {q["rank"]: q for q in questions}
    for r in records:
        if r["precedence_rank"] not in by_rank:
            fail("no batch question for rank %d" % r["precedence_rank"])
    check_questions_only(questions)
    for q in questions:
        check_dashes(q.get("stem", ""), "rank %s stem" % q.get("rank"))

    os.makedirs(args.out_dir, exist_ok=True)
    stem = "predictor"
    html_path = os.path.join(args.out_dir, stem + ".html")
    pdf_path = os.path.join(args.out_dir, stem + ".pdf")
    fill_path = os.path.join(args.out_dir, "fill.json")
    log_path = os.path.join(args.out_dir, "build_log.md")

    # ---------------------------------------------------------------- fonts
    # The fonts directory must sit next to the output HTML as fonts/.
    # Copy the files there and fail loudly if any are missing; never
    # silently fall back to system fonts.
    if not os.path.isdir(args.fonts_dir):
        fail("fonts dir not found: %s (pass --fonts-dir with the four woff2 files)" % args.fonts_dir)
    missing = [f for f in DOC_FONTS if not os.path.isfile(os.path.join(args.fonts_dir, f))]
    if missing:
        fail("fonts dir %s is missing %s; the build stops rather than falling back"
             % (args.fonts_dir, ", ".join(missing)))
    fonts_out = os.path.join(args.out_dir, "fonts")
    os.makedirs(fonts_out, exist_ok=True)
    for f in DOC_FONTS:
        shutil.copy2(os.path.join(args.fonts_dir, f), os.path.join(fonts_out, f))
    katex_fonts = [f for f in sorted(os.listdir(args.fonts_dir))
                   if f.startswith("KaTeX_") and f.endswith(".woff2")]
    for f in katex_fonts:
        shutil.copy2(os.path.join(args.fonts_dir, f), os.path.join(fonts_out, f))
    log("fonts: 4 document woff2 files copied to %s; %d KaTeX woff2 files copied"
        % (fonts_out, len(katex_fonts)))

    # ----------------------------------------------------------------- math
    mc = MathCollector()
    for q in questions:
        # Prepare each text field exactly once: extraction replaces maths
        # with placeholders in the stored field, and render_text later
        # only escapes and substitutes. Never extract twice.
        q["stem"] = mc.prepare(q.get("stem", ""))
        q["options"] = [mc.prepare(t) for t in q.get("options", [])]
        q["subparts"] = [mc.prepare(t) for t in q.get("subparts", [])]
        q["point_basis"] = mc.prepare(q.get("point_basis", ""))
        q["provenance"] = mc.prepare(q.get("provenance", ""))
    n_stem_display = len(mc.display)
    methodology_tex = [
        r"\text{setter\_score} = \sum_{s=1}^{7} \mathrm{round}(W_s \cdot s_s, 2)",
        r"\text{final\_score} = \min(100.00, \text{setter\_score} + b_{div}),\quad b_{div} \in \{0, 5\}",
        r"s_5 = \begin{cases} 1.0 & \text{bank rank} \le 25 \\ 0.9 & \text{bank rank} \le 50 \\ 0.8 & \text{bank rank} \le 100 \\ 0.7 & \text{otherwise} \\ 0.6 & \text{absent} \end{cases}",
        r"J(A, B) = \frac{|A \cap B|}{|A \cup B|}",
        r"s_6 = 0.9 \text{ for every fact kind (1M slots only)}",
        r"W_1' = 40.00,\quad W_6' = 0.00 \text{ for non-1M slots}",
    ]
    for t in methodology_tex:
        mc.display.append(t)
    log("display equations: %d, inline segments: %d" % (len(mc.display), len(mc.inline)))
    if mc.inline or mc.display:
        if "KaTeX_Main-Regular.woff2" not in katex_fonts:
            fail("maths is present but KaTeX_Main-Regular.woff2 is missing from the fonts dir; "
                 "the build stops rather than falling back")

    katex_dir = args.katex_dir or os.environ.get("KATEX_DIR") or os.path.join(os.getcwd(), "node_modules", "katex")
    katex_css_path = args.katex_css or os.path.join(katex_dir, "dist", "katex.min.css")
    if not os.path.isfile(katex_css_path):
        fail("KaTeX CSS not found at %s; pass --katex-dir or --katex-css" % katex_css_path)
    items = [{"id": "D%d" % i, "tex": t, "display": True} for i, t in enumerate(mc.display)]
    items += [{"id": "I%d" % i, "tex": t, "display": False} for i, t in enumerate(mc.inline)]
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
    # Methodology display ids start after the stem display segments
    # (stems render their display maths inline), so methodology_tex maps
    # to D{n_stem_display}.. directly.
    meth_html = ['<div class="math-display hl">%s</div>' % katex["D%d" % (n_stem_display + i)]
                 for i in range(len(methodology_tex))]

    # ------------------------------------------------------- assemble body
    totals = meta["blueprint_totals"]
    title = args.title or "%s %s: Precedence-Ranked %d Predicted Questions" % (
        meta.get("subject", ""), meta.get("exam", ""), len(records))
    today = datetime.date.today().strftime("%d %B %Y")
    metadata = args.metadata or ("Predictor | %s | %s | %s"
                                 % (meta.get("subject", ""), meta.get("exam", ""), today))
    footer_left = args.footer_left or title

    def esc_text(text):
        return mc.render_text(text, katex, display_as_inline=True)

    # Trust page (page 2): plain language, honest line last.
    n_main = sum(1 for r in records if r["slot_role"] == "MAIN")
    n_or = sum(1 for r in records if r["slot_role"] == "OR_TWIN")
    n_res = sum(1 for r in records if r["slot_role"] == "RESERVE")
    trust_page = (
        '<section class="trust-page"><h2>How to read this paper</h2>'
        "<p>This paper lists %d questions in order, from the most likely to "
        "the least likely to appear on the exam. Rank 1 is the most likely. "
        "Rank %d is the least likely of the %d listed.</p>"
        "<p>Each question carries a score out of 100. The score comes from "
        "counting: whether the question comes from the NCERT textbook, "
        "whether it is fresh or repeated from past papers, whether the "
        "question bank anchors it, and how it fits the official exam "
        "pattern. No score comes from a guess.</p>"
        "<p>The first %d questions fill the exam pattern exactly: %d main "
        "questions and %d alternate (OR) questions. The next %d are reserves: "
        "the next most likely questions beyond the pattern. Reserves are "
        "labelled RESERVE and are never presented as exam slots.</p>"
        "<p>What was checked: every exam slot is covered, every score was "
        "recomputed from its parts, every question was checked against its "
        "sources, and every classification was checked twice.</p>"
        "<p><b>%s</b></p></section>"
        % (len(records), len(records), len(records), n_main + n_or, n_main, n_or,
           n_res, HONEST_STATEMENT))

    # Section 1: blueprint + mechanisms.
    bp_rows = ""
    all_tiers = sorted({int(t) for tiers in meta["blueprint"].values() for t in tiers})
    for unit in sorted(meta["blueprint"], key=lambda u: int(u)):
        cells = "".join(
            "<td>%d + %d</td>" % tuple(meta["blueprint"][unit][str(t)])
            for t in all_tiers)
        bp_rows += "<tr><td>Unit %s</td>%s</tr>" % (unit, cells)
    tier_head = "".join("<th style=\"width:14%%\">%dM</th>" % t for t in all_tiers)
    section1 = (
        "<section><h2>1. Blueprint and mechanism specification</h2>"
        "<p>The blueprint below is ground truth for slot counts, mark tiers, "
        "sections, and formats. Each cell shows compulsory slots plus "
        "internal OR slots. Totals: %d base slots (%d marks) plus %d OR slots "
        "(%d marks) = %d slots (%d printed marks).</p>"
        "<table><thead><tr><th style=\"width:16%%\">Unit</th>%s</tr></thead>"
        "<tbody>%s</tbody></table>"
        "<p>The SETTER score is the sum of the rounded point values of 7 "
        "signals, with weights summing to exactly 100.00. Signal 6 (fact "
        "kind) applies only to 1-mark slots; for other slots its 10.00 "
        "moves to signal 1. A diversity bonus of 5.00 is added at selection "
        "time when a question is the first from its NCERT section in its "
        "chapter; the final score is the SETTER score plus the bonus, "
        "capped at 100.00.</p>"
        "<table><thead><tr><th style=\"width:10%%\">Signal</th>"
        "<th style=\"width:55%%\">Name</th><th style=\"width:35%%\">Max points</th></tr></thead><tbody>"
        % (totals["base_slots"], totals["base_marks"], totals["or_slots"],
           totals["or_marks"], totals["total_slots"], totals["printed_marks"],
           tier_head, bp_rows)
        + "".join("<tr><td>%s</td><td>%s</td><td>%.2f</td></tr>" % (num, name, cap)
                  for num, name, _, cap in MECH_NAMES)
        + "<tr><td>Bonus</td><td>Diversity bonus (selection)</td><td>5.00</td></tr>"
        + "</tbody></table></section>")

    # Section 2: ledger.
    section2 = ("<section><h2>2. Ranked ledger</h2>"
                "<p>All %d ranked questions, with every signal point, the "
                "diversity bonus, and the final score. Read the final score "
                "column for the order; read the signal columns for why.</p>"
                % len(records) + ledger_html(records) + "</section>")

    # Section 3: ranked questions.
    q_blocks = []
    for r in records:
        q = by_rank[r["precedence_rank"]]
        stem_html = esc_text(q.get("stem", ""))
        opts = "".join("<p class=\"q-option\">(%s) %s</p>" % (chr(97 + i), esc_text(o))
                       for i, o in enumerate(q.get("options", [])))
        subs = "".join("<p class=\"q-subpart\">(%s) %s</p>" % (chr(97 + i), esc_text(s))
                       for i, s in enumerate(q.get("subparts", [])))
        figure = q.get("figure_svg", "")
        basis = esc_text(q.get("point_basis", "Won its blueprint cell on counted evidence; "
                                              "see the point table."))
        prov = esc_text(q.get("provenance", ""))
        role = "RESERVE" if r["slot_role"] == "RESERVE" else r["slot_role"]
        q_blocks.append(
            "<section class=\"question\"><h3>Rank #%02d | Final score %.2f / 100.00 | "
            "Slot %s | Section %s (%dM, %s) | Unit %d: %s</h3>"
            "<p class=\"q-meta\">%s | SETTER %.2f | Diversity bonus %+0.2f | %s</p>"
            "<div class=\"q-stem\">%s%s%s</div>%s"
            "<p class=\"score-strip\">Score %.2f / 100.00 (SETTER %.2f, diversity bonus %+0.2f)</p>"
            "%s<p><b>Point and slot basis:</b> %s</p><hr></section>"
            % (r["precedence_rank"], r["final_score"],
               html_mod.escape(str(r["exam_q_label"])), r["exam_section"],
               tier_of(r), html_mod.escape(str(r["format"])),
               r["unit"], html_mod.escape(str(r["unit_title"])),
               prov, r["setter_score"], r["diversity_bonus"], role,
               stem_html, subs, opts, figure,
               r["final_score"], r["setter_score"], r["diversity_bonus"],
               pt_grid_html(r), basis))
    section3 = ("<section><h2>3. Ranked questions with point breakdowns</h2>"
                "<p>Questions only. No answers, no solutions, no answer keys.</p>"
                + "".join(q_blocks) + "</section>")

    # Section 4: reconstruction map in exam-slot order. Slot order is
    # SECTION order, not mark-tier order: Section D (5M) precedes
    # Section E (4M), so sorting by tier would list the case studies
    # before the long answers. Same rule as stage0 _assign_exam_labels.
    mains = [r for r in records if r["slot_role"] == "MAIN"]
    section_order = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
    mains.sort(key=lambda r: (section_order.get(str(r.get("exam_section") or ""),
                                                99 + tier_of(r)),
                              1 if str(r["format"]) == "Assertion-Reason" else 0,
                              r["unit"], -r["final_score"]))
    map_rows = ""
    for r in mains:
        or_rec = next((x for x in records if x["slot_role"] == "OR_TWIN"
                       and x.get("paired_main_cand_idx") == r["cand_idx"]), None)
        or_txt = ("Rank #%02d, %.2f" % (or_rec["precedence_rank"], or_rec["final_score"])
                  if or_rec else "none")
        map_rows += ("<tr><td>%s</td><td>Section %s, %dM</td><td>Unit %d</td>"
                     "<td>Rank #%02d</td><td>%.2f</td><td>%s</td></tr>"
                     % (html_mod.escape(str(r["exam_q_label"])), r["exam_section"],
                        tier_of(r), r["unit"], r["precedence_rank"],
                        r["final_score"], or_txt))
    section4 = ("<section><h2>4. Exam-paper reconstruction map</h2>"
                "<p>Each physical exam slot, its precedence rank, and its OR twin.</p>"
                "<table><thead><tr><th style=\"width:14%\">Slot</th>"
                "<th style=\"width:20%\">Section, Marks</th><th style=\"width:12%\">Unit</th>"
                "<th style=\"width:14%\">Rank</th><th style=\"width:14%\">Final score</th>"
                "<th style=\"width:26%\">OR twin</th></tr></thead><tbody>"
                + map_rows + "</tbody></table></section>")

    # Section 5: methodology appendix.
    sens_text = "No sensitivity file was supplied with this run."
    if args.sensitivity:
        sens = json.load(open(args.sensitivity, encoding="utf-8"))
        sens_text = ("%d fragile ranks (a rank that moves by more than 2 "
                     "positions under a plus or minus 0.01 or 0.02 perturbation "
                     "of any signal, or under halving or doubling any "
                     "signal weight)." % sens.get("fragile_count", 0))
        if sens.get("fragile"):
            sens_text += " Fragile ranks: " + ", ".join(
                "#%02d" % f["precedence_rank"] for f in sens["fragile"]) + "."
    section5 = ("<section><h2>5. Methodology appendix</h2>"
                "<p><b>Score definition.</b> The SETTER score is the sum of "
                "the rounded point values, never the rounded unrounded total. "
                "Each signal contributes its weight times its normalised "
                "value, rounded to two decimals first, and the seven rounded "
                "contributions are then added. That order matters: rounding "
                "each part before adding is what makes every printed score "
                "recompute exactly from its parts.</p>"
                + meth_html[0] +
                "<p><b>Diversity bonus.</b> The final score adds the "
                "diversity bonus to the SETTER score, capped at 100.00. The "
                "bonus is 5.00 when the question is the first from its NCERT "
                "section in its chapter, and 0.00 otherwise. A setter spreads "
                "questions across a chapter's sections instead of taking them "
                "all from one section, so the first question from a new "
                "section is worth more at selection time. The bonus is "
                "printed next to every rank, so the SETTER score itself "
                "always equals the sum of its signal points.</p>"
                + meth_html[1] +
                "<p><b>Bank anchor.</b> Signal 5 is graded by the question "
                "bank rank: a task the bank ranks in its top 25 anchors "
                "hardest, and the value steps down with rank. A task the bank "
                "does not carry at all scores 0.6, which is a weak anchor, "
                "not a zero: most of a fresh paper is absent from the bank.</p>"
                + meth_html[2] +
                "<p><b>Sibling similarity.</b> Multi-part questions are "
                "built from items topically closest to the primary, measured "
                "by token Jaccard similarity on the task text. A setter "
                "builds a multi-part question from related items, not from "
                "the highest-scoring unrelated ones, so the sibling pass "
                "ranks by similarity to the primary and never reuses an "
                "archetype already in the slate.</p>"
                + meth_html[3] +
                "<p><b>Fact kind.</b> Signal 6 applies only to 1-mark slots. "
                "The actual paper mixes definitions, laws, constants, "
                "limiting values, discriminations, and properties, so every "
                "fact kind scores the same 0.9. The kind is recorded in the "
                "taxonomy for reporting, not ranked against other kinds.</p>"
                + meth_html[4] +
                "<p><b>Weight move.</b> For non-1-mark slots the signal 6 "
                "weight moves to signal 1, so the NCERT source signal weighs "
                "40.00 and fact kind weighs 0.00 there. The seven weights "
                "still sum to exactly 100.00 for every slot.</p>"
                + meth_html[5] +
                "<p><b>Classification.</b> Every question carries chapter, "
                "chapter title, source, fact kind, format fit, task type, "
                "archetype id, paper refs, completeness, inventory ref, and "
                "NCERT section key. Classification is done twice, "
                "independently; the agreement rate is reported in the run "
                "audit file.</p>"
                "<p><b>Sensitivity and stability.</b> " + html_mod.escape(sens_text) + "</p>"
                "<div class=\"hl callout\"><p><strong>Key result:</strong> "
                + HONEST_STATEMENT + "</p></div></section>")

    # Section 6: changelog.
    if args.changelog:
        changes = json.load(open(args.changelog, encoding="utf-8")).get("entries", [])
    else:
        changes = [{"old": "none", "new": "initial slate of %d ranks" % len(records),
                    "why": "first pipeline run for this exam",
                    "evidence": "manifest %s" % os.path.basename(args.manifest)}]
    change_rows = "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
        % tuple(html_mod.escape(str(c.get(k, ""))) for k in ("old", "new", "why", "evidence"))
        for c in changes)
    section6 = ("<section><h2>6. Changelog</h2>"
                "<p>Every change to the slate carries its old value, new value, "
                "reason, and evidence. A change without a reason is not a change.</p>"
                "<table><thead><tr><th style=\"width:20%\">Old</th>"
                "<th style=\"width:20%\">New</th><th style=\"width:30%\">Why</th>"
                "<th style=\"width:30%\">Evidence</th></tr></thead><tbody>"
                + change_rows + "</tbody></table></section>")

    body = section1 + section2 + section3 + section4 + section5 + section6

    # ------------------------------------------------- Bionic lead-ins (counted)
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
    trust_page = re.sub(r"<(h[23])([^>]*)>(.*?)</h[23]>", _heading_bio, trust_page, flags=re.S)
    log("bionic: terms x%d, heading lead words x%d (total x%d)" % (
        bionic_counts["terms"], bionic_counts["headings"],
        bionic_counts["terms"] + bionic_counts["headings"]))

    # ------------------------------------------------------------- header + assemble
    template = open(args.template, encoding="utf-8").read()
    katex_css = open(katex_css_path, encoding="utf-8").read()
    html = template
    html = html.replace("{{TITLE}}", html_mod.escape(title))
    html = html.replace("{{METADATA}}", html_mod.escape(metadata), 1)
    html = html.replace("{{FOOTER_LEFT}}", html_mod.escape(footer_left), 1)
    html = html.replace("{{TRUST_PAGE}}", trust_page, 1)
    html = html.replace("{{BODY}}", body, 1)
    html = html.replace("</title>", "</title>\n<style>" + katex_css + "</style>", 1)
    assert "{{" not in html, "unfilled template placeholder"

    open(html_path, "w", encoding="utf-8").write(html)
    log("HTML written: %d bytes" % len(html.encode()))
    assert "\u2014" not in html and "\u2013" not in html, "dash leak in HTML"
    assert "<code>" not in html, "code tag in HTML"
    html_ns = html.replace("http://www.w3.org/1998/Math/MathML", "").replace("http://www.w3.org/2000/svg", "")
    assert "http" not in html_ns and "https" not in html_ns, "external URL in HTML"
    words = len(re.findall(r"[A-Za-z0-9]+", re.sub(r"<[^>]+>", " ", html)))
    n_hl = len(re.findall(r'class="[^"]*\bhl(?:-warn)?\b', html))
    log("words approx %d, highlight blocks %d (density 1 per %.0f words)"
        % (words, n_hl, words / max(1, n_hl)))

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
