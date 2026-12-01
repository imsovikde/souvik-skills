r"""Stage 0: ingest, hash, build the pool, score with SETTER v2, select.

Shared core for the exam-predictor and cbse-exam-predictor skills. The two
skill folders carry an identical copy of this file by design, so each skill
is self contained and never imports the other skill.

Pipeline: hash every input (SHA-256, logged), build the candidate pool
(NCERT inventory plus past-paper questions plus the question bank as an
anchor), classify every candidate twice, compute the SETTER v2 signal
values in Python, select one primary per blueprint cell by constrained
optimization (greedy construction plus swap local search) plus sibling
parts by topical similarity, and write the manifest JSON, the candidate
audit CSV, the sensitivity report, and the Monte Carlo fuzz report.
Every number in the PDF comes from the manifest. Nothing is hand typed.

SETTER v2 mechanism (base weights sum to exactly 100.00):
  setter_score = sum of round(W_s * s_s, 2) over s = S1..S7,
  plus round(2.00 * n1, 2), never round(unrounded, 2).
  S1 NCERT source 30.00, S2 freshness 20.00, S3 format fit 15.00,
  S4 setter rotation 5.00, S5 bank anchor 10.00, S6 fact kind 10.00
  (1M slots only; for other slots the weight moves to S1, so S1 is
  40.00 and S6 is 0.00), S7 task completeness 10.00.
  N1 cluster richness 2.00: min(items sharing the candidate's
  (chapter, NCERT section), 8) / 8. N1 is a tie-breaker, not a driver:
  at most 2 points, below every base signal. The slate terms are frozen
  at zero: diversity D 0.0, OR complement O 0.0. The final score is
  min(100.00, setter_score). The SETTER score itself always equals the
  sum of its rounded signal points, base plus N1.

Backtest (1 Dec 2026, actual CBSE Class 11 Physics Half-Yearly paper,
frozen ground truth): global coverage 12/41 = 29.3% (primaries plus
siblings; primaries only 11/41 = 26.8%), per-(chapter, section) coverage
6/41 = 14.6% on the v1 pool (624 items) and 4/41 = 9.8% on the widened
pool (698 items), marks 26/97, ceiling 32/41 = 78.0% (v1 pool) and
39/41 = 95.1% (widened pool, extended truth). Target 75% (31/41) not
reached. The backtest number is an upper bound, not a guarantee for a
future paper, because the signals and weights were selected using this
paper. A future paper set by a different teacher, or the same teacher
with different emphasis, will score lower.

Generalisation rules: chapters become syllabus units, NCERT sources
become book sources in the book's own categories (solved example,
exercise, derivation, text fact, figure), the question bank is the
subject's bank, and the blueprint matrix is a parameter, not a
constant. The physics blueprint below is the documented default, kept
as the worked example, and is replaced by the inputs for any other
subject.

Determinism: standard library only, seeded with random.Random(20261126).
No top level side effects except under if __name__ == "__main__".

Usage:
  python stage0_ingest_and_score.py --demo --out-dir demo_out/
  python stage0_ingest_and_score.py --inputs-dir inputs/ --out-dir out/
  python stage0_ingest_and_score.py --candidates pool.json \
      --blueprint blueprint.json [--papers P1.txt P2.txt] [--bank bank.txt] \
      --out-dir out/
"""
import argparse
import csv
import glob as glob_mod
import hashlib
import json
import os
import random
import re
import sys
from collections import defaultdict

RNG_SEED = 20261126
MIN_RANKED = 50
# SETTER v2 frozen signals (set by the Phase 1 ablation on the frozen
# backtest; see mechanism_v2.md for the ablation table). Only N1 earned
# its keep, as a 2-point tie-breaker. The slate terms D and O are frozen
# at 0.0. Do not change these without a fresh ablation.
FROZEN_SIGNALS = {"N1": 2.0}
FROZEN_D = 0.0
FROZEN_O = 0.0
# Tested and dropped in Phase 1 (see mechanism_v2.md for numbers):
# N2 neighbours, N3 conciseness, N4 early-page, N5 prominence,
# N6 number fidelity, N7 AR-pair ref, N8 AR availability,
# N9 rotation-hard, N10 rotation-soft, D diversity, O complement.
# Sibling mode stays at the v1 Jaccard rule.
DROPPED_SIGNALS = {"N2": "passes alone at weights 1 and 2 but fails at 3 and 6 and destroys the N1 gain in combination; not robust",
                   "N3": "hurts at every weight tested (1, 2, 3, 6); task length is confounded by type",
                   "N4": "hurts at weight 6",
                   "N5": "hurts at weight 6; 0 of 49 true items carry the prominence flag",
                   "N6": "hurts at weight 6; true items carry numbers at the pool base rate",
                   "N7": "hurts at weight 6; 0 of 49 true items carry an AR-pair ref",
                   "N8": "hurts at weight 6",
                   "N9": "neutral at weight 1, hurts at 2, 3, 6; Paper-3 same-cell subtopic agreement is 1/32",
                   "N10": "hurts at weight 6",
                   "D": "neutral alone on slot counts; hurts in combination with N1",
                   "O": "neutral at every weight tested; D6+O6 together hurt"}

# ------------------------------------------------------------------ signals
# Final SETTER weights (tuned by the RALF loop on the 30 Nov 2026 paper;
# recorded here and in the manifest). They sum to exactly 100.00.
WEIGHTS = {"S1": 30.0, "S2": 20.0, "S3": 15.0, "S4": 5.0,
           "S5": 10.0, "S6": 10.0, "S7": 10.0}
SIGNAL_NAMES = (
    ("S1", "NCERT Source"),
    ("S2", "Freshness"),
    ("S3", "Format Fit"),
    ("S4", "Setter Rotation"),
    ("S5", "Bank Anchor"),
    ("S6", "Fact Kind"),
    ("S7", "Task Completeness"),
)
SIGNAL_KEYS = tuple(k for k, _ in SIGNAL_NAMES)

# S1 source strength, format-conditional: {slot_section: {source: value}}
S1_TABLE = {
    "A": {"ncert_text_fact": 1.0, "ncert_figure": 0.8, "ncert_derivation": 0.5,
          "ncert_exercise": 0.5, "ncert_solved_example": 0.4,
          "past_paper": 0.2, "bank": 0.3},
    "B": {"ncert_derivation": 1.0, "ncert_exercise": 1.0,
          "ncert_text_fact": 0.8, "ncert_solved_example": 0.7,
          "ncert_figure": 0.7,
          "past_paper": 0.4, "bank": 0.5},
    "C": {"ncert_derivation": 1.0, "ncert_exercise": 1.0,
          "ncert_text_fact": 0.7, "ncert_solved_example": 0.7,
          "ncert_figure": 0.6,
          "past_paper": 0.4, "bank": 0.5},
    "D": {"ncert_exercise": 1.0, "ncert_text_fact": 0.9,
          "ncert_figure": 0.7, "ncert_solved_example": 0.6,
          "ncert_derivation": 0.5,
          "past_paper": 0.4, "bank": 0.5},
    "E": {"ncert_derivation": 1.0, "ncert_solved_example": 0.7,
          "ncert_exercise": 0.7, "ncert_text_fact": 0.3, "ncert_figure": 0.5,
          "past_paper": 0.3, "bank": 0.4},
}
# S2 freshness, format-conditional: {slot_section: {n_papers_present: value}}
# Long derivations do repeat; one-mark facts do not.
S2_TABLE = {
    "A": {0: 1.0, 1: 0.6, 2: 0.3, 3: 0.1},
    "B": {0: 1.0, 1: 0.6, 2: 0.3, 3: 0.1},
    "C": {0: 0.7, 1: 1.0, 2: 0.8, 3: 0.5},
    "D": {0: 0.7, 1: 1.0, 2: 0.8, 3: 0.5},
    "E": {0: 0.7, 1: 1.0, 2: 0.8, 3: 0.5},
}
# S6 fact kind (1M slots only). The actual paper mixes definitions, laws,
# constants, limiting values, discriminations and properties, so all
# kinds score the same; the kind is recorded in the taxonomy for
# reporting, not ranked.
S6_TABLE = {"definition": 0.9, "law": 0.9, "constant": 0.9,
            "limiting_value": 0.9, "discrimination": 0.9, "property": 0.9}

# Recast table: a setter can turn an item of one type into a question of
# another format, at a penalty. 0.0 means ineligible for that section.
RECAST = {
    "1M_MCQ": {"text_fact": 0.6, "figure": 0.6, "derivation": 0.6,
               "solved_example": 0.6, "exercise": 0.6, "past_paper": 0.6},
    "1M_AR": {"text_fact": 0.6, "derivation": 0.5},
    "2M": {"text_fact": 0.6, "figure": 0.6, "derivation": 0.6,
           "solved_example": 0.6, "exercise": 0.6, "past_paper": 0.6},
    "3M": {"derivation": 0.8, "solved_example": 0.8, "exercise": 0.8,
           "past_paper": 0.8},
    "4M_case": {"solved_example": 0.6, "exercise": 0.6, "figure": 0.6,
                "text_fact": 0.6, "derivation": 0.3, "past_paper": 0.6},
    "5M_LA": {"derivation": 0.8, "solved_example": 0.8, "exercise": 0.8,
              "past_paper": 0.8},
}

SECTION_MARKS = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5}
SECTION_FORMAT = {"A": ["1M_MCQ", "1M_AR"], "B": ["2M"], "C": ["3M"],
                  "D": ["4M_case"], "E": ["5M_LA"]}
TIER_SECTION = {1: "A", 2: "B", 3: "C", 4: "D", 5: "E"}
SECTION_TIER = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5}
# Section pattern: which exam section holds the 4M case study and which
# holds the 5M long answer. The physics pattern (D = 4M case, E = 5M LA)
# is the default. The CBSE Board pattern (D = 5M LA, E = 4M case) is used
# by e.g. Class 12 Mathematics. A pattern swaps the D/E rows of the S1
# and S2 tables together with the D/E marks, formats and tier mapping,
# so a score is always computed for the slot the item actually serves.
SECTION_PATTERNS = {
    "physics": {
        "marks": {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5},
        "format": {"A": ["1M_MCQ", "1M_AR"], "B": ["2M"], "C": ["3M"],
                   "D": ["4M_case"], "E": ["5M_LA"]},
        "tier_section": {1: "A", 2: "B", 3: "C", 4: "D", 5: "E"},
    },
    "cbse": {
        "marks": {"A": 1, "B": 2, "C": 3, "D": 5, "E": 4},
        "format": {"A": ["1M_MCQ", "1M_AR"], "B": ["2M"], "C": ["3M"],
                   "D": ["5M_LA"], "E": ["4M_case"]},
        "tier_section": {1: "A", 2: "B", 3: "C", 4: "E", 5: "D"},
    },
}
SECTION_PATTERN = "physics"


def apply_section_pattern(name):
    """Rebind the section tables for a pattern. 'physics' is the default
    and leaves every table exactly as defined above; 'cbse' swaps D/E."""
    global SECTION_MARKS, SECTION_FORMAT, TIER_SECTION, SECTION_TIER
    global S1_TABLE, S2_TABLE, SECTION_PATTERN
    if name not in SECTION_PATTERNS:
        fail("unknown section pattern %r (physics or cbse)" % name)
    if name == SECTION_PATTERN:
        return
    pat = SECTION_PATTERNS[name]
    SECTION_MARKS = dict(pat["marks"])
    SECTION_FORMAT = {k: list(v) for k, v in pat["format"].items()}
    TIER_SECTION = dict(pat["tier_section"])
    SECTION_TIER = {v: k for k, v in TIER_SECTION.items()}
    S1_TABLE = dict(S1_TABLE)
    S1_TABLE["D"], S1_TABLE["E"] = S1_TABLE["E"], S1_TABLE["D"]
    S2_TABLE = dict(S2_TABLE)
    S2_TABLE["D"], S2_TABLE["E"] = S2_TABLE["E"], S2_TABLE["D"]
    SECTION_PATTERN = name
# Question parts by marks (primary plus siblings).
PARTS = {1: 1, 2: 2, 3: 3, 4: 4, 5: 3}
# Default format fit by inventory source type.
DEFAULT_FORMAT_FIT = {
    "text_fact": ["1M_MCQ", "1M_AR", "2M"],
    "figure": ["1M_MCQ", "2M"],
    "derivation": ["2M", "3M", "5M_LA"],
    "solved_example": ["2M", "3M", "4M_case", "5M_LA"],
    "exercise": ["2M", "3M", "4M_case", "5M_LA"],
    "past_paper": ["1M_MCQ", "1M_AR", "2M", "3M", "4M_case", "5M_LA"],
}

# Default blueprint: CBSE Class 11 Physics Half-Yearly 2026-27, the worked
# example. Cells are (compulsory slots, internal OR slots) per mark tier.
DEFAULT_BLUEPRINT = {
    1: {1: (1, 0), 2: (1, 0), 3: (1, 0), 4: (0, 0), 5: (0, 0)},
    2: {1: (3, 0), 2: (0, 0), 3: (0, 0), 4: (0, 0), 5: (1, 1)},
    3: {1: (1, 0), 2: (0, 0), 3: (1, 1), 4: (0, 0), 5: (1, 1)},
    4: {1: (2, 0), 2: (0, 0), 3: (1, 0), 4: (1, 0), 5: (0, 0)},
    5: {1: (2, 0), 2: (1, 1), 3: (1, 0), 4: (1, 0), 5: (0, 0)},
    6: {1: (2, 0), 2: (1, 0), 3: (1, 0), 4: (0, 0), 5: (1, 1)},
    7: {1: (3, 0), 2: (1, 1), 3: (1, 0), 4: (0, 0), 5: (0, 0)},
    8: {1: (2, 0), 2: (1, 1), 3: (1, 1), 4: (0, 0), 5: (0, 0)},
}
DEFAULT_UNIT_TITLES = {
    1: "Units and Measurements",
    2: "Motion in a Straight Line",
    3: "Motion in a Plane",
    4: "Laws of Motion",
    5: "Work, Energy and Power",
    6: "System of Particles and Rotational Motion",
    7: "Gravitation",
    8: "Mechanical Properties of Solids",
}

BACKTEST = {
    "paper": "CBSE Class 11 Physics Half-Yearly 2026-27, actual paper 30 Nov 2026",
    "global_primaries_and_siblings": "12/41 = 29.3%",
    "global_primaries_only": "11/41 = 26.8%",
    "per_section": "6/41 = 14.6% (v1 pool, 624 items); 4/41 = 9.8% (widened pool, 698 items)",
    "marks_global": "26/97 = 26.8%",
    "ceiling": "32/41 = 78.0% (v1 pool); 39/41 = 95.1% (widened pool, extended truth)",
    "target_75_percent": "not reached",
    "calibration": "The backtest number is an upper bound, not a guarantee "
                   "for a future paper, because the signals and weights were "
                   "selected using this paper. A future paper set by a "
                   "different teacher, or the same teacher with different "
                   "emphasis, will score lower.",
}

HONEST_STATEMENT = (
    "This is a precedence prediction, not a guarantee. What was verified to 100% is: "
    "100% of blueprint slots covered, 100% of scores recomputed and conserved, "
    "100% of stems checked against sources, 100% of classifications double-checked. "
    "No method can guarantee that all 50 stems will appear verbatim on the private exam paper."
)


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def _clip(v):
    return max(0.0, min(1.0, float(v)))


# ---------------------------------------------------------------- hashing
def sha256_hex(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_inputs(paths):
    """SHA-256 for every input path. Returns {basename: hex digest}.
    Keys are basenames, not full paths: a manifest must stay portable
    and must never leak a local directory name (an input path can
    contain a forbidden token such as 'tab10' even when the file
    contents are clean). On a basename collision the parent directory
    name is prepended to disambiguate."""
    out = {}
    for p in paths:
        if not os.path.isfile(p):
            fail("input file not found: %s" % p)
        key = os.path.basename(p)
        if key in out:
            key = os.path.basename(os.path.dirname(p)) + "/" + key
        out[key] = hash_file(p)
        print("input sha256 %s  %s" % (out[key][:16], p))
    return out


# ---------------------------------------------------------------- blueprint
def normalise_blueprint(raw):
    """Accept int or str keys from JSON; return {unit: {tier: (base, or_)}}."""
    bp = {}
    for unit, tiers in raw.items():
        u = int(unit)
        bp[u] = {}
        for tier, cell in tiers.items():
            t = int(tier)
            b, o = int(cell[0]), int(cell[1])
            if b < 0 or o < 0:
                fail("blueprint cell (%s, %s) has a negative slot count" % (u, t))
            bp[u][t] = (b, o)
    return bp


def blueprint_totals(blueprint):
    base = sum(b for tiers in blueprint.values() for b, _ in tiers.values())
    or_slots = sum(o for tiers in blueprint.values() for _, o in tiers.values())
    marks = sum(t * b for tiers in blueprint.values() for t, (b, _) in tiers.items())
    or_marks = sum(t * o for tiers in blueprint.values() for t, (_, o) in tiers.items())
    return {"base_slots": base, "or_slots": or_slots, "total_slots": base + or_slots,
            "base_marks": marks, "or_marks": or_marks, "printed_marks": marks + or_marks}


def validate_blueprint(blueprint, quiet=False):
    """Validate slot counts and section splits. Returns the totals dict."""
    totals = blueprint_totals(blueprint)
    if totals["base_slots"] <= 0:
        fail("blueprint has zero compulsory slots")
    if totals["total_slots"] <= 0:
        fail("blueprint has no slots at all")
    for unit, tiers in sorted(blueprint.items()):
        for tier, (b, o) in sorted(tiers.items()):
            if o > 0 and b == 0:
                fail("blueprint cell (%s, %sM) has OR slots but zero base slots" % (unit, tier))
    if not quiet:
        print("blueprint validated: %d base + %d OR = %d slots, %d base marks, %d printed marks"
              % (totals["base_slots"], totals["or_slots"], totals["total_slots"],
                 totals["base_marks"], totals["printed_marks"]))
    return totals


def cell_capacity(blueprint, unit, tier):
    cell = blueprint.get(unit, {}).get(tier)
    if cell is None:
        return 0
    return cell[0] + cell[1]


# ------------------------------------------------------------------ tokens
STOP = set("the a an of in on for to and or is are was were be by with from at as it its this that which what find derive state prove show calculate given using take".split())


def tokens(s):
    s = (s or "").lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    out = set()
    for t in s.split():
        if t in STOP or len(t) < 3:
            continue
        if t.isdigit():
            continue
        out.add(t)
    return out


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def stem(text):
    """Question stem for similarity: first 200 chars, cut at the OR marker."""
    t = (text or "").split(" OR ")[0]
    return t[:200]

# ------------------------------------------------------------ pool building
def parse_papers(paths):
    """Parse extracted past-paper .txt files.
    Return list of {paper, qno, section, marks, text}.
    paths are .txt extractions, NOT PDFs."""
    out = []
    for pi, path in enumerate(paths, 1):
        txt = open(path, encoding="utf-8", errors="ignore").read()
        # find all SECTION headers with positions
        headers = [(m.start(), m.group(1))
                   for m in re.finditer(r"(?i)section\s*[\-\u2013\u2014]?\s*([A-E])\b", txt)]
        # find all question starts with positions
        starts = [(m.start(), int(m.group(1)))
                  for m in re.finditer(r"(?m)^Q(\d+)\.\s", txt)]
        for idx, (pos, qno) in enumerate(starts):
            end = starts[idx + 1][0] if idx + 1 < len(starts) else len(txt)
            body = txt[pos:end]
            sec = "A"
            for hpos, hsec in headers:
                if hpos < pos:
                    sec = hsec
                else:
                    break
            marks = SECTION_MARKS.get(sec, 1)
            first_line = body.split("\n", 1)[0]
            mm = re.search(r"[\[(](\d+)[\])]\s*$", first_line.strip())
            if mm:
                marks = int(mm.group(1))
            out.append({"paper": pi, "qno": qno, "section": sec,
                        "marks": marks,
                        "text": re.sub(r"\s+", " ", body)[:800]})
    return out


def fact_kind(task):
    """Classify a text-fact task into one of the six fact kinds."""
    t = (task or "").lower()
    if t.startswith("define") or " define " in t or "definition of" in t:
        return "definition"
    if "law of" in t or "law:" in t or (t.startswith("state") and "law" in t):
        return "law"
    if "constant" in t or "value of" in t or "universal" in t:
        return "constant"
    if ("zero" in t or "maximum" in t or "minimum" in t or "centre" in t
            or "center" in t or "at the surface" in t or "independent of" in t):
        return "limiting_value"
    if t.startswith("which") or "distinguish" in t or "only" in t or "pick out" in t:
        return "discrimination"
    return "property"


def task_type_of(item):
    """Task type for the taxonomy, from the inventory type when present."""
    if item.get("task_type"):
        return item["task_type"]
    t = item.get("type", "")
    if t == "derivation":
        return "derivation"
    if t in ("solved_example", "exercise"):
        return "numerical"
    if t == "text_fact":
        return "definition"
    if t == "figure":
        return "graph"
    if t == "past_paper":
        return "case" if item.get("section") == "D" else "numerical"
    return "definition"


def completeness_of(item):
    """Completeness for the taxonomy, from the inventory value when present."""
    if item.get("completeness"):
        return item["completeness"]
    return ("complete" if item.get("numbers") is not None
            or item.get("type") in ("derivation", "text_fact", "figure")
            else "needs_number")


def merge_archetypes(items):
    """Deduplicate by archetype: candidates with the same physics task
    share one archetype id. A supplied archetype_id is kept: it states
    that two candidates are the same task, and overwriting it would let
    both take ranks. Near-duplicates within a chapter merge when
    task-token Jaccard is at least 0.75. The merge is idempotent: the
    original archetype is remembered, so re-running the merge over its
    own output (as the two-pass check does) reaches the same result.
    Returns the merged count."""
    for it in items:
        if "_orig_archetype_id" not in it:
            it["_orig_archetype_id"] = it.get("archetype_id") or it["id"]
        if not it.get("archetype_id"):
            it["archetype_id"] = it["id"]
    by_ch = {}
    for it in items:
        by_ch.setdefault(it["chapter"], []).append(it)
    merged = 0
    for ch, lst in by_ch.items():
        toks = {it["id"]: tokens(it.get("task", "")) for it in lst}
        for i, a in enumerate(lst):
            if a["archetype_id"] != a["_orig_archetype_id"]:
                continue
            for b in lst[i + 1:]:
                if b["archetype_id"] != b["_orig_archetype_id"]:
                    continue
                if b["archetype_id"] == a["archetype_id"]:
                    continue
                if jaccard(toks[a["id"]], toks[b["id"]]) >= 0.75:
                    b["archetype_id"] = a["archetype_id"]
                    merged += 1
    return merged


def normalise_inventory_items(items):
    """Fill taxonomy defaults for inventory items loaded from JSON or
    from the book parser: fact kind, completeness, format fit, task
    type. Then merge near-duplicates into archetypes."""
    for it in items:
        if it.get("type") == "text_fact" and not it.get("fact_kind"):
            it["fact_kind"] = fact_kind(it.get("task", ""))
        it["completeness"] = completeness_of(it)
        if not it.get("format_fit"):
            it["format_fit"] = list(DEFAULT_FORMAT_FIT.get(it.get("type", ""), ["2M", "3M"]))
        it["task_type"] = task_type_of(it)
    merged = merge_archetypes(items)
    return merged


def build_inventory_from_book(text):
    """Bootstrap NCERT inventory from raw book text. This is a
    deterministic bootstrap, not a substitute for the hand-built
    inventory: it enumerates solved examples, numbered exercises, and
    numbered sections (derivation where the section text says derive,
    obtain, or show that; otherwise a text fact). A hand-built
    inventory supplied as JSON in the inputs dir always takes
    precedence over this parser. Returns a list of inventory items."""
    items = []
    # Solved examples: "Example 5.21" headings; the task is the first
    # sentence after the heading, truncated to 300 chars.
    for m in re.finditer(r"Example\s+(\d+)\.(\d+)\b", text):
        ch = int(m.group(1))
        ref = "Example %s.%s" % (m.group(1), m.group(2))
        tail = text[m.end():m.end() + 600]
        tail = re.split(r"Example\s+\d+\.\d+|EXERCISES?", tail, maxsplit=1)[0]
        first = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", tail).strip(), maxsplit=1)
        task = (first[0] if first and first[0] else "Solve Example %s." % ref)[:300]
        nums = re.findall(r"\d+(?:\.\d+)?", task)
        items.append({"id": "B%d-SE-%s" % (ch, ref.replace(" ", "").replace(".", "-")),
                      "chapter": ch, "book_chapter_title": "",
                      "type": "solved_example", "ref": ref, "task": task,
                      "numbers": [float(n) for n in nums] or None,
                      "format_fit": list(DEFAULT_FORMAT_FIT["solved_example"]),
                      "pdf_page": None})
    # Numbered exercises: lines starting with a number and a dot inside
    # an EXERCISES block. A block belongs to the chapter of the nearest
    # preceding section or example heading.
    chapter_marks = [(m.start(), int(m.group(1)))
                     for m in re.finditer(r"Example\s+(\d+)\.\d+", text)]
    chapter_marks += [(m.start(), int(m.group(1)))
                      for m in re.finditer(r"(?m)^(\d+)\.\d+\s+[A-Z]", text)]
    chapter_marks.sort()
    for block in re.finditer(r"EXERCISES?\s*\n(.*?)(?=\n[A-Z][A-Z ]{4,}\n|\Z)", text, flags=re.S):
        body = block.group(1)
        ch = 0
        for pos, c in chapter_marks:
            if pos < block.start():
                ch = c
            else:
                break
        for m in re.finditer(r"(?m)^\s*(\d+)\.\s+(.+)$", body):
            task = re.sub(r"\s+", " ", m.group(2)).strip()[:300]
            if len(task) < 12:
                continue
            nums = re.findall(r"\d+(?:\.\d+)?", task)
            items.append({"id": "B%d-EX-%s" % (ch, m.group(1)),
                          "chapter": ch, "book_chapter_title": "",
                          "type": "exercise", "ref": "Exercise %s" % m.group(1),
                          "task": task,
                          "numbers": [float(n) for n in nums] or None,
                          "format_fit": list(DEFAULT_FORMAT_FIT["exercise"]),
                          "pdf_page": None})
    # Numbered sections: "5.6 Title" headings; derivation when the
    # section text carries derive/obtain/show-that language.
    for m in re.finditer(r"(?m)^(\d+)\.(\d+)\s+([A-Z][^\n]{3,80})$", text):
        ch = int(m.group(1))
        ref = "%s.%s" % (m.group(1), m.group(2))
        title = m.group(3).strip()
        tail = text[m.end():m.end() + 400].lower()
        is_deriv = any(w in tail for w in ("derive", "obtain", "show that", "prove"))
        typ = "derivation" if is_deriv else "text_fact"
        task = ("Derive the result of section %s: %s." % (ref, title) if is_deriv
                else "%s." % title)[:300]
        items.append({"id": "B%d-%s-%s" % (ch, "DR" if is_deriv else "TF", ref.replace(".", "-")),
                      "chapter": ch, "book_chapter_title": "",
                      "type": typ, "ref": ref, "task": task,
                      "numbers": None,
                      "format_fit": list(DEFAULT_FORMAT_FIT[typ]),
                      "pdf_page": None})
    # Drop section items whose chapter never appears in an example or
    # exercise (stray numbers from other matter), and drop exercise
    # items with chapter 0 (no chapter could be fixed from the block).
    known_ch = {it["chapter"] for it in items if it["chapter"]}
    items = [it for it in items
             if it["chapter"] in known_ch or it["type"] == "solved_example"]
    # Deduplicate by id, keeping the first occurrence.
    seen = set()
    out = []
    for it in items:
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        out.append(it)
    return out


def load_inventory(inputs_dir):
    """Load the NCERT inventory from an inputs dir. Inventory JSON files
    (ncert_inventory_*.json) take precedence; otherwise the raw book
    text (ncert_book.txt) is parsed by the bootstrap parser. Returns
    (items, source_label)."""
    inv_files = sorted(glob_mod.glob(os.path.join(inputs_dir, "ncert_inventory_*.json")))
    if inv_files:
        items = []
        for fn in inv_files:
            items.extend(json.load(open(fn, encoding="utf-8")))
        return items, "inventory JSON: %s" % ", ".join(os.path.basename(f) for f in inv_files)
    book_path = os.path.join(inputs_dir, "ncert_book.txt")
    if os.path.isfile(book_path):
        text = open(book_path, encoding="utf-8", errors="ignore").read()
        return build_inventory_from_book(text), "bootstrap parse of ncert_book.txt"
    fail("inputs dir %s holds no ncert_inventory_*.json and no ncert_book.txt"
         % inputs_dir)


def build_pool(inventory_items, papers):
    """Pool = NCERT inventory plus past-paper questions as candidates.
    Past-paper questions get a chapter from the keyword classifier
    (best Jaccard against inventory chapter profiles) and a format fit
    from their section. The archetype merge then runs over the full
    pool, so a past-paper question that is the same physics task as an
    inventory item shares that item's archetype id."""
    pool = list(inventory_items)
    profiles = {}
    by_ch = {}
    for it in inventory_items:
        by_ch.setdefault(it["chapter"], []).append(it)
    for ch, lst in by_ch.items():
        tk = set()
        for it in lst:
            tk |= tokens(it.get("task", ""))
        profiles[ch] = tk
    pp_items = []
    for q in papers:
        qt = tokens(q["text"])
        best_ch, best_j = None, -1.0
        for ch, tk in profiles.items():
            j = jaccard(qt, tk)
            if j > best_j:
                best_ch, best_j = ch, j
        sec = q["section"]
        pp_items.append({
            "id": "P%d-Q%02d" % (q["paper"], q["qno"]),
            "chapter": best_ch, "book_chapter_title": "",
            "type": "past_paper", "ref": "Paper %d Q%d" % (q["paper"], q["qno"]),
            "task": q["text"][:300], "numbers": None,
            "format_fit": list(SECTION_FORMAT[sec]),
            "pdf_page": None, "archetype_id": "P%d-Q%02d" % (q["paper"], q["qno"]),
            "completeness": "complete", "fact_kind": "not_applicable",
            "task_type": "case" if sec == "D" else "numerical",
            "paper": q["paper"], "qno": q["qno"], "section": sec,
            "marks": q["marks"], "chapter_jaccard": round(best_j, 3)})
    pool.extend(pp_items)
    merge_archetypes(pool)
    return pool, len(pp_items)


def parse_bank(path):
    """Parse a question-bank text into question stems. The bank's own
    questions are labelled Q01. [ ... ] to Q216. [ ... ]; each
    question's text runs from its label to the next label. The stem
    (first 200 chars) is the question prose."""
    txt = open(path, encoding="utf-8", errors="ignore").read()
    parts = re.split(r"(?m)^Q(\d+)\.\s*\[", txt)
    out = []
    for i in range(1, len(parts) - 1, 2):
        body = re.sub(r"\s+", " ", parts[i + 1]).strip()
        if len(body) > 40:
            out.append({"rank": int(parts[i]), "text": body[:600]})
    return out


def bank_ids_for(pool, bank, thresh=0.20):
    """Pool item id -> best (lowest) bank rank it appears at.
    The bank ranks questions 1-216; a top-ranked bank question is a
    stronger anchor than a rank-200 one."""
    bank_toks = [(q["rank"], tokens(stem(q["text"]))) for q in bank]
    ranks = {}
    for it in pool:
        it_t = tokens(stem(it.get("task", "")))
        best = None
        for rank, bt in bank_toks:
            if jaccard(it_t, bt) >= thresh:
                if best is None or rank < best:
                    best = rank
        if best is not None:
            ranks[it["id"]] = best
    return ranks


def bank_s5(rank):
    """Graded bank anchor: top-25 bank questions anchor hardest."""
    if rank is None:
        return 0.6
    if rank <= 25:
        return 1.0
    if rank <= 50:
        return 0.9
    if rank <= 100:
        return 0.8
    return 0.7


def paper_refs_for(item, papers, thresh=0.25):
    """Propose past-paper matches by token similarity on the stem.
    Stem-only similarity with threshold 0.25 keeps the true matches
    (0.27-0.36) and drops weak false positives (0.21)."""
    it = tokens(stem(item.get("task", "")))
    refs = []
    for q in papers:
        qt = tokens(stem(q["text"]))
        j = jaccard(it, qt)
        if j >= thresh:
            refs.append((q["paper"], q["qno"], round(j, 2)))
    refs.sort(key=lambda r: -r[2])
    return refs[:3]


# ------------------------------------------------------------------ scoring
def s3_value(item, section):
    """Format fit: 1.0 native, recast value, or 0.0 ineligible."""
    fmt = set(SECTION_FORMAT[section])
    fit = set(item.get("format_fit") or [])
    if fmt & fit:
        return 1.0
    best = 0.0
    for f in fmt:
        best = max(best, RECAST.get(f, {}).get(item.get("type", ""), 0.0))
    return best


def effective_weights(section, weights=None):
    """Signal weights for a slot. For non-1M slots the S6 weight moves
    to S1 (S1 40.00, S6 0.00); the weights still sum to 100.00."""
    w = dict(WEIGHTS) if weights is None else dict(weights)
    if section != "A":
        w["S1"] += w["S6"]
        w["S6"] = 0.0
    return w


def setter_points(s_values, section, weights=None, n1_weight=None):
    """Points per signal: pts_s = round(W_s * s_s, 2). The score is the
    sum of the rounded points, never round(unrounded, 2). The base
    signals S1 to S7 are always present; N1 is included when the s
    values carry it, at the frozen weight 2.00 unless overridden
    (sensitivity only)."""
    w = effective_weights(section, weights)
    pts = {k: round(w[k] * _clip(s_values[k]), 2) for k in SIGNAL_KEYS}
    if "N1" in s_values:
        nw = FROZEN_SIGNALS["N1"] if n1_weight is None else n1_weight
        pts["N1"] = round(nw * _clip(s_values["N1"]), 2)
    return pts


def setter_score(s_values, section, weights=None, n1_weight=None):
    """setter_score = sum of round(W_s * s_s, 2) over the base signals,
    plus the N1 points when the s values carry N1."""
    return round(sum(setter_points(s_values, section, weights, n1_weight).values()), 2)


def unrounded_setter(s_values, section, weights=None, n1_weight=None):
    w = effective_weights(section, weights)
    total = sum(w[k] * _clip(s_values[k]) for k in SIGNAL_KEYS)
    if "N1" in s_values:
        nw = FROZEN_SIGNALS["N1"] if n1_weight is None else n1_weight
        total += nw * _clip(s_values["N1"])
    return total


def score_item(item, section, ctx, jitter=None, weights=None, n1_weight=None):
    """Return (setter_score, points dict, s-values dict). The score is
    the v2 total: base signals S1 to S7 plus N1 cluster richness at the
    frozen weight 2.00. ctx is a Context (paper refs, bank ranks, N1
    clusters). jitter is an optional {signal: delta} applied to the
    base s values before weighting (sensitivity and fuzz only; the base
    run passes none). N1 is a deterministic cluster feature and is
    never jittered."""
    paper_refs = ctx.refs.get(item.get("id"), [])
    bank_ids = ctx.bank_ids
    src = item.get("type", "")
    # map inventory type to S1 source key
    src_key = {"solved_example": "ncert_solved_example",
               "exercise": "ncert_exercise",
               "derivation": "ncert_derivation",
               "text_fact": "ncert_text_fact",
               "figure": "ncert_figure"}.get(src, "past_paper")
    s1 = S1_TABLE[section].get(src_key, 0.3)
    n_papers = len({r[0] for r in paper_refs})
    s2 = S2_TABLE[section].get(min(n_papers, 3), 0.5)
    s3 = s3_value(item, section)
    # S4 rotation: the setter repeats famous items from all three
    # papers, so recency barely matters. Near-flat.
    in_p3 = any(r[0] == 3 for r in paper_refs)
    in_p2 = any(r[0] == 2 for r in paper_refs)
    in_p1 = any(r[0] == 1 for r in paper_refs)
    n_in = sum([in_p1, in_p2, in_p3])
    if n_in == 0:
        s4 = 1.0
    elif n_in == 1:
        s4 = 0.9
    elif n_in == 2:
        s4 = 0.8
    else:
        s4 = 0.7
    # S5 bank anchor, graded by the bank rank (see bank_s5). bank_ids is
    # a dict id -> best rank here.
    s5 = bank_s5(bank_ids.get(item.get("id")) if isinstance(bank_ids, dict)
                 else (1.0 if item.get("id") in bank_ids else 0.6))
    # S6 fact kind (1M only; weight moves to S1 otherwise)
    if section == "A":
        s6 = S6_TABLE.get(item.get("fact_kind", "property"), 0.7)
    else:
        s6 = 0.0
    s7 = {"complete": 1.0, "needs_number": 0.6, "fragment": 0.3}.get(
        item.get("completeness", "complete"), 0.6)
    s_values = {"S1": s1, "S2": s2, "S3": s3, "S4": s4,
                "S5": s5, "S6": s6, "S7": s7}
    if jitter:
        s_values = {k: _clip(v + jitter.get(k, 0.0)) for k, v in s_values.items()}
    s_values["N1"] = ctx.n1_value(item)
    pts = setter_points(s_values, section, weights, n1_weight)
    total = round(sum(pts.values()), 2)
    return total, pts, s_values


def section_key(item):
    """NCERT section an item belongs to. It defines the N1 cluster:
    items sharing a (chapter, section key) form one cluster.
    '5.6' -> '5.6'; 'Example 5.21' -> '5.21'; 'Fig. 5.1' -> '5.1';
    'Summary 2' -> 'Summary'; 'Points to Ponder 6' -> 'Points to Ponder'."""
    ref = (item.get("ref") or "").strip()
    m = re.match(r"^(\d+\.\d+(?:\.\d+)?)", ref)
    if m:
        return m.group(1)
    m = re.match(r"^(?:Example|Exercise|Fig\.|Table)\s+(\d+\.\d+)", ref)
    if m:
        return m.group(1)
    return ref.split(" ")[0] if ref else "?"


class Context:
    """Feature context for the v2 signals, computed once per run from
    the pool plus the paper refs and bank ranks. Only N1 (cluster
    richness) is active in the frozen mechanism; the dropped signals
    are documented in DROPPED_SIGNALS with their ablation reasons.
    The bank is an input (bank_ids), never a hard-coded path: v1 lost
    its S5 bank signal silently whenever /tmp/kvbank.txt was wiped,
    because the standalone scorer read the bank only from /tmp."""

    def __init__(self, pool, refs, bank_ids):
        self.pool = pool
        self.by_id = {it["id"]: it for it in pool}
        self.toks = {it["id"]: tokens(it.get("task", "")) for it in pool}
        self.refs = refs
        self.bank_ids = bank_ids
        self.subtopic = {it["id"]: section_key(it) for it in pool}
        # N1 cluster size: NCERT items sharing (chapter, subtopic).
        # Past-paper questions are not NCERT items and do not cluster.
        cluster = defaultdict(list)
        for it in pool:
            if it["type"] == "past_paper":
                continue
            cluster[(it["chapter"], self.subtopic[it["id"]])].append(it["id"])
        self.cluster_size = {i: len(v) for (ch, sk), v in cluster.items()
                             for i in v}

    def n1_value(self, item):
        """Cluster richness in [0, 1]: min(cluster size, 8) / 8."""
        return min(self.cluster_size.get(item["id"], 1), 8) / 8.0

# ------------------------------------------------------------ classification
CLASSIFICATION_FIELDS = (
    "chapter", "chapter_title", "source", "fact_kind", "format_fit",
    "task_type", "archetype_id", "paper_refs", "completeness", "ref",
    "section_key",
)


def make_classification_record(candidate, paper_refs, unit_titles=None):
    """Build the full classification record for one candidate. No field
    may be blank: a blank field is a defect, not a judgement call.
    fact_kind is 'not_applicable' for non-text-fact items; paper_refs
    may be an empty list (the item appears in no past paper)."""
    titles = unit_titles or {}
    chapter_title = (titles.get(candidate["chapter"], "")
                     or candidate.get("book_chapter_title", "")
                     or "Chapter %d" % candidate["chapter"])
    rec = {
        "chapter": candidate["chapter"],
        "chapter_title": chapter_title,
        "source": candidate.get("type", ""),
        "fact_kind": candidate.get("fact_kind", "not_applicable") or "not_applicable",
        "format_fit": list(candidate.get("format_fit") or []),
        "task_type": task_type_of(candidate),
        "archetype_id": candidate.get("archetype_id", candidate["id"]),
        "paper_refs": [[p, q, j] for (p, q, j) in (paper_refs or [])],
        "completeness": completeness_of(candidate),
        "ref": candidate.get("ref", ""),
        "section_key": section_key(candidate),
    }
    blanks = [f for f in CLASSIFICATION_FIELDS
              if rec[f] in ("", None, [], 0) and f not in ("paper_refs",)]
    if blanks:
        fail("classification record for %s has blank fields: %s"
             % (candidate.get("id"), ", ".join(blanks)))
    return rec


def second_pass_classification(candidate, pool):
    """Independent second pass: re-run the archetype merge over the
    candidate's chapter, recompute the fact kind from the task text,
    and recompute the NCERT section key from the ref, with the
    first-pass values hidden. Returns (archetype_id, fact_kind,
    section_key)."""
    chapter_items = [it for it in pool if it.get("chapter") == candidate["chapter"]]
    fresh = [dict(it) for it in chapter_items]
    merge_archetypes(fresh)
    by_id = {it["id"]: it for it in fresh}
    arch2 = by_id[candidate["id"]]["archetype_id"]
    if candidate.get("type") == "text_fact":
        kind2 = fact_kind(candidate.get("task", ""))
    else:
        kind2 = candidate.get("fact_kind", "not_applicable") or "not_applicable"
    return arch2, kind2, section_key(candidate)


def two_pass_check(records, pool):
    """Run the second pass over every selected record. Returns
    (agreement_rate, disagreements list). A disagreement the sources
    cannot resolve is a STOP defect, so disagreements are returned,
    never silently dropped."""
    by_id = {it["id"]: it for it in pool}
    disagreements = []
    for rec in records:
        cand = by_id[rec["candidate_id"]]
        arch2, kind2, key2 = second_pass_classification(cand, pool)
        cls = rec["classification"]
        if (arch2 != cls["archetype_id"] or kind2 != cls["fact_kind"]
                or key2 != cls["section_key"]):
            disagreements.append({"rank": rec.get("precedence_rank"),
                                  "candidate_id": rec["candidate_id"],
                                  "first_archetype": cls["archetype_id"],
                                  "second_archetype": arch2,
                                  "first_fact_kind": cls["fact_kind"],
                                  "second_fact_kind": kind2,
                                  "first_section_key": cls["section_key"],
                                  "second_section_key": key2})
    rate = 1.0 - (len(disagreements) / max(1, len(records)))
    return round(rate, 4), disagreements


def attach_classification(records, pool, refs, unit_titles=None):
    by_id = {it["id"]: it for it in pool}
    for r in records:
        cand = by_id[r["candidate_id"]]
        r["classification"] = make_classification_record(
            cand, refs.get(r["candidate_id"], []), unit_titles)
    return records


# ------------------------------------------------------------------ selection
def topic_of(item):
    """Human-readable topic for a record: the inventory ref, else the
    first words of the task."""
    if item.get("ref"):
        return item["ref"]
    words = (item.get("task", "") or "").split()
    return " ".join(words[:8])


def display_format(item, section):
    """Display format for a record in a section. An explicit item
    format wins; otherwise the section decides. Section A keeps the
    MCQ / Assertion-Reason distinction from the candidate's fit."""
    if item.get("format") in ("MCQ", "Assertion-Reason", "short answer",
                              "long answer", "case study"):
        return item["format"]
    if section == "A":
        fit = set(item.get("format_fit") or [])
        if fit == {"1M_AR"}:
            return "Assertion-Reason"
        return "MCQ"
    if section in ("B", "C"):
        return "short answer"
    # D/E follow the section pattern: the 4M case-study section shows
    # "case study" and the 5M long-answer section shows "long answer".
    return "case study" if "4M_case" in SECTION_FORMAT[section] else "long answer"


# ------------------------------------------------------------ selection (v2)
def blueprint_cells(blueprint):
    """Blueprint as {chapter: {section: (main_slots, or_slots)}}.
    The tier-keyed blueprint maps through TIER_SECTION, so the cbse
    section pattern (D 5M LA, E 4M case) is honoured here too."""
    cells = {}
    for ch, tiers in blueprint.items():
        cells[ch] = {}
        for tier, (b, o) in tiers.items():
            cells[ch][TIER_SECTION[tier]] = (b, o)
    return cells


def cell_list(blueprint):
    """All blueprint cells in construction order: section E, D, C, B,
    A, chapter ascending, MAIN before OR. A setter builds the paper
    from the long questions down to the 1M facts."""
    cells = blueprint_cells(blueprint)
    out = []
    for section in "EDCBA":
        for ch in sorted(cells):
            main_n, or_n = cells[ch].get(section, (0, 0))
            for role, count in (("MAIN", main_n), ("OR_TWIN", or_n)):
                for _ in range(count):
                    out.append({"chapter": ch, "section": section,
                                "slot_role": role,
                                "marks": SECTION_MARKS[section]})
    return out


def objective(records, ctx, scores, div_bonus, or_bonus):
    """Total objective of a slate of primary records.
    F = sum of item scores + D * (distinct subtopics covered per
    chapter) + O * (OR picks complementary to their MAIN twin).
    records: lightweight dicts with chapter, section, slot_role,
    candidate_id. scores: {(id, section): total}. D and O are frozen
    at 0.0, so the objective is the sum of the item scores; the terms
    stay in the code so a future ablation can re-open them without
    rewriting selection."""
    total = sum(scores[(r["candidate_id"], r["section"])] for r in records)
    if div_bonus:
        seen = defaultdict(set)
        for r in records:
            seen[r["chapter"]].add(ctx.subtopic[r["candidate_id"]])
        total += div_bonus * sum(len(v) for v in seen.values())
    if or_bonus:
        mains = {(r["chapter"], r["section"]): r for r in records
                 if r["slot_role"] == "MAIN"}
        for r in records:
            if r["slot_role"] != "OR_TWIN":
                continue
            m = mains.get((r["chapter"], r["section"]))
            if m is None:
                continue
            mi = ctx.by_id[m["candidate_id"]]
            oi = ctx.by_id[r["candidate_id"]]
            if oi.get("type") == mi.get("type"):
                continue
            if abs(scores[(r["candidate_id"], r["section"])]
                   - scores[(m["candidate_id"], m["section"])]) <= 15.0:
                total += or_bonus
    return round(total, 2)


def _local_search(records, pool, ctx, scores, s3map, div_bonus, or_bonus):
    """Swap improvement: for each cell in fixed order, try every eligible
    unused candidate as a replacement; accept the best swap that raises
    the objective; repeat until no improving swap exists (local optimum)
    or 10 passes. Deterministic. On the frozen physics pool the greedy
    slate is already a local optimum, so this changes nothing there;
    it stays as a guarantee, not as a source of gain. A swap clears
    the format_fallback flag, because every swap-in is format-eligible."""
    by_chapter = defaultdict(list)
    for it in pool:
        by_chapter[it["chapter"]].append(it)
    for _pass in range(10):
        improved = False
        cur_obj = objective(records, ctx, scores, div_bonus, or_bonus)
        for idx, rec in enumerate(records):
            ch, section = rec["chapter"], rec["section"]
            used_arch = {r["archetype_id"] for j, r in enumerate(records)
                         if j != idx}
            used_ids = {r["candidate_id"] for j, r in enumerate(records)
                        if j != idx}
            best = None
            for it in by_chapter[ch]:
                arch = it.get("archetype_id", it["id"])
                if arch in used_arch or it["id"] in used_ids:
                    continue
                if it["id"] == rec["candidate_id"]:
                    continue
                if s3map[(it["id"], section)] <= 0:
                    continue
                trial = list(records)
                new_rec = dict(rec)
                new_rec.update({"candidate_id": it["id"],
                                "archetype_id": arch,
                                "setter_score": scores[(it["id"], section)],
                                "source": it.get("type"),
                                "task": it.get("task"),
                                "paper_refs": ctx.refs.get(it["id"], []),
                                "format_fallback": False})
                trial[idx] = new_rec
                val = objective(trial, ctx, scores, div_bonus, or_bonus)
                if best is None or val > best[0] or (
                        val == best[0] and it["id"] < best[1]["id"]):
                    best = (val, it, new_rec)
            if best is not None and best[0] > cur_obj + 1e-9:
                records[idx] = best[2]
                cur_obj = best[0]
                improved = True
        if not improved:
            break
    return records


def attach_siblings_v2(records, pool, ctx, used):
    """Fill multi-part questions: for a primary of m marks, PARTS[m]-1
    siblings from the same chapter, different archetype, topically
    closest to the primary by task-token Jaccard (the v1 rule, held
    fixed through the v2 ablation). used already holds every primary
    id and archetype; siblings are added to it as they are picked."""
    by_id = ctx.by_id
    for rec in records:
        need = PARTS.get(rec["marks"], 1) - 1
        if need <= 0:
            continue
        primary = by_id[rec["candidate_id"]]
        pt = ctx.toks[primary["id"]]
        cands = []
        for it in pool:
            if it.get("chapter") != rec["chapter"]:
                continue
            arch = it.get("archetype_id", it["id"])
            if arch in used or it["id"] in used:
                continue
            j = jaccard(pt, ctx.toks[it["id"]])
            cands.append((j, it))
        cands.sort(key=lambda r: (-r[0], r[1]["id"]))
        for _j, it in cands[:need]:
            arch = it.get("archetype_id", it["id"])
            used.add(it["id"])
            used.add(arch)
            rec["sibling_ids"].append(it["id"])
            rec["sibling_tasks"].append(it.get("task"))
    return records


def select(pool, ctx, blueprint, unit_titles=None,
           weights=None, jitter=None, n1_weight=None, quiet=False):
    """Select one primary per blueprint cell by constrained optimization,
    then attach sibling parts, then RESERVE ranks to the minimum.

    The optimization (SETTER v2): maximize F(slate) = sum of item
    scores + D * distinct subtopics per chapter + O * complementary OR
    picks, subject to C1 exactly one primary per blueprint cell (so
    chapter marks equal the blueprint exactly), C2 no archetype twice
    across primaries and siblings, C3 an OR pick's archetype differs
    from its MAIN twin (implied by C2), C4 a primary must be
    format-eligible (S3 > 0) unless no eligible candidate exists in
    the chapter (that fallback is flagged in the record as
    format_fallback), C5 chapter marks equal the blueprint exactly
    (implied by C1). Solved by deterministic greedy construction in
    cell order E, D, C, B, A, chapter ascending, MAIN before OR, each
    pick maximizing the marginal objective gain, tie-broken by (score
    desc, id asc); then swap local search to a local optimum. No
    randomness. D and O are frozen at 0.0, so the greedy pick is the
    highest-scoring eligible candidate in the cell.

    Returns the ranked record list (dicts carry classification fields,
    points, setter_score, selection score, final score, rank,
    slot_role). The final score is min(100.00, setter_score)."""
    totals = validate_blueprint(blueprint, quiet=quiet)
    if weights is None:
        assert abs(sum(WEIGHTS.values()) - 100.0) < 1e-9, "weights must sum to 100.00"
    titles = unit_titles or {}
    pool_index = {it["id"]: i for i, it in enumerate(pool)}
    by_id = {it["id"]: it for it in pool}
    # score every candidate once per section it could serve; resolve the
    # jitter spec to per-candidate dicts once, not once per candidate
    if jitter and any(isinstance(k, tuple) for k in jitter):
        jit_by_id = defaultdict(dict)
        for (cid, sig), d in jitter.items():
            jit_by_id[cid][sig] = d
    elif jitter:
        jit_by_id = {it["id"]: dict(jitter) for it in pool}
    else:
        jit_by_id = {}
    scored = {}
    s3map = {}
    for it in pool:
        jit = jit_by_id.get(it["id"])
        for section in "ABCDE":
            scored[(it["id"], section)] = score_item(
                it, section, ctx, jitter=jit, weights=weights,
                n1_weight=n1_weight)
            s3map[(it["id"], section)] = s3_value(it, section)
    scores = {(cid, sec): tot
              for (cid, sec), (tot, _pts, _svals) in scored.items()}
    by_chapter = defaultdict(list)
    for it in pool:
        by_chapter[it["chapter"]].append(it)
    # greedy construction in cell order
    used_arch = set()
    used_ids = set()
    primaries = []
    main_idx_by_cell = {}
    for cell in cell_list(blueprint):
        ch, section, role = cell["chapter"], cell["section"], cell["slot_role"]
        cands = []
        for it in by_chapter[ch]:
            arch = it.get("archetype_id", it["id"])
            if arch in used_arch or it["id"] in used_ids:
                continue
            if s3map[(it["id"], section)] <= 0:
                continue
            cands.append(it)
        fallback = False
        if not cands:
            # no format-eligible candidate: take the best of the
            # chapter regardless of format and flag it
            for it in by_chapter[ch]:
                arch = it.get("archetype_id", it["id"])
                if arch in used_arch or it["id"] in used_ids:
                    continue
                cands.append(it)
            fallback = True
        if not cands:
            continue
        best = None
        for it in cands:
            trial = primaries + [{"chapter": ch, "section": section,
                                  "slot_role": role,
                                  "candidate_id": it["id"]}]
            gain = objective(trial, ctx, scores, FROZEN_D, FROZEN_O)
            gain -= objective(primaries, ctx, scores, FROZEN_D, FROZEN_O)
            key = (gain, scores[(it["id"], section)])
            if best is None or key > best[0] or (
                    key == best[0] and it["id"] < best[1]["id"]):
                best = (key, it)
        it = best[1]
        arch = it.get("archetype_id", it["id"])
        used_arch.add(arch)
        used_ids.add(it["id"])
        tier = SECTION_TIER[section]
        paired = main_idx_by_cell.get((ch, tier)) if role == "OR_TWIN" else None
        primaries.append({"chapter": ch, "section": section,
                          "slot_role": role,
                          "marks": SECTION_MARKS[section],
                          "candidate_id": it["id"], "archetype_id": arch,
                          "setter_score": scores[(it["id"], section)],
                          "source": it.get("type"), "task": it.get("task"),
                          "paper_refs": ctx.refs.get(it["id"], []),
                          "sibling_ids": [], "sibling_tasks": [],
                          "format_fallback": fallback,
                          "paired_main_cand_idx": paired})
        if role == "MAIN":
            main_idx_by_cell[(ch, tier)] = pool_index[it["id"]]
    primaries = _local_search(primaries, pool, ctx, scores, s3map,
                              FROZEN_D, FROZEN_O)
    used = set(used_ids) | set(used_arch)
    primaries = attach_siblings_v2(primaries, pool, ctx, used)

    def _record(lite, tot, pts, svals, paired_main):
        it = by_id[lite["candidate_id"]]
        ch = it["chapter"]
        section = lite["section"]
        return {
            "cand_idx": pool_index[it["id"]],
            "candidate_id": it["id"],
            "chapter": ch,
            "unit": ch,
            "unit_title": titles.get(ch, ""),
            "topic": topic_of(it),
            "section": section,
            "exam_section": section,
            "marks": SECTION_MARKS[section],
            "target_m": SECTION_MARKS[section],
            "slot_role": lite["slot_role"],
            "format": display_format(it, section),
            "source": it.get("type", ""),
            "task": it.get("task", ""),
            "ref": it.get("ref", ""),
            "fact_kind": it.get("fact_kind", "not_applicable") or "not_applicable",
            "task_type": task_type_of(it),
            "completeness": completeness_of(it),
            "format_fit": list(it.get("format_fit") or []),
            "archetype_id": it.get("archetype_id", it["id"]),
            "paper_refs": ctx.refs.get(it["id"], []),
            "s_values": {k: round(float(v), 4) for k, v in svals.items()},
            "points_breakdown": pts,
            "setter_score": tot,
            "unrounded_setter": round(unrounded_setter(svals, section, weights, n1_weight), 4),
            "selection_score": round(tot, 2),
            "final_score": round(min(100.0, tot), 2),
            "sibling_ids": list(lite["sibling_ids"]),
            "sibling_tasks": list(lite["sibling_tasks"]),
            "format_fallback": lite["format_fallback"],
            "paired_main_cand_idx": paired_main,
        }

    selected = []
    for lite in primaries:
        tot, pts, svals = scored[(lite["candidate_id"], lite["section"])]
        selected.append(_record(lite, tot, pts, svals,
                                lite["paired_main_cand_idx"]))

    # RESERVE ranks to reach the minimum ranked count. Reserves are the
    # highest-scoring next candidates by best-section SETTER score, with
    # distinct archetypes from the selected slate and from each other.
    target = max(MIN_RANKED, len(selected))
    remaining = []
    for idx, it in enumerate(pool):
        if it["id"] in used or it.get("archetype_id", it["id"]) in used:
            continue
        best = None
        for section in "ABCDE":
            tot, pts, svals = scored[(it["id"], section)]
            unr = unrounded_setter(svals, section, weights, n1_weight)
            key = (tot, unr)
            if best is None or key > best[0]:
                best = (key, section, tot, pts, svals)
        remaining.append((best[0][0], best[0][1], idx, it, best))
    remaining.sort(key=lambda r: (-r[0], -r[1], r[3]["id"]))
    for _, _, idx, it, best in remaining:
        if len(selected) >= target:
            break
        if it["id"] in used or it.get("archetype_id", it["id"]) in used:
            continue
        _, section, tot, pts, svals = best
        lite = {"chapter": it["chapter"], "section": section,
                "slot_role": "RESERVE", "marks": SECTION_MARKS[section],
                "candidate_id": it["id"],
                "archetype_id": it.get("archetype_id", it["id"]),
                "sibling_ids": [], "sibling_tasks": [],
                "format_fallback": False, "paired_main_cand_idx": None}
        rec = _record(lite, tot, pts, svals, None)
        rec["precedence_rank"] = len(selected) + 1
        rec["exam_q_label"] = "RESERVE-%02d" % rec["precedence_rank"]
        rec["paired_rank"] = None
        selected.append(rec)
        used.add(it["id"])
        used.add(it.get("archetype_id", it["id"]))

    _assign_ranks(selected)
    _assign_exam_labels(selected, blueprint)
    for r in selected:
        if r["slot_role"] == "RESERVE":
            r["exam_q_label"] = "RESERVE-%02d" % r["precedence_rank"]
    selected.sort(key=lambda r: r["precedence_rank"])
    return selected


def _assign_ranks(records):
    # Rank order: selection score first, then unrounded SETTER score,
    # then signal 1 points, then signal 2 points, then candidate id.
    # No rounded tie stands.
    records.sort(key=lambda r: (-r["selection_score"], -r["unrounded_setter"],
                                -r["points_breakdown"]["S1"],
                                -r["points_breakdown"]["S2"],
                                r["candidate_id"]))
    for i, rec in enumerate(records, 1):
        rec["precedence_rank"] = i
    rank_by_cand = {rec["cand_idx"]: rec["precedence_rank"] for rec in records}
    for rec in records:
        if rec["slot_role"] == "OR_TWIN":
            m_rank = rank_by_cand[rec["paired_main_cand_idx"]]
            rec["paired_rank"] = m_rank
            main_rec = next(x for x in records if x["precedence_rank"] == m_rank)
            main_rec["paired_rank"] = rec["precedence_rank"]
        elif "paired_rank" not in rec:
            rec["paired_rank"] = None


SECTION_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}


def _assign_exam_labels(records, blueprint):
    # Exam-slot order is SECTION order, not mark-tier order: Section D
    # (5M long answers) precedes Section E (4M case studies) in a CBSE
    # paper, so sorting by tier would number the 4M case studies Q32-34
    # and the 5M long answers Q35-38. The record's own exam_section
    # decides; a record without one falls back to its mark tier.
    mains = [r for r in records if r["slot_role"] == "MAIN"]
    mains.sort(key=lambda r: (SECTION_ORDER.get(r.get("exam_section") or "",
                                                99 + r["target_m"]),
                              1 if r.get("format") == "Assertion-Reason" else 0,
                              r["unit"], -r["selection_score"]))
    q_map = {}
    for q_idx, r in enumerate(mains, 1):
        label = "Q%02d" % q_idx
        r["exam_q_label"] = label
        q_map[r["precedence_rank"]] = label
    for r in records:
        if r["slot_role"] == "OR_TWIN":
            r["exam_q_label"] = "%s (OR)" % q_map[r["paired_rank"]]


# ------------------------------------------------------------- writers
def write_manifest(records, path, meta):
    """Write the manifest JSON. meta carries input hashes, blueprint
    totals, weights, signal tables, backtest numbers, and run info.
    Deterministic key order."""
    totals = blueprint_totals(meta["blueprint"])
    manifest = {
        "schema": "exam-predictor-manifest/3",
        "meta": {
            "exam": meta.get("exam", ""),
            "subject": meta.get("subject", ""),
            "class": meta.get("class", ""),
            "year": meta.get("year", 0),
            "mechanism": "SETTER",
            "mechanism_version": "v2",
            "frozen_signals": [[k, FROZEN_SIGNALS[k]] for k in sorted(FROZEN_SIGNALS)],
            "frozen_diversity_D": FROZEN_D,
            "frozen_or_complement_O": FROZEN_O,
            "section_pattern": meta.get("section_pattern", SECTION_PATTERN),
            "input_sha256": meta.get("input_sha256", {}),
            "blueprint": {str(u): {str(t): list(c) for t, c in tiers.items()}
                          for u, tiers in meta["blueprint"].items()},
            "blueprint_totals": totals,
            "weights": [[k, WEIGHTS[k]] for k in SIGNAL_KEYS],
            "s1_table": S1_TABLE,
            "s2_table": {sec: {str(n): v for n, v in tbl.items()}
                         for sec, tbl in S2_TABLE.items()},
            "s6_table": S6_TABLE,
            "recast": RECAST,
            "backtest": BACKTEST,
            "rng_seed": RNG_SEED,
            "min_ranked": MIN_RANKED,
            "honest_statement": HONEST_STATEMENT,
        },
        "records": records,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    print("manifest written: %s (%d records)" % (path, len(records)))
    return manifest


def write_audit_csv(records, path):
    """Candidate audit CSV: one row per ranked record with every s value,
    every point value, SETTER score, selection score, and final score."""
    fields = ["precedence_rank", "exam_q_label", "slot_role", "unit", "unit_title",
              "topic", "source", "fact_kind", "task_type", "archetype_id",
              "format", "mark_tier", "exam_section", "completeness", "ref"]
    fields += ["s_%s" % k for k in SIGNAL_KEYS] + ["s_N1"]
    fields += ["pts_%s" % k for k in SIGNAL_KEYS] + ["pts_N1"]
    fields += ["setter_score", "selection_score",
               "final_score", "paired_rank", "sibling_ids"]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in records:
            row = {k: r.get(k, "") for k in fields[:15]}
            row["mark_tier"] = r.get("target_m", "")
            for k in SIGNAL_KEYS:
                row["s_%s" % k] = r["s_values"].get(k, "")
                row["pts_%s" % k] = r["points_breakdown"].get(k, "")
            row["s_N1"] = r["s_values"].get("N1", "")
            row["pts_N1"] = r["points_breakdown"].get("N1", "")
            row["setter_score"] = r["setter_score"]
            row["selection_score"] = r["selection_score"]
            row["final_score"] = r["final_score"]
            row["paired_rank"] = r.get("paired_rank", "")
            row["sibling_ids"] = ";".join(r.get("sibling_ids", []))
            w.writerow(row)
    print("audit CSV written: %s (%d rows)" % (path, len(records)))


def check_manifest_conservation(manifest):
    """Conservation checks on a manifest dict. Returns a list of defects
    (empty means PASS)."""
    defects = []
    records = manifest["records"]
    totals = manifest["meta"]["blueprint_totals"]
    mains = [r for r in records if r["slot_role"] == "MAIN"]
    ors = [r for r in records if r["slot_role"] == "OR_TWIN"]
    if len(mains) != totals["base_slots"]:
        defects.append("MAIN count %d, expected %d" % (len(mains), totals["base_slots"]))
    if len(ors) != totals["or_slots"]:
        defects.append("OR count %d, expected %d" % (len(ors), totals["or_slots"]))
    weights = dict(manifest["meta"].get("weights", []))
    if weights and abs(sum(weights.values()) - 100.0) > 1e-9:
        defects.append("weights do not sum to 100.00")
    frozen = dict(manifest["meta"].get("frozen_signals", []))
    if frozen != FROZEN_SIGNALS:
        defects.append("frozen signals are not %s" % FROZEN_SIGNALS)
    if manifest["meta"].get("mechanism") != "SETTER":
        defects.append("manifest mechanism is not SETTER")
    if "tab10" in json.dumps(manifest).lower():
        defects.append("manifest contains a tab10 reference")
    for r in records:
        if "tab10_score" in r:
            defects.append("rank %s carries tab10_score" % r.get("precedence_rank"))
        pts_sum = round(sum(r["points_breakdown"].values()), 2)
        if abs(pts_sum - r["setter_score"]) > 1e-6:
            defects.append("rank %s points sum %s != setter %s"
                           % (r.get("precedence_rank"), pts_sum, r["setter_score"]))
        if set(r["points_breakdown"]) != set(SIGNAL_KEYS) | {"N1"}:
            defects.append("rank %s points are not the seven base signals plus N1"
                           % r.get("precedence_rank"))
        if "N1" not in r["s_values"]:
            defects.append("rank %s has no N1 value" % r.get("precedence_rank"))
        for k, v in r["s_values"].items():
            if not 0.0 <= v <= 1.0:
                defects.append("rank %s s %s out of [0, 1]: %s" % (r.get("precedence_rank"), k, v))
        if not isinstance(r.get("format_fallback"), bool):
            defects.append("rank %s format_fallback is not a bool" % r.get("precedence_rank"))
        expect_final = round(min(100.0, r["setter_score"]), 2)
        if abs(r["final_score"] - expect_final) > 1e-6:
            defects.append("rank %s final %s != min(100, setter) %s"
                           % (r.get("precedence_rank"), r["final_score"], expect_final))
    ordered = sorted(records, key=lambda r: r["precedence_rank"])
    keys = [(r["selection_score"], r["unrounded_setter"]) for r in ordered]
    if keys != sorted(keys, reverse=True):
        defects.append("selection scores are not in descending rank order")
    arch = [r["archetype_id"] for r in records]
    if len(set(arch)) != len(arch):
        defects.append("duplicate archetype_id values in the slate")
    rec_by_cand = {r["cand_idx"]: r for r in records}
    for r in ors:
        m_rec = rec_by_cand.get(r.get("paired_main_cand_idx"))
        if m_rec is None:
            defects.append("rank %s OR twin has no paired MAIN" % r.get("precedence_rank"))
        elif m_rec["archetype_id"] == r["archetype_id"]:
            defects.append("rank %s OR twin shares its MAIN archetype" % r.get("precedence_rank"))
        if r["selection_score"] > (m_rec["selection_score"] if m_rec else 0):
            defects.append("rank %s OR twin outscores its MAIN" % r.get("precedence_rank"))
    return defects


# ------------------------------------------------------------ sensitivity
def sensitivity_report(pool, ctx, blueprint, base_records,
                       unit_titles=None):
    """Perturb every base s value by +0.01, -0.01, +0.02, -0.02, one signal
    at a time, and re-run selection. Halve and double each base signal
    weight and the N1 weight and re-run selection. Any rank that moves
    by more than 2 positions is FRAGILE. Re-running selection (not
    re-sorting) is what makes the result meaningful: the rank scheme is
    blueprint slots first, then RESERVE ranks, so a pure score re-sort
    would report false moves at the slot boundary. Returns a report
    dict."""
    base_rank = {r["cand_idx"]: r["precedence_rank"] for r in base_records}
    fragile = {}

    def compare(new_records, label):
        new_rank = {r["cand_idx"]: r["precedence_rank"] for r in new_records}
        for idx, old in base_rank.items():
            if idx not in new_rank:
                continue
            move = new_rank[idx] - old
            if abs(move) > 2:
                fragile.setdefault(idx, []).append("%s: rank moves %+d" % (label, move))

    for sig in SIGNAL_KEYS:
        for delta in (0.01, -0.01, 0.02, -0.02):
            recs = select(pool, ctx, blueprint, unit_titles=unit_titles,
                          jitter={sig: delta}, quiet=True)
            compare(recs, "%s %+0.2f" % (sig, delta))
    for sig in SIGNAL_KEYS:
        for factor, label in ((0.5, "halved"), (2.0, "doubled")):
            w2 = dict(WEIGHTS)
            w2[sig] = w2[sig] * factor
            recs = select(pool, ctx, blueprint, unit_titles=unit_titles,
                          weights=w2, quiet=True)
            compare(recs, "%s %s" % (sig, label))
    for factor, label in ((0.5, "halved"), (2.0, "doubled")):
        recs = select(pool, ctx, blueprint, unit_titles=unit_titles,
                      n1_weight=FROZEN_SIGNALS["N1"] * factor, quiet=True)
        compare(recs, "N1 %s" % label)
    fragile_list = [{"cand_idx": idx,
                     "precedence_rank": base_rank[idx],
                     "notes": sorted(set(notes))}
                    for idx, notes in sorted(fragile.items())]
    print("sensitivity: %d fragile ranks (move > 2 positions)" % len(fragile_list))
    return {"fragile_count": len(fragile_list), "fragile": fragile_list}


# ------------------------------------------------------------ Monte Carlo fuzz
def monte_carlo_fuzz(pool, ctx, blueprint, unit_titles=None,
                     seeds=500, jitter=0.005):
    """500-seed Monte Carlo fuzz over the signal inputs. Each seed jitters
    every candidate base s value by uniform(-jitter, +jitter), re-runs
    selection, and checks blueprint conservation, rank order, OR
    archetype separation, and score conservation. N1 is a deterministic
    cluster feature and is never jittered. Returns (violations,
    details). The demo data must report 0 violations."""
    violations = 0
    details = []
    rng = random.Random(RNG_SEED)
    for seed in range(seeds):
        jit = {}
        for it in pool:
            for sig in SIGNAL_KEYS:
                d = rng.uniform(-jitter, jitter)
                if d:
                    jit[(it["id"], sig)] = d
        try:
            recs = select(pool, ctx, blueprint, unit_titles=unit_titles,
                          jitter=jit, quiet=True)
        except Exception as exc:  # selection stall or assertion
            violations += 1
            details.append({"seed": seed, "violation": "selection failed: %s" % exc})
            continue
        totals = blueprint_totals(blueprint)
        mains = [r for r in recs if r["slot_role"] == "MAIN"]
        ors = [r for r in recs if r["slot_role"] == "OR_TWIN"]
        if len(mains) != totals["base_slots"] or len(ors) != totals["or_slots"]:
            violations += 1
            details.append({"seed": seed, "violation": "slot counts %d/%d" % (len(mains), len(ors))})
        keys = [(r["selection_score"], r["unrounded_setter"]) for r in recs]
        if keys != sorted(keys, reverse=True):
            violations += 1
            details.append({"seed": seed, "violation": "rank order broken"})
        arch = [r["archetype_id"] for r in recs]
        if len(set(arch)) != len(arch):
            violations += 1
            details.append({"seed": seed, "violation": "duplicate archetype"})
        rec_by_cand = {r["cand_idx"]: r for r in recs}
        for r in ors:
            m_rec = rec_by_cand[r["paired_main_cand_idx"]]
            if r["archetype_id"] == m_rec["archetype_id"]:
                violations += 1
                details.append({"seed": seed, "violation": "OR shares MAIN archetype"})
            if r["selection_score"] > m_rec["selection_score"]:
                violations += 1
                details.append({"seed": seed, "violation": "OR outscores MAIN"})
        for r in recs:
            if abs(round(sum(r["points_breakdown"].values()), 2) - r["setter_score"]) > 1e-6:
                violations += 1
                details.append({"seed": seed, "violation": "points do not sum to setter score"})
                break
    print("Monte Carlo fuzz: %d seeds, %d violations" % (seeds, violations))
    return violations, details[:10]


# ------------------------------------------------------------ backtest
def backtest(selected, match_path):
    """Coverage against a frozen ground truth (match_sets). Four
    metrics, all computed here so the report and the code cannot drift
    apart (v1 computed only the cell-level number and never the
    anywhere-global one). Global metric: a slot is a hit when some
    match set is fully contained anywhere in the whole slate
    (primaries + siblings), regardless of chapter and section.
    Primaries-only metric: the same, primaries only. Per-section
    metric: the set is contained in the union of the slot's
    (chapter, section) cells' outputs. Same-role metric: the set is
    contained in the output of the cell with the slot's own role (MAIN
    or OR). The global number is the headline; the per-section number
    is the stricter one a usable prediction paper needs."""
    m = json.load(open(match_path, encoding="utf-8"))
    union = defaultdict(set)      # (chapter, section) -> ids
    union_p = defaultdict(set)    # (chapter, section) -> primary ids
    by_role = defaultdict(set)    # (chapter, section, role) -> ids
    whole = set()
    prim = set()
    for r in selected:
        ids = {r["candidate_id"]} | set(r.get("sibling_ids", []))
        union[(r["unit"], r["exam_section"])] |= ids
        union_p[(r["unit"], r["exam_section"])].add(r["candidate_id"])
        role = "OR" if r["slot_role"] == "OR_TWIN" else "MAIN"
        by_role[(r["unit"], r["exam_section"], role)] |= ids
        whole |= ids
        prim.add(r["candidate_id"])
    hits, role_hits, global_hits, prim_hits, cell_prim_hits = [], [], [], [], []
    rows = []
    for slot, info in m.items():
        key = (info["chapter"], info["section"])
        role = "OR" if slot.endswith("-OR") else "MAIN"
        got = union.get(key, set())
        got_p = union_p.get(key, set())
        got_role = by_role.get(key + (role,), set())
        hit = any(set(st) <= got for st in info.get("match_sets", []))
        cphit = any(set(st) <= got_p for st in info.get("match_sets", []))
        rhit = any(set(st) <= got_role for st in info.get("match_sets", []))
        ghit = any(set(st) <= whole for st in info.get("match_sets", []))
        phit = any(set(st) <= prim for st in info.get("match_sets", []))
        if hit:
            hits.append(slot)
        if cphit:
            cell_prim_hits.append(slot)
        if rhit:
            role_hits.append(slot)
        if ghit:
            global_hits.append(slot)
        if phit:
            prim_hits.append(slot)
        rows.append({"slot": slot, "section": info["section"],
                     "marks": info["marks"], "chapter": info["chapter"],
                     "hit": hit, "cell_primaries_hit": cphit,
                     "same_role_hit": rhit, "global_hit": ghit,
                     "primaries_hit": phit,
                     "sets_available": len(info.get("match_sets", []))})
    marks_hit = sum(r["marks"] for r in rows if r["hit"])
    marks_tot = sum(r["marks"] for r in rows)
    global_marks_hit = sum(r["marks"] for r in rows if r["global_hit"])
    prim_marks_hit = sum(r["marks"] for r in rows if r["primaries_hit"])
    by_section = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        v = by_section[r["section"]]
        v[1] += 1
        v[3] += r["marks"]
        if r["hit"]:
            v[0] += 1
            v[2] += r["marks"]
    return {"coverage": len(hits), "total": len(m),
            "pct": round(100.0 * len(hits) / max(len(m), 1), 1),
            "same_role_coverage": len(role_hits),
            "global_coverage": len(global_hits),
            "global_pct": round(100.0 * len(global_hits) / max(len(m), 1), 1),
            "global_marks_hit": global_marks_hit, "global_marks_total": marks_tot,
            "global_marks_pct": round(100.0 * global_marks_hit / max(marks_tot, 1), 1),
            "global_hit_slots": sorted(global_hits),
            "primaries_only": len(prim_hits),
            "primaries_slots": sorted(prim_hits),
            "primaries_marks_hit": prim_marks_hit,
            "cell_primaries_only": len(cell_prim_hits),
            "marks_hit": marks_hit, "marks_total": marks_tot,
            "marks_pct": round(100.0 * marks_hit / max(marks_tot, 1), 1),
            "by_section": {k: {"slots": "%d/%d" % (v[0], v[1]),
                                "marks": "%d/%d" % (v[2], v[3])}
                           for k, v in sorted(by_section.items())},
            "hit_slots": sorted(hits),
            "miss_slots": sorted(r["slot"] for r in rows if not r["hit"])}

# ------------------------------------------------------------ demo pipeline
DEMO_CONCEPTS = {
    1: ["significant figures", "dimensional analysis", "vernier calliper least count",
        "error propagation", "SI base units", "dimensional homogeneity",
        "screw gauge pitch", "random error", "least count of a metre scale",
        "order of magnitude", "unit conversion", "absolute error"],
    2: ["position time graph", "average velocity", "instantaneous acceleration",
        "equations of motion", "relative velocity", "displacement time relation",
        "velocity time graph", "uniform acceleration", "distance travelled",
        "motion under gravity", "stopping distance", "reaction time"],
    3: ["projectile range", "vector addition", "parallelogram law",
        "uniform circular motion", "relative motion in a plane", "scalar product of vectors",
        "maximum height of a projectile", "time of flight", "centripetal acceleration",
        "vector product", "resolution of vectors", "horizontal range"],
    4: ["Newton second law", "impulse and momentum", "limiting friction",
        "connected blocks tension", "conservation of momentum", "free body diagram",
        "static friction", "kinetic friction", "normal reaction",
        "motion in a lift", "recoil velocity", "banked road"],
    5: ["work energy theorem", "elastic collision", "power",
        "potential energy curve", "spring potential energy", "conservative force",
        "kinetic energy", "work done by a variable force", "inelastic collision",
        "gravitational potential energy", "mechanical energy", "efficiency"],
    6: ["centre of mass", "moment of inertia", "angular momentum",
        "torque", "rolling motion", "radius of gyration",
        "rotational kinetic energy", "parallel axis theorem", "perpendicular axis theorem",
        "angular velocity", "centre of gravity", "equilibrium of a rigid body"],
    7: ["acceleration due to gravity", "orbital velocity", "escape velocity",
        "Kepler third law", "gravitational potential energy", "geostationary satellite",
        "variation of g with height", "variation of g with depth",
        "gravitational field", "weightlessness", "binding energy", "polar satellite"],
    8: ["Hooke law", "Young modulus", "stress strain curve",
        "elastic potential energy", "Poisson ratio", "bulk modulus",
        "shear modulus", "breaking stress", "elastic limit",
        "strain energy", "rigidity modulus", "thermal stress"],
}
DEMO_FILLERS = [
    "A stone is dropped from a height of 80 m above the ground. Find the time it takes to reach the ground.",
    "A car starts from rest and accelerates uniformly at 2 m per second squared for 10 s. Find its final speed.",
    "A ball is thrown vertically upward with a speed of 20 m per second. Find the maximum height reached.",
    "A wooden block of mass 5 kg rests on a table. A horizontal force of 12 N is applied. Find the acceleration.",
    "A pendulum of length 1 m swings in a laboratory. Find its time period for small oscillations.",
    "A ray of light passes from air into glass of refractive index 1.5. Find the angle of refraction.",
]


def build_demo_pool_items():
    """Synthetic but fully computed demo pool for the default blueprint:
    every s value comes from the real SETTER signal functions, paper
    refs come from the real token-similarity matcher, and bank ranks
    come from the real bank parser. Returns inventory items (fact kind,
    completeness, and archetypes are filled by normalise_inventory_items
    in run_demo)."""
    rng = random.Random(RNG_SEED)
    items = []
    counter = 0
    fact_kinds = ["definition", "law", "constant", "limiting_value",
                  "discrimination", "property"]
    for unit in sorted(DEFAULT_BLUEPRINT):
        concepts = DEMO_CONCEPTS[unit]
        for tier in sorted(DEFAULT_BLUEPRINT[unit]):
            base, or_ = DEFAULT_BLUEPRINT[unit][tier]
            if base + or_ == 0:
                continue
            n_cell = (base + or_) * 2 + 2
            for j in range(n_cell):
                counter += 1
                concept = concepts[(counter + j) % len(concepts)]
                n = rng.randint(2, 40)
                m = rng.randint(2, 30)
                section = TIER_SECTION[tier]
                if tier == 1:
                    typ = "text_fact" if j % 10 < 7 else "figure"
                elif tier == 2:
                    typ = ["solved_example", "derivation", "exercise"][j % 3]
                elif tier == 3:
                    typ = ["derivation", "exercise", "solved_example"][j % 3]
                elif tier == 4:
                    typ = "exercise" if j % 2 == 0 else "text_fact"
                else:
                    typ = "derivation" if j % 2 == 0 else "solved_example"
                if typ == "derivation":
                    variants = ["Derive the expression for %s.",
                                "Starting from first principles, derive %s.",
                                "Obtain the formula for %s."]
                    task = variants[j % 3] % concept
                    ref = "%d.%d" % (unit, rng.randint(1, 9))
                elif typ == "solved_example":
                    variants = [("Solve: %s with mass %d kg and speed %d m/s. "
                                 "Find the required value."),
                                ("A body of mass %d kg moves with speed %d m/s "
                                 "in a case of %s. Find the required value."),
                                ("For %s, take mass %d kg and speed %d m/s. "
                                 "Calculate the required value.")]
                    task = variants[j % 3] % ((concept, n, m) if j % 3 == 0
                                              else (n, m, concept) if j % 3 == 1
                                              else (concept, n, m))
                    ref = "Example %d.%d" % (unit, rng.randint(1, 20))
                elif typ == "exercise":
                    variants = ["Calculate %s when the mass is %d kg and the distance is %d m.",
                                "A mass of %d kg covers %d m in a case of %s. Find the value asked.",
                                "Find %s for a mass of %d kg over a distance of %d m."]
                    task = variants[j % 3] % ((concept, n, m) if j % 3 == 0
                                              else (n, m, concept) if j % 3 == 1
                                              else (concept, n, m))
                    ref = "Exercise %d.%d" % (unit, rng.randint(1, 20))
                elif typ == "figure":
                    task = "From the figure for %s, determine the value shown." % concept
                    ref = "Fig. %d.%d" % (unit, rng.randint(1, 5))
                else:
                    kind = fact_kinds[counter % len(fact_kinds)]
                    if kind == "definition":
                        task = "Define %s." % concept
                    elif kind == "law":
                        task = "State the law governing %s." % concept
                    elif kind == "constant":
                        task = "What is the value of the constant in %s?" % concept
                    elif kind == "limiting_value":
                        task = "What is the limiting value of %s?" % concept
                    elif kind == "discrimination":
                        task = "Which of the following describes %s?" % concept
                    else:
                        task = "State one property of %s." % concept
                    ref = "%d.%d" % (unit, rng.randint(1, 9))
                fmt = "MCQ"
                if tier == 1 and counter % 5 == 0:
                    fmt = "Assertion-Reason"
                elif tier in (2, 3):
                    fmt = "short answer"
                elif tier == 4:
                    fmt = "case study"
                elif tier == 5:
                    fmt = "long answer"
                items.append({
                    "id": "D%03d" % counter,
                    "chapter": unit, "book_chapter_title": DEFAULT_UNIT_TITLES[unit],
                    "type": typ, "ref": ref, "task": task,
                    "numbers": ([float(n), float(m)] if typ in ("solved_example", "exercise")
                                and counter % 3 else None),
                    "format_fit": list(SECTION_FORMAT[section]),
                    "format": fmt, "pdf_page": None,
                })
    # two deliberate near-duplicate pairs (same task, different id) in
    # chapters 1 and 2, so the archetype merge has something to merge
    by_ch = {}
    for it in items:
        by_ch.setdefault(it["chapter"], []).append(it)
    for ch in (1, 2):
        lst = by_ch.get(ch, [])
        if len(lst) >= 2:
            lst[1]["task"] = lst[0]["task"]
    return items


def write_demo_papers(items, papers_dir):
    """Write three synthetic past-paper .txt extractions (sections A
    to E, Q-numbered) drawn from pool tasks plus filler questions, then
    return their paths. The real parse_papers reads them back."""
    rng = random.Random(RNG_SEED + 1)
    fmt_section = {"1M_MCQ": "A", "1M_AR": "A", "2M": "B", "3M": "C",
                   "4M_case": "D", "5M_LA": "E"}
    by_section = {}
    for it in items:
        for f in it.get("format_fit") or []:
            by_section.setdefault(fmt_section[f], []).append(it)
    paths = []
    for pi in (1, 2, 3):
        lines = []
        qno = 0
        for sec in "ABCDE":
            lines.append("Section - %s" % sec)
            pool_sec = by_section.get(sec, [])
            picks = rng.sample(pool_sec, min(7, len(pool_sec)))
            for it in picks:
                qno += 1
                lines.append("Q%d. %s [%d]" % (qno, it["task"], SECTION_MARKS[sec]))
            if sec in ("A", "C"):
                qno += 1
                filler = DEMO_FILLERS[(pi + qno) % len(DEMO_FILLERS)]
                lines.append("Q%d. %s [%d]" % (qno, filler, SECTION_MARKS[sec]))
        path = os.path.join(papers_dir, "Paper-%d.txt" % pi)
        open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        paths.append(path)
    return paths


def write_demo_bank(items, bank_path):
    """Write a synthetic question-bank text (Q001. [3M] ...) drawn from
    pool tasks plus fillers. The real parse_bank reads it back."""
    rng = random.Random(RNG_SEED + 2)
    picks = rng.sample(items, min(40, len(items)))
    lines = []
    rank = 0
    for it in picks:
        rank += 1
        tier = "3M" if rank % 3 else "5M"
        lines.append("Q%03d. [%s] %s Show the working clearly."
                     % (rank, tier, it["task"]))
    for f in DEMO_FILLERS:
        rank += 1
        lines.append("Q%03d. [2M] %s Show the working clearly." % (rank, f))
    open(bank_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return bank_path


def assert_unique_ids(pool):
    ids = [it["id"] for it in pool]
    if len(set(ids)) != len(ids):
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        fail("pool has duplicate ids: %s" % ", ".join(dupes[:5]))


def finish_run(pool, refs, bank_ids, blueprint, unit_titles, out_dir, meta,
               backtest_path=None):
    """Shared tail of every run mode: select, classify, two-pass check,
    write manifest + audit CSV + sensitivity + fuzz, assert conservation.
    Returns (records, manifest)."""
    ctx = Context(pool, refs, bank_ids)
    records = select(pool, ctx, blueprint, unit_titles=unit_titles)
    attach_classification(records, pool, refs, unit_titles)
    rate, disagreements = two_pass_check(records, pool)
    print("two-pass classification agreement: %.4f, disagreements: %d" % (rate, len(disagreements)))
    if disagreements:
        fail("two-pass classification disagreements: %s" % disagreements)
    manifest = write_manifest(records, os.path.join(out_dir, "manifest.json"), meta)
    write_audit_csv(records, os.path.join(out_dir, "candidates_audit.csv"))
    defects = check_manifest_conservation(manifest)
    print("manifest conservation defects: %d %s" % (len(defects), defects))
    if defects:
        fail("manifest conservation failed: %s" % defects)
    sens = sensitivity_report(pool, ctx, blueprint, records, unit_titles)
    with open(os.path.join(out_dir, "sensitivity.json"), "w", encoding="utf-8") as f:
        json.dump(sens, f, indent=2, sort_keys=True)
    violations, details = monte_carlo_fuzz(pool, ctx, blueprint, unit_titles)
    with open(os.path.join(out_dir, "fuzz.json"), "w", encoding="utf-8") as f:
        json.dump({"seeds": 500, "violations": violations, "details": details},
                  f, indent=2)
    if violations:
        fail("Monte Carlo fuzz reported %d violations" % violations)
    if backtest_path:
        result = backtest(records, backtest_path)
        with open(os.path.join(out_dir, "backtest.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, sort_keys=True)
        print("backtest: %s" % json.dumps(result, sort_keys=True))
    print("run done: %d ranked records, top final %.2f, bottom final %.2f"
          % (len(records), records[0]["final_score"], records[-1]["final_score"]))
    return records, manifest


def run_demo(out_dir, meta_extra=None):
    os.makedirs(out_dir, exist_ok=True)
    print("demo: building synthetic candidate pool")
    items = build_demo_pool_items()
    merged = normalise_inventory_items(items)
    print("demo: %d inventory items, %d archetypes merged" % (len(items), merged))
    papers_dir = os.path.join(out_dir, "papers")
    os.makedirs(papers_dir, exist_ok=True)
    paper_paths = write_demo_papers(items, papers_dir)
    bank_path = write_demo_bank(items, os.path.join(out_dir, "bank.txt"))
    papers = parse_papers(paper_paths)
    print("demo: %d past-paper questions" % len(papers))
    pool, n_pp = build_pool(items, papers)
    print("demo: pool %d (%d inventory + %d past-paper)" % (len(pool), len(items), n_pp))
    bank = parse_bank(bank_path)
    bank_ids = bank_ids_for(pool, bank)
    print("demo: bank %d questions, %d pool items anchored" % (len(bank), len(bank_ids)))
    refs = {it["id"]: paper_refs_for(it, papers) for it in pool}
    meta = {"exam": "Demo Half-Yearly", "subject": "Physics", "class": "11",
            "year": 2026, "input_sha256": {}, "blueprint": DEFAULT_BLUEPRINT}
    if meta_extra:
        meta.update({k: v for k, v in meta_extra.items() if v})
    return finish_run(pool, refs, bank_ids, DEFAULT_BLUEPRINT,
                      DEFAULT_UNIT_TITLES, out_dir, meta)


def run_inputs(inputs_dir, out_dir, meta_extra=None, backtest_path=None):
    os.makedirs(out_dir, exist_ok=True)
    meta_info = {}
    meta_path = os.path.join(inputs_dir, "meta.json")
    if os.path.isfile(meta_path):
        meta_info = json.load(open(meta_path, encoding="utf-8"))
    bp_path = os.path.join(inputs_dir, "blueprint.json")
    if not os.path.isfile(bp_path):
        fail("inputs dir %s holds no blueprint.json" % inputs_dir)
    blueprint = normalise_blueprint(json.load(open(bp_path, encoding="utf-8")))
    titles_path = os.path.join(inputs_dir, "unit_titles.json")
    unit_titles = {}
    if os.path.isfile(titles_path):
        unit_titles = {int(k): v for k, v in
                       json.load(open(titles_path, encoding="utf-8")).items()}
    inventory, inv_label = load_inventory(inputs_dir)
    print("inventory: %d items (%s)" % (len(inventory), inv_label))
    merged = normalise_inventory_items(inventory)
    print("inventory: %d archetypes merged" % merged)
    for it in inventory:
        t = it.get("book_chapter_title", "")
        if t and it["chapter"] not in unit_titles:
            unit_titles[it["chapter"]] = t
    paper_files = sorted(glob_mod.glob(os.path.join(inputs_dir, "papers", "*.txt")))
    if len(paper_files) < 3:
        fail("inputs dir %s holds %d past-paper texts; at least 3 are required"
             % (inputs_dir, len(paper_files)))
    papers = parse_papers(paper_files)
    print("past-paper questions: %d" % len(papers))
    pool, n_pp = build_pool(inventory, papers)
    print("pool: %d (%d inventory + %d past-paper)" % (len(pool), len(inventory), n_pp))
    assert_unique_ids(pool)
    bank_ids = {}
    bank_path = os.path.join(inputs_dir, "bank.txt")
    if os.path.isfile(bank_path):
        bank = parse_bank(bank_path)
        bank_ids = bank_ids_for(pool, bank)
        print("bank: %d questions, %d pool items anchored" % (len(bank), len(bank_ids)))
    else:
        print("bank: none supplied; S5 is 0.6 for every candidate")
    refs = {it["id"]: paper_refs_for(it, papers) for it in pool}
    input_files = [p for p in [bp_path, meta_path, titles_path, bank_path]
                   if os.path.isfile(p)] + paper_files
    inv_files = sorted(glob_mod.glob(os.path.join(inputs_dir, "ncert_inventory_*.json")))
    input_files += inv_files
    book_path = os.path.join(inputs_dir, "ncert_book.txt")
    if os.path.isfile(book_path):
        input_files.append(book_path)
    hashes = hash_inputs(input_files)
    meta = {"exam": meta_info.get("exam", ""), "subject": meta_info.get("subject", ""),
            "class": meta_info.get("class", ""), "year": meta_info.get("year", 0),
            "input_sha256": hashes, "blueprint": blueprint}
    if meta_extra:
        meta.update({k: v for k, v in meta_extra.items() if v})
    return finish_run(pool, refs, bank_ids, blueprint, unit_titles,
                      out_dir, meta, backtest_path)


def run_candidates(pool_path, blueprint_path, paper_paths, bank_path,
                   out_dir, meta_extra=None, backtest_path=None):
    os.makedirs(out_dir, exist_ok=True)
    pool = json.load(open(pool_path, encoding="utf-8"))
    for it in pool:
        if it.get("type") == "text_fact" and not it.get("fact_kind"):
            it["fact_kind"] = fact_kind(it.get("task", ""))
        it["completeness"] = completeness_of(it)
        if not it.get("format_fit"):
            it["format_fit"] = list(DEFAULT_FORMAT_FIT.get(it.get("type", ""), ["2M", "3M"]))
        it["task_type"] = task_type_of(it)
    assert_unique_ids(pool)
    merged = merge_archetypes(pool)
    print("pool: %d items, %d archetypes merged" % (len(pool), merged))
    unit_titles = {}
    for it in pool:
        t = it.get("book_chapter_title", "")
        if t and it["chapter"] not in unit_titles:
            unit_titles[it["chapter"]] = t
    blueprint = DEFAULT_BLUEPRINT
    if blueprint_path:
        blueprint = normalise_blueprint(json.load(open(blueprint_path, encoding="utf-8")))
    papers = parse_papers(paper_paths) if paper_paths else []
    if papers:
        print("past-paper questions: %d" % len(papers))
    else:
        print("no past papers supplied; S2 uses the absent-from-papers values")
    bank_ids = {}
    if bank_path:
        bank = parse_bank(bank_path)
        bank_ids = bank_ids_for(pool, bank)
        print("bank: %d questions, %d pool items anchored" % (len(bank), len(bank_ids)))
    refs = {it["id"]: paper_refs_for(it, papers) for it in pool} if papers else {}
    input_files = [p for p in [pool_path, blueprint_path, bank_path]
                   if p and os.path.isfile(p)] + list(paper_paths or [])
    meta = {"exam": "", "subject": "", "class": "", "year": 0,
            "input_sha256": hash_inputs(input_files), "blueprint": blueprint}
    if meta_extra:
        meta.update({k: v for k, v in meta_extra.items() if v})
    return finish_run(pool, refs, bank_ids, blueprint, unit_titles,
                      out_dir, meta, backtest_path)


def main():
    ap = argparse.ArgumentParser(description="Stage 0: ingest, classify, score, select (SETTER v2).")
    ap.add_argument("--demo", action="store_true", help="run the synthetic demo pipeline")
    ap.add_argument("--inputs-dir", default=None, help="inputs dir (blueprint.json, papers/*.txt, ncert inventory or book, bank.txt)")
    ap.add_argument("--candidates", default=None, help="candidate pool JSON file")
    ap.add_argument("--blueprint", default=None, help="blueprint JSON file")
    ap.add_argument("--papers", nargs="*", default=None, help="past-paper .txt files")
    ap.add_argument("--bank", default=None, help="question-bank .txt file")
    ap.add_argument("--backtest", default=None, help="frozen ground-truth match JSON for a backtest")
    ap.add_argument("--out-dir", default="stage0_out")
    ap.add_argument("--exam", default="")
    ap.add_argument("--subject", default="")
    ap.add_argument("--class", dest="class_name", default="")
    ap.add_argument("--section-pattern", default="physics",
                    choices=["physics", "cbse"],
                    help="section pattern: physics (D 4M case, E 5M LA) or "
                    "cbse (D 5M LA, E 4M case)")
    ap.add_argument("--year", type=int, default=0)
    args = ap.parse_args()
    apply_section_pattern(args.section_pattern)
    meta_extra = {"exam": args.exam, "subject": args.subject,
                  "class": args.class_name, "year": args.year,
                  "section_pattern": args.section_pattern}
    if args.demo:
        run_demo(args.out_dir, meta_extra)
        return
    if args.inputs_dir:
        run_inputs(args.inputs_dir, args.out_dir, meta_extra, args.backtest)
        return
    if args.candidates:
        run_candidates(args.candidates, args.blueprint, args.papers,
                       args.bank, args.out_dir, meta_extra, args.backtest)
        return
    fail("pass --demo, --inputs-dir <dir>, or --candidates <file>")


if __name__ == "__main__":
    main()
