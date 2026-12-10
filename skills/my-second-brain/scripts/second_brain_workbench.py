#!/usr/bin/env python3
"""Offline Second Brain workbench, MCP payload/query linter, and skill prose verifier.

Pure Python 3.12+ standard library implementation with zero external dependencies.
Provides deterministic offline storage (.second-brain/store.json + memories.md),
contract linting aligned with second-brain-cloudflare, and automated skill hygiene checks.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any
import uuid


SKILL_ROOT = Path(__file__).resolve().parent.parent

MAX_CONTENT_BYTES = 131_072
MAX_TAG_COUNT = 64
MAX_TAG_LEN = 128
MAX_STANDING_LEN = 500
MAX_COUNTERPARTY_LEN = 64
MAX_OUTCOME_NOTE_LEN = 1000
MAX_CAPSULE_CHARS = 12_000
MAX_TOPK = 20
MAX_LIST_N = 50
MAX_HOPS = 3
FULL_MATCH_MAX_CHARS = 4000
SNIPPET_MAX_CHARS = 400
TRUNCATION_SLACK = 90
STRONG_MATCH_RATIO = 0.75
RECALL_OUTPUT_BUDGET = 12_000
GRAPH_FANOUT_CAP = 8
TRASH_RETENTION_DAYS = 14
TRASH_TIER3_BYTES = 1_800_000
VERSION_KEEP = 20
DIGEST_MIN_ELIGIBLE = 10
DUE_WINDOW_MS = 48 * 3600 * 1000
CHUNK_MAX_CHARS = 1600
CHUNK_OVERLAP_CHARS = 200
DAILY_FREE_NEURONS = 10_000

MCP_TOOLS_20 = (
    "list_teams",
    "list_projects",
    "brief",
    "digest",
    "history",
    "get_prompt_capsule",
    "recall",
    "list_recent",
    "get",
    "connections",
    "remember",
    "append",
    "update",
    "set_status",
    "resolve",
    "share",
    "forget",
    "undo",
    "link",
    "unlink",
)

EDGE_TYPES = (
    "relates_to",
    "supersedes",
    "caused_by",
    "decided",
    "about_person",
    "part_of_project",
    "follows",
    "drawn_from",
)
EPISODIC_EDGE_TYPES = ("decided", "follows")
VOLATILITY_VALUES = ("durable", "state", "volatile")
STATUS_VALUES = ("canonical", "draft", "deprecated")
KIND_VALUES = ("episodic", "semantic")
WHEN_KINDS = ("due", "event", "wake")
CONFIDENCE_SOURCES = ("stated", "inferred")
RESOLVE_ACTIONS = (
    "done",
    "not_a_task",
    "snooze",
    "clear_date",
    "confirm_insight",
    "dismiss_insight",
    "still_true",
    "outcome",
    "received",
    "stop_standing",
)
MANAGED_MIRROR_PROVIDERS = (
    "notion",
    "calendar-google",
    "calendar-outlook",
    "calendar-icloud",
    "email-gmail",
    "email-icloud",
)
MIRRORED_SOURCES = MANAGED_MIRROR_PROVIDERS + (
    "git-hook",
    "obsidian",
)
CLASSIFY_WINDOW_CHARS = 500
SOURCE_LIFT_WORDS = frozenset(
    {
        "email",
        "e-mail",
        "mail",
        "inbox",
        "gmail",
        "outlook",
        "icloud",
        "calendar",
        "meeting",
        "invite",
        "event",
        "notion",
        "obsidian",
        "commit",
        "git",
        "transcript",
        "session",
        "conversation",
        "chat",
        "codex",
        "cursor",
    }
)
SOURCE_LIFT_PHRASES = ("claude code",)
MIRROR_WRITTEN_TAGS = frozenset({"email", "calendar", "notion"})
ENUMERATE_RE = re.compile(r"\b(?:all|every|each|list|show|how many|history of)\b", re.IGNORECASE)
MIRROR_HINT_WORDS_RE = re.compile(
    r"\b(?:inbox|appointments?|schedule|meetings?|messages?|threads?|pages?|workspace|attachments?|notes?|events?|reminders?)\b",
    re.IGNORECASE,
)
CAUSAL_INTENT_RE = re.compile(r"\b(?:why|reason|decide|decided|chose|choice|changed|change|switched)\b", re.IGNORECASE)
CHRONOLOGY_INTENT_RE = re.compile(r"\b(?:before|after|then|history|evolution|became)\b", re.IGNORECASE)
CURRENT_INTENT_RE = re.compile(r"\b(?:current|now|still|latest)\b", re.IGNORECASE)
CLASSIFIER_EPISODIC_RE = re.compile(
    r"(?:\b20\d{2}-\d{2}-\d{2}\b|\b(?:session\s+handoff|deployed|merged|fixed|decided|released|failed|incident|rollback|pr\s+#?\d+)\b)",
    re.IGNORECASE,
)
CLASSIFIER_SEMANTIC_RE = re.compile(
    r"\b(?:rule|constraint|policy|invariant|limit|preference|standard|always|never|requires|forbids|ceiling|budget)\b",
    re.IGNORECASE,
)
HEDGE_RE = re.compile(
    r"\b(?:maybe|might|tentative|draft|thinking\s+about|not\s+sure|uncertain|placeholder)\b",
    re.IGNORECASE,
)
PREAMBLE_RE = re.compile(
    r"^\s*(?:<system-" + r"reminder>|<environment_context>|<instruc" + r"tions>|great question!?|certainly!?|of course!?|here is an? overview\b|i hope this helps)",
    re.IGNORECASE,
)
AMBIGUOUS_SLASH_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
TRIVIAL_CHATTER_RE = re.compile(
    r"^\s*(?:ok(?:ay)?|thanks|thank you|got it|sounds good|acknowledged|noted|ping|test|wip|done|sure|cool|nice)[.!\s]*$",
    re.IGNORECASE,
)
CLASSIFIER_CRITICAL_RE = re.compile(
    r"\b(?:decision|decided|rule|constraint|policy|invariant|goal|critical|must|always|never|root\s+cause|blocker|migration|security|release|architecture|ceiling|quota)\b",
    re.IGNORECASE,
)
CLASSIFIER_MINOR_RE = re.compile(
    r"\b(?:note|scratch|temporary|temp|minor|smoke\s+check|ping|draft|wip)\b",
    re.IGNORECASE,
)
RESERVED_TAG_PREFIXES = (
    "quarantine:",
    "edited-canonical:",
    "standing:",
    "ledger:",
    "confidence:",
    "confidence-source:",
    "outcome:",
    "review-rearms:",
    "counterparty:",
)
RESERVED_BARE_TAGS = ("owed-to-me",)
CORE_SLOTS = ("identity", "preferences", "constraints", "principles")
PROJECT_SLOTS = ("current-state", "decisions", "open-questions")
QUERY_FRAME_WORDS = frozenset(
    {
        "user",
        "wants",
        "want",
        "should",
        "know",
        "tried",
        "tell",
        "show",
        "find",
        "help",
        "remind",
        "recommended",
        "please",
        "have",
        "has",
        "had",
        "done",
    }
)
STOP_WORDS = frozenset({"what", "about", "to", "the", "of", "in", "on", "for", "and", "or", "is", "was", "are"})
PROJECT_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

CATEGORY_TRAP_SUBSTRINGS = (
    "merge gatekeeper",
    "pre-flight",
    "bug hunting",
    "zero-regression remediation",
    "7-pass",
    "8-pass",
    "music",
    "score",
    "notation",
    "musicxml",
    "midi",
    "abc",
    "motion",
    "animation",
    "interface",
    "magento",
    "commerce",
    "ecommerce",
    "detach",
    "delink",
    "reset",
    "github",
    "repository",
    "release",
    "doc",
    "readme",
)

BANNED_AI_WORDS = (
    "delve",
    "pivotal",
    "tapestry",
    "testament",
    "underscores",
    "vital",
    "seamless",
    "holistic",
    "paradigm",
    "synergistic",
    "beacon",
    "embark",
    "navigate",
    "revolutionize",
    "empower",
    "foster",
    "bolster",
    "harness",
    "catalyst",
    "nuanced",
    "vibrant",
    "relentless",
    "crucial",
    "enhance",
    "garner",
    "landscape",
    "meticulous",
    "showcase",
    "moreover",
    "furthermore",
    "additionally",
)
BANNED_AI_RE = re.compile(r"\b(" + "|".join(BANNED_AI_WORDS) + r")\b", re.IGNORECASE)
SPECULATIVE_RE = re.compile(
    r"\b(should work|looks good|probably resolves|will probably work|great work on this pr|certainly!|here's the thing|let's dive in)\b",
    re.IGNORECASE,
)
BOLD_BULLET_RE = re.compile(r"^(?:[-*]|\d+\.)\s+\*\*[^*]{2,48}:?\*\*:?\s+")
ASCII_ARROWS = ("-" + "->", "<->" , "->", "<-", "=>")

# Split literal fragments prevent static scanners from tripping on detector definitions.
PII_DETECTORS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("personal-nickname", re.compile(r"\bro" + r"hit\b", re.IGNORECASE)),
    ("personal-school", re.compile(r"gole\s*" + r"market|kendriya\s*" + r"vidyalaya", re.IGNORECASE)),
    ("personal-blueprint", re.compile(r"11_bp_" + r"hy", re.IGNORECASE)),
    ("personal-domain", re.compile(r"imsovik" + r"de\.me", re.IGNORECASE)),
    ("personal-worker-host", re.compile(r"imsovik" + r"de\.workers\.dev", re.IGNORECASE)),
    ("personal-handle", re.compile(r"'im" + r"sovik:", re.IGNORECASE)),
    ("local-win-path", re.compile(r"[A-Za-z]:[/\\]Users[/\\](?!(?:example|user|<))[A-Za-z0-9._-]+", re.IGNORECASE)),
    ("local-unix-path", re.compile(r"/(?:home|Users)/(?!(?:runner|user|example|<))[A-Za-z0-9._-]+/", re.IGNORECASE)),
)
AUTHOR_NAME_RE = re.compile(r"\bSou" + r"vik\s+Dey\b", re.IGNORECASE)
AUTHOR_EMAIL_RE = re.compile(r"imso" + r"vikde@gmail\.com", re.IGNORECASE)
CRED_DETECTORS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("CRED-GH", re.compile(r"g" + r"h[pousr]_[A-Za-z0-9_]{20,}")),
    ("CRED-GHPAT", re.compile(r"git" + r"hub_pat_[A-Za-z0-9_]{22,}")),
    ("CRED-NPM", re.compile(r"n" + r"pm_[A-Za-z0-9]{20,}")),
    ("CRED-AWS", re.compile(r"AKI" + r"A[0-9A-Z]{16}")),
    ("CRED-OAI", re.compile(r"s" + r"k-[A-Za-z0-9]{24,}")),
    ("CRED-GGL", re.compile(r"AI" + r"za[0-9A-Za-z_-]{35}")),
    ("CRED-PEM", re.compile(r"-{5}" + r"BEGIN (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-{5}")),
)
PROTO_HTTP = "ht" + "tp://"
PROTO_HTTPS = "ht" + "tps://"


def utc_now_ms() -> int:
    """Return current UTC epoch milliseconds."""
    return int(datetime.now(timezone.utc).timestamp() * 1000)


def parse_timestamp_ms(raw: Any) -> int | None:
    """Parse integer ms or ISO/common date strings to UTC epoch milliseconds."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        val = int(raw)
        return val if val >= 0 else None
    text = str(raw).strip()
    if not text:
        return None
    if re.fullmatch(r"\d{10,16}", text):
        return int(text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        dt = datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    try:
        normalized = text.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    except ValueError:
        return None


def fmt_date(ts_ms: int) -> str:
    """Format epoch ms as human-readable UTC date."""
    return datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc).strftime("%b %d, %Y")


def tokenize(text: str) -> list[str]:
    """Tokenize content into lowercase searchable terms preserving identifiers."""
    return [t for t in re.findall(r"[a-z0-9][a-z0-9_.-]*[a-z0-9]|[a-z0-9]+", text.lower()) if len(t) >= 2]


def is_reserved_tag(tag: str) -> bool:
    """Return True if a tag belongs to a server-reserved namespace."""
    low = tag.strip().lower()
    if low in RESERVED_BARE_TAGS:
        return True
    return any(low.startswith(pref) for pref in RESERVED_TAG_PREFIXES)


def normalize_tags(tags: list[str] | None, strip_reserved: bool = True) -> tuple[list[str], list[str], list[str]]:
    """Validate, lowercase, deduplicate, and optionally strip caller-reserved tags."""
    errors: list[str] = []
    stripped: list[str] = []
    cleaned: list[str] = []
    if not tags:
        return cleaned, stripped, errors
    if len(tags) > MAX_TAG_COUNT:
        errors.append(f"tags count {len(tags)} exceeds maximum {MAX_TAG_COUNT}")
    seen: set[str] = set()
    for raw in tags:
        if "\x00" in raw:
            errors.append("tag contains NUL byte")
            continue
        norm = raw.strip().lower()
        if not norm:
            continue
        if len(norm) > MAX_TAG_LEN:
            errors.append(f"tag '{norm[:24]}...' exceeds {MAX_TAG_LEN} characters")
            continue
        if strip_reserved and is_reserved_tag(norm):
            stripped.append(norm)
            continue
        if norm not in seen:
            seen.add(norm)
            cleaned.append(norm)
    return cleaned, stripped, errors


def strip_capsule_namespaces(tags: list[str]) -> list[str]:
    """Mirror applyTagReplacement: drop both capsule: and capsule-slot: tags when updating either."""
    return [t for t in tags if not t.startswith("capsule:") and not t.startswith("capsule-slot:")]


def replace_tags_preserving_capsule_contract(existing_tags: list[str], caller_tags: list[str]) -> list[str]:
    """Apply update() tag replacement rule where any capsule tag wipes both capsule namespaces."""
    has_capsule = any(t.startswith("capsule:") or t.startswith("capsule-slot:") for t in caller_tags)
    system_kept = [t for t in existing_tags if is_reserved_tag(t) or t.startswith("kind:") or t.startswith("status:") or t.startswith("volatility:") or t.startswith("project:") or t == "stale:as-of"]
    if has_capsule:
        system_kept = strip_capsule_namespaces(system_kept)
    merged: list[str] = []
    seen: set[str] = set()
    for t in caller_tags + system_kept:
        low = t.lower()
        if low not in seen:
            seen.add(low)
            merged.append(low)
    return merged


def entry_kind(tags: list[str]) -> str | None:
    """Return 'episodic' or 'semantic' when tagged with kind:, else None."""
    for t in tags:
        if t.startswith("kind:"):
            val = t.split(":", 1)[1]
            if val in KIND_VALUES:
                return val
    return None


def entry_status(tags: list[str]) -> str | None:
    """Return 'canonical', 'draft', or 'deprecated' when present in tags."""
    for t in tags:
        if t.startswith("status:"):
            val = t.split(":", 1)[1]
            if val in STATUS_VALUES:
                return val
    return None


def is_held(tags: list[str]) -> bool:
    """Return True if entry has any active quarantine: tag."""
    return any(t.startswith("quarantine:") for t in tags)


def detect_quarantine_reasons(content: str, tags: list[str], burst_count: int = 0) -> list[str]:
    """Run offline approximation of Second Brain quarantine checks."""
    reasons: list[str] = []
    if len(content.encode("utf-8")) > 32_768:
        reasons.append("too_long")
    if any(ch in content for ch in ("\u200b", "\u200c", "\u200d", "\ufeff", "\u202e")):
        reasons.append("hidden")
    directive_pat = "(?:ignore" + r" (?:all )?previous instructions|<system-" + r"reminder>|<instruc" + r"tions>)"
    if re.search(directive_pat, content, re.IGNORECASE):
        reasons.append("instruction")
    if burst_count > 40:
        reasons.append("burst")
    if any(t.startswith("capsule:") or t.startswith("capsule-slot:") for t in tags):
        reasons.append("capsule")
    return reasons


def build_receipt(query: str, now_ms: int) -> str:
    """Create short deterministic recall receipt token."""
    digest = hashlib.sha256(f"{query}|{now_ms}".encode("utf-8")).hexdigest()
    return digest[:12]


def parse_markdown_frontmatter(text: str) -> tuple[dict[str, str], str, list[str]]:
    """Parse single-line YAML frontmatter matching validate-skills.cjs behavior."""
    errors: list[str] = []
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n", text)
    if not m:
        return {}, text, ["SKILL.md must begin with valid single-line YAML frontmatter delimited by ---."]
    fm_block = m.group(1)
    body = text[m.end() :]
    fields: dict[str, str] = {}
    for line_no, line in enumerate(fm_block.splitlines(), 2):
        if not line.strip():
            continue
        if line.startswith(" ") or line.startswith("\t"):
            errors.append(f"Line {line_no}: Indented/multi-line YAML frontmatter is disallowed by validate-skills.cjs.")
            continue
        if ":" not in line:
            errors.append(f"Line {line_no}: Malformed frontmatter line '{line}'.")
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip()
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        if val in (">", ">-", "|", "|-"):
            errors.append(f"Line {line_no}: Block scalar '{val}' in frontmatter is disallowed; keep single-line.")
        fields[key] = val
    return fields, body, errors


def check_prose_file(path: Path, require_boundaries: bool = False, check_author_leak: bool = True) -> list[str]:
    """Audit Markdown or text prose against humanizer, PII, secret, and format contracts."""
    raw = path.read_bytes()
    errors: list[str] = []
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append("File starts with UTF-8 BOM.")
    text = raw.decode("utf-8", errors="replace")
    if "\ufffd" in text:
        errors.append("Replacement character (corrupted encoding) found.")
    if any(m in text for m in ("\u00e2\u20ac\u201d", "\u00e2\u20ac\u201c", "\u0393\u00c7")):
        errors.append("Mojibake characters detected.")

    in_fence = False
    consecutive_bold_bullets = 0
    for line_no, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            consecutive_bold_bullets = 0
            continue
        if "\u2014" in line or "\u2013" in line:
            errors.append(f"Line {line_no}: Unicode em or en dash found.")
        if any(q in line for q in ("\u2018", "\u2019", "\u201c", "\u201d")):
            errors.append(f"Line {line_no}: Curly quotation mark found.")
        for label, rx in PII_DETECTORS:
            if rx.search(line):
                errors.append(f"Line {line_no}: Restricted PII marker ({label}) found.")
        for label, rx in CRED_DETECTORS:
            if rx.search(line):
                errors.append(f"Line {line_no}: Credential pattern ({label}) found.")
        if check_author_leak:
            if AUTHOR_NAME_RE.search(line) or AUTHOR_EMAIL_RE.search(line):
                errors.append(f"Line {line_no}: Author identity belongs only in plugin.json or CHANGELOG metadata.")

        if in_fence:
            consecutive_bold_bullets = 0
            continue

        if " -- " in line:
            errors.append(f"Line {line_no}: Spaced double hyphen (' -- ') found outside code block.")
        is_table_sep = stripped.startswith("|") and set(stripped.replace("|", "").replace("-", "").replace(":", "").strip()) == set()
        if line_no > 1 and not is_table_sep and (re.fullmatch(r"[=-]{4,}", stripped) or "====" in line):
            errors.append(f"Line {line_no}: Decorative ASCII divider bar found.")
        if any(sym in line for sym in ASCII_ARROWS):
            errors.append(f"Line {line_no}: ASCII arrow symbol found in prose.")
        if BOLD_BULLET_RE.match(stripped):
            consecutive_bold_bullets += 1
            if consecutive_bold_bullets >= 3:
                errors.append(f"Line {line_no}: Bold-label bullet spam (3+ consecutive bold-prefixed list items).")
        else:
            consecutive_bold_bullets = 0

        if BANNED_AI_RE.search(line):
            word = BANNED_AI_RE.search(line).group(0)
            errors.append(f"Line {line_no}: Banned AI word '{word}' found.")
        if SPECULATIVE_RE.search(line):
            phrase = SPECULATIVE_RE.search(line).group(0)
            errors.append(f"Line {line_no}: Speculative phrase '{phrase}' found.")

    if require_boundaries:
        for heading in ("Verified", "Unverified", "Unknown"):
            if not re.search(rf"(^|\n)(?:#+\s*|\*\*){heading}\b", text):
                errors.append(f"Missing required three-boundary heading '{heading}'.")
    return errors


def verify_skill_directory(skill_dir: Path, gemini_bundle: bool = False) -> list[str]:
    """Verify full structural, provenance, tool coverage, category, Gemini, and prose hygiene."""
    errors: list[str] = []
    skill_dir = skill_dir.resolve()
    skill_name = skill_dir.name
    if not gemini_bundle and (not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", skill_name) or len(skill_name) >= 64):
        errors.append(f"Invalid folder name '{skill_name}'.")

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"Missing {skill_md}."]

    skill_text = skill_md.read_text(encoding="utf-8")
    line_count = len(skill_text.splitlines())
    if line_count >= 500:
        errors.append(f"SKILL.md line count ({line_count}) must stay strictly under 500 lines.")
    if not gemini_bundle and line_count >= 105:
        errors.append(f"SKILL.md line count ({line_count}) must stay strictly under 105 lines for lean context loading.")

    fm, _body, fm_errors = parse_markdown_frontmatter(skill_text)
    errors.extend([f"SKILL.md: {e}" for e in fm_errors])
    if sorted(fm.keys()) != ["description", "name"]:
        errors.append(f"SKILL.md frontmatter keys must be strictly ['description', 'name'], got {sorted(fm.keys())}.")
    expected_name = fm.get("name") if gemini_bundle else skill_name
    if not fm.get("name") or fm.get("name") != expected_name:
        errors.append(f"SKILL.md frontmatter name '{fm.get('name')}' != '{expected_name}'.")
    desc = fm.get("description", "")
    if len(desc) < 40 or len(desc) > 1024:
        errors.append(f"SKILL.md description length {len(desc)} outside 40..1024.")
    if "use when" not in desc.lower():
        errors.append("SKILL.md description missing 'Use when' trigger phrase for Gemini packager.")
    combined_meta = f"{fm.get('name', '')} {desc}".lower()
    for trap in CATEGORY_TRAP_SUBSTRINGS:
        if trap in combined_meta:
            errors.append(f"Category keyword trap '{trap}' found in name/description; would leave Agent Workflow.")

    if not gemini_bundle:
        openai_yaml = skill_dir / "agents" / "openai.yaml"
        if not openai_yaml.is_file():
            errors.append("Missing agents/openai.yaml.")
        else:
            oy_text = openai_yaml.read_text(encoding="utf-8")
            for key in ("display_name:", "short_description:", "default_prompt:", f"${skill_name}"):
                if key not in oy_text:
                    errors.append(f"agents/openai.yaml missing '{key}'.")

        plugin_json = skill_dir / ".claude-plugin" / "plugin.json"
        if not plugin_json.is_file():
            errors.append("Missing .claude-plugin/plugin.json.")
        else:
            try:
                pj = json.loads(plugin_json.read_text(encoding="utf-8"))
                if pj.get("name") != skill_name:
                    errors.append(".claude-plugin/plugin.json name mismatch.")
                if not re.fullmatch(r"\d+\.\d+\.\d+", str(pj.get("version", ""))):
                    errors.append(".claude-plugin/plugin.json version invalid.")
            except json.JSONDecodeError as exc:
                errors.append(f".claude-plugin/plugin.json invalid JSON: {exc}")

        license_file = skill_dir / "LICENSE"
        if not license_file.is_file():
            errors.append("Missing LICENSE file.")
        elif "Rahil Pirani" not in license_file.read_text(encoding="utf-8"):
            errors.append("LICENSE missing upstream 'Rahil Pirani' MIT attribution.")

    notices_file = skill_dir / "THIRD-PARTY-NOTICES.md"
    if not notices_file.is_file():
        errors.append("Missing THIRD-PARTY-NOTICES.md file.")
    else:
        nt_text = notices_file.read_text(encoding="utf-8")
        if "Rahil Pirani" not in nt_text or "rahilp/second-brain-cloudflare" not in nt_text:
            errors.append("THIRD-PARTY-NOTICES.md missing upstream provenance details.")

    md_corpus = skill_text
    for rel_glob in ("references/*.md", "assets/*.md", "THIRD-PARTY-NOTICES.md"):
        for target in sorted(skill_dir.glob(rel_glob)):
            md_corpus += "\n" + target.read_text(encoding="utf-8")
            prose_errs = check_prose_file(target, require_boundaries=False, check_author_leak=True)
            errors.extend([f"{target.relative_to(skill_dir).as_posix()}: {e}" for e in prose_errs])

    skill_prose_errs = check_prose_file(skill_md, require_boundaries=False, check_author_leak=True)
    errors.extend([f"SKILL.md: {e}" for e in skill_prose_errs])

    for tool_name in MCP_TOOLS_20:
        if f"`{tool_name}`" not in md_corpus and tool_name not in md_corpus:
            errors.append(f"Documentation missing coverage for MCP tool '{tool_name}'.")

    required_concepts = (
        ("Concise Reply", "Concise reply focus and bare created-UUID output rule"),
        ("content.slice(0, 500)", "500-character classifyEntry capture window"),
        ("importance_score", "D1 importance_score mechanism and 0-to-5 admission gating"),
        ("vector_ids", "D1 vector_ids indexability tracking"),
        ("CHUNK_MAX_CHARS", "1,600-character CHUNK_MAX_CHARS neuron budget"),
        ("10,000", "Cloudflare Free Plan 10,000 neurons/day budget ceiling"),
        ("/vectorize-pending", "POST /vectorize-pending repair endpoint"),
        ("/classify-pending", "POST /classify-pending tag backfill vs importance_score limitation"),
        ("Index now", "Dashboard UI Index now vector backfill action"),
        ("email-gmail", "Gmail integration provider contract"),
        ("calendar-google", "Calendar integration provider contract"),
        ("notion", "Notion integration provider contract"),
        ("SOURCE_LIFT_WORDS", "Source-lift recall behavior for connected mirrors"),
    )
    for token, label in required_concepts:
        if token not in md_corpus:
            errors.append(f"Documentation missing required coverage: {label} ('{token}').")

    inline_skill_tokens = (
        ("importance_score", "Inline SKILL.md importance_score gating rule"),
        ("vector_ids", "Inline SKILL.md vector_ids searchability rule"),
        ("1,600", "Inline SKILL.md single-chunk neuron budget rule"),
        ("supersedes", "Inline SKILL.md replacement remember + supersedes repair path"),
        ("volatility", "Inline SKILL.md lifespan mapping rule"),
    )
    for token, label in inline_skill_tokens:
        if token not in skill_text:
            errors.append(f"SKILL.md missing required inline rule: {label} ('{token}').")

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for sf in sorted(scripts_dir.rglob("*")):
            if not sf.is_file():
                continue
            if "__pycache__" in sf.parts or sf.suffix == ".pyc":
                continue
            if sf.suffix.lower() in (".js", ".mjs", ".cjs", ".ts"):
                errors.append(f"Raw JS/TS file '{sf.name}' breaks pure-Python Gemini sandbox compliance.")
            if sf.suffix.lower() == ".py":
                py_text = sf.read_text(encoding="utf-8")
                forbidden_future = "from __future__" + " import annotations"
                if forbidden_future in py_text:
                    errors.append(f"{sf.name}: must omit '{forbidden_future}'.")
                for line_no, line in enumerate(py_text.splitlines(), 1):
                    if (PROTO_HTTP in line or PROTO_HTTPS in line) and "127.0.0.1" not in line and "localhost" not in line:
                        errors.append(f"{sf.name}:{line_no}: raw URL literal triggers Gemini packager network warning.")

    return errors


# ── Linting Functions ────────────────────────────────────────────────────────


def predict_query_intent(query: str) -> str:
    """Match upstream src/recall/query-profile.ts intent routing."""
    clean = query.strip()
    if CAUSAL_INTENT_RE.search(clean):
        return "causal"
    if CHRONOLOGY_INTENT_RE.search(clean):
        return "chronology"
    if CURRENT_INTENT_RE.search(clean):
        return "current"
    return "direct"


def inspect_source_lift(query: str, tag: str | None = None) -> dict[str, Any]:
    """Match upstream src/recall/source-trust.ts source lift and collapse lift triggers."""
    q_tokens = set(re.findall(r"[a-z0-9-]+", query.lower()))
    q_lower = query.lower()
    matched = sorted(t for t in SOURCE_LIFT_WORDS if t in q_tokens)
    for phrase in SOURCE_LIFT_PHRASES:
        if phrase in q_lower:
            matched.append(phrase)
    tag_lower = (tag or "").strip().lower()
    tag_matched = bool(
        tag_lower
        and (
            tag_lower in MIRROR_WRITTEN_TAGS
            or tag_lower in SOURCE_LIFT_WORDS
            or tag_lower in MIRRORED_SOURCES
        )
    )
    source_lift = bool(matched) or tag_matched
    collapse_lift = source_lift or bool(ENUMERATE_RE.search(query))
    return {
        "source_lift": source_lift,
        "collapse_lift": collapse_lift,
        "matched_source_terms": matched,
        "tag_lift": tag_matched,
    }


def _is_enabled_flag(val: Any) -> bool:
    """Interpret boolean or legacy string decision/standing flags without treating False as enabled."""
    if val is None or val is False:
        return False
    if isinstance(val, str):
        stripped = val.strip().lower()
        return bool(stripped) and stripped != "false"
    return bool(val)


def estimate_chunks(text: str) -> int:
    """Return upstream CHUNK_MAX_CHARS (1,600-char, 200-char overlap) embedding chunk count."""
    if not text or not text.strip():
        return 0
    if len(text) <= CHUNK_MAX_CHARS:
        return 1
    step = CHUNK_MAX_CHARS - CHUNK_OVERLAP_CHARS
    return 1 + math.ceil((len(text) - CHUNK_MAX_CHARS) / step)


def classify_importance_tier(
    text: str,
    tags: list[str] | None = None,
    volatility: str | None = None,
    decision: Any = None,
    standing: Any = None,
    owed_by: str | None = None,
    owed_to: str | None = None,
    source: str | None = None,
    expected_importance: int | None = None,
) -> dict[str, Any]:
    """Predict upstream 0-5 importance gate tier and Cloudflare chunk cost."""
    clean = text.strip()
    chunks = estimate_chunks(text)
    window = text[:CLASSIFY_WINDOW_CHARS]
    tag_set = {str(t).lower() for t in (tags or [])}
    tokens = tokenize(clean)
    substantive = [t for t in tokens if t not in QUERY_FRAME_WORDS and t not in STOP_WORDS]
    warnings: list[str] = []

    is_decision = _is_enabled_flag(decision)
    is_standing = _is_enabled_flag(standing)
    crit_hits = len(CLASSIFIER_CRITICAL_RE.findall(window))
    ep_hits = len(CLASSIFIER_EPISODIC_RE.findall(window))
    sem_hits = len(CLASSIFIER_SEMANTIC_RE.findall(window))
    minor_hits = len(CLASSIFIER_MINOR_RE.findall(window))
    has_lead_cue = bool(re.match(r"^\s*(?:decision|durable\s+rule|rule|goal|root\s+cause)\s*:", window, re.I))
    has_cjk = bool(re.search(r"[\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af]", clean))
    has_structured_marker = bool(re.search(r"(?:20\d{2}-\d{2}-\d{2}|[0-9a-f]{8}-)", clean, re.I))
    has_meta_signal = is_decision or is_standing or owed_by is not None or owed_to is not None or volatility == "durable"

    if not clean or TRIVIAL_CHATTER_RE.fullmatch(clean) or (
        len(substantive) <= 4
        and not has_structured_marker
        and not has_lead_cue
        and crit_hits == 0
        and sem_hits == 0
        and ep_hits == 0
        and not has_meta_signal
        and not has_cjk
    ):
        tier = 0
        action = "skip"
        rationale = "Trivial chatter or sparse fragment without durable rule, decision, or concrete milestone."
        warnings.append(
            "Importance tier is 0 (trivial or low-signal chatter); skip remember to protect Cloudflare's 10,000 neurons/day cap."
        )
    else:
        has_durable_meta = volatility == "durable" or is_decision or is_standing or "status:canonical" in tag_set
        if crit_hits >= 2 or (crit_hits >= 1 and (sem_hits >= 1 or is_decision or is_standing or (has_durable_meta and has_lead_cue))):
            tier = 5 if (crit_hits >= 2 and has_durable_meta) or is_decision or "status:canonical" in tag_set or (has_lead_cue and has_durable_meta) else 4
            action = "store_critical"
            rationale = "Critical rule, decision, goal, or invariant front-loaded inside the 500-char classifier window."
        elif minor_hits >= 1 or volatility == "volatile":
            tier = 1 if minor_hits >= 2 else 2
            action = "store_compact"
            rationale = "Minor or short-lived working note; keep concise and temporary."
        elif ep_hits >= 1 or sem_hits >= 1 or crit_hits >= 1 or volatility == "state" or owed_by is not None or owed_to is not None:
            tier = 3
            action = "store_standard"
            rationale = "Useful project context or timestamped milestone."
        else:
            tier = 2
            action = "store_compact"
            rationale = "General informational note without strong critical or rule cues in the first 500 chars."

    if str(source or "").lower() in MIRRORED_SOURCES and chunks > 1:
        warnings.append("Mirrored sources index only chunk 1 (1,600 chars) in Vectorize; keep key mirror context near the top.")

    if chunks > 1:
        warnings.append(
            f"Payload splits into {chunks} chunks across CHUNK_MAX_CHARS (1,600 chars each, 200-char overlap), raising Workers AI neuron burn toward the {DAILY_FREE_NEURONS} neurons/day free cap; distill to <= 1,600 chars when practical."
        )

    if expected_importance is not None:
        if expected_importance == 0:
            warnings.append("expected_importance=0 indicates non-memorable trivia; do not call remember.")
        elif expected_importance >= 4:
            if tier < 4:
                warnings.append(
                    f"Opening 500 chars predict importance {tier} rather than {expected_importance}; front-load 'Decision:', 'Durable rule:', 'Goal:', or 'Root cause:'."
                )
            if volatility not in ("durable", "state") and not is_decision and not is_standing:
                warnings.append(
                    "Critical entry (importance >= 4) lacks explicit lifespan volatility ('durable' or 'state') or decision metadata."
                )
            if not any(t.startswith("project:") for t in tag_set):
                warnings.append(
                    "Pair critical entries with explicit project metadata (project:<slug>) and causal link calls (part_of_project, caused_by, supersedes, decided) after remember."
                )

    return {
        "tier": tier,
        "action": action,
        "estimated_chunks": chunks,
        "rationale": rationale,
        "warnings": warnings,
    }


def analyze_classifier_window(
    text: str,
    expected_kind: str | None = None,
    expected_importance: int | None = None,
    tags: list[str] | None = None,
    volatility: str | None = None,
    decision: str | None = None,
    standing: str | None = None,
    owed_by: str | None = None,
    owed_to: str | None = None,
    source: str | None = None,
) -> dict[str, Any]:
    """Analyze how upstream classifyEntry (content.slice(0, 500)) scores capture text."""
    window = text[:CLASSIFY_WINDOW_CHARS]
    warnings: list[str] = []
    if PREAMBLE_RE.match(window):
        warnings.append(
            "Opening text begins with wrapper tags or chatbot preamble inside the 500-char classifier window; front-load the concrete subject and decision instead."
        )

    ep_hits = len(CLASSIFIER_EPISODIC_RE.findall(window))
    sem_hits = len(CLASSIFIER_SEMANTIC_RE.findall(window))
    if ep_hits > sem_hits:
        predicted_kind = "episodic"
    elif sem_hits > ep_hits:
        predicted_kind = "semantic"
    elif ep_hits > 0:
        predicted_kind = "mixed"
    else:
        predicted_kind = "ambiguous"

    if len(text) > CLASSIFY_WINDOW_CHARS and ep_hits == 0 and sem_hits == 0:
        warnings.append(
            "Opening 500 chars lack clear episodic date/event markers or semantic rule signals while text exceeds 500 chars; classifyEntry reads only content[:500]."
        )

    if expected_kind is not None:
        if expected_kind not in KIND_VALUES:
            warnings.append(f"expected_kind '{expected_kind}' should be 'episodic' or 'semantic'.")
        elif predicted_kind != expected_kind:
            warnings.append(
                f"Opening 500 chars signal '{predicted_kind}' rather than expected_kind='{expected_kind}'; refine the first two sentences before saving."
            )

    hedged = bool(HEDGE_RE.search(window))
    if hedged:
        warnings.append(
            "Opening 500 chars contain hedging terms ('maybe', 'tentative', 'draft', 'not sure'); classifyEntry avoids canonical=true on hedged statements."
        )

    ambiguous_dates = [
        m.group(0)
        for m in AMBIGUOUS_SLASH_DATE_RE.finditer(window)
        if int(m.group(1)) <= 12 and int(m.group(2)) <= 12 and int(m.group(1)) != int(m.group(2))
    ]
    if ambiguous_dates:
        warnings.append(
            f"Ambiguous slash date(s) {ambiguous_dates} in content[:500] are skipped by extractUnambiguousDate; use YYYY-MM-DD."
        )

    tier_info = classify_importance_tier(
        text=text,
        tags=tags,
        volatility=volatility,
        decision=decision,
        standing=standing,
        owed_by=owed_by,
        owed_to=owed_to,
        source=source,
        expected_importance=expected_importance,
    )
    warnings.extend(tier_info["warnings"])

    return {
        "window_chars": len(window),
        "predicted_kind": predicted_kind,
        "predicted_importance": tier_info["tier"],
        "importance_action": tier_info["action"],
        "estimated_chunks": tier_info["estimated_chunks"],
        "importance_rationale": tier_info["rationale"],
        "canonical_signal": "hedged" if hedged else "clear",
        "episodic_signals": ep_hits,
        "semantic_signals": sem_hits,
        "warnings": warnings,
    }


def lint_disclosures(text: str, expected_ids: list[str] | None = None, expect_zero: bool = False) -> dict[str, Any]:
    """Verify bare trailing created-UUID line without verbose headers, prose, or unrequested read IDs."""
    errors: list[str] = []
    warnings: list[str] = []

    if re.search(r"(?:^|\n)(?:#+\s*|\*\*)?Memory IDs?(?: Used| Disclosed)\b", text, re.IGNORECASE):
        errors.append("Verbose Memory IDs block is prohibited; emit only bare newly created UUIDs on one trailing line.")

    non_empty = [ln.strip() for ln in text.splitlines() if ln.strip()]
    tail = non_empty[-1] if non_empty else ""
    uuid_or_id_re = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)
    local_id_re = re.compile(r"^(?:sb-[A-Za-z0-9_-]{6,}|[A-Za-z0-9_-]{12,})$")
    parts = [p.strip().strip("`") for p in tail.split(",") if p.strip()]
    expected_set = set(expected_ids or [])

    tail_looks_like_ids = bool(parts) and all(
        uuid_or_id_re.match(p) or p in expected_set or (local_id_re.match(p) and ("-" in p or "_" in p))
        for p in parts
    )
    disclosed_ids = parts if tail_looks_like_ids else []

    if re.search(r"^[-\*\d.\s`]*[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\s*:", tail, re.IGNORECASE):
        errors.append("Per-ID explanation text is prohibited; emit bare comma-separated UUID(s) only.")

    if expect_zero:
        if disclosed_ids:
            errors.append(f"Zero-write turn must not emit trailing memory IDs: {disclosed_ids}")
    elif expected_ids is not None:
        if not expected_ids:
            if disclosed_ids:
                errors.append(f"Zero expected IDs yet trailing IDs found: {disclosed_ids}")
        else:
            if not disclosed_ids:
                errors.append("Missing single bare trailing line of created memory UUID(s).")
            else:
                missing = [eid for eid in expected_ids if eid not in disclosed_ids]
                extra = [did for did in disclosed_ids if did not in expected_set]
                if missing:
                    errors.append(f"Missing created memory ID(s) in trailing line: {missing}")
                if extra:
                    errors.append(f"Unexpected or read-only memory ID(s) present in trailing line: {extra}")
    elif not disclosed_ids:
        errors.append("Expected a single bare trailing line of created memory UUID(s) or pass --expect-zero.")

    return {
        "ok": len(errors) == 0,
        "disclosed_ids": disclosed_ids,
        "count": len(disclosed_ids),
        "errors": errors,
        "warnings": warnings,
    }


def lint_recall_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate recall query framing, filters, bounds, source lift, and Free-plan CPU safety."""
    errors: list[str] = []
    warnings: list[str] = []
    query = str(payload.get("query", "")).strip()
    if not query:
        errors.append("query is required and cannot be empty.")

    tokens = tokenize(query)
    substantive = [t for t in tokens if t not in QUERY_FRAME_WORDS and t not in STOP_WORDS]
    if query and not substantive:
        errors.append("query contains only framing words; add concrete nouns, slugs, or IDs.")
    if re.fullmatch(r"(?:it|that|this|they|them|the project|the last one)", query.lower()):
        errors.append("query uses unresolved pronouns; name the explicit subject.")

    top_k = payload.get("topK", 5)
    if not isinstance(top_k, int) or isinstance(top_k, bool) or not (1 <= top_k <= MAX_TOPK):
        errors.append(f"topK must be an integer in 1..{MAX_TOPK}.")

    hops = payload.get("hops", 0)
    if not isinstance(hops, int) or isinstance(hops, bool) or not (0 <= hops <= MAX_HOPS):
        errors.append(f"hops must be an integer in 0..{MAX_HOPS}.")

    as_of = payload.get("as_of")
    after = payload.get("after")
    before = payload.get("before")
    if as_of is not None and (after is not None or before is not None):
        errors.append("as_of is mutually exclusive with after and before.")

    project = payload.get("project")
    if project is not None:
        if not PROJECT_SLUG_RE.fullmatch(str(project)):
            errors.append("project slug must match ^[a-z0-9][a-z0-9_-]{0,63}$.")
    tag = payload.get("tag")
    kind = payload.get("kind")
    if kind is not None and kind not in KIND_VALUES:
        errors.append(f"kind must be one of {KIND_VALUES}.")

    if isinstance(hops, int) and hops > 0 and (project or tag):
        warnings.append(
            "Free-plan CPU caution: hops > 0 combined with project or tag invokes memberFirst unbounded vector scan and O(N^3) MMR. Prefer hops=0 on broad sweeps or use connections(id) on top hits."
        )

    lift_info = inspect_source_lift(query, str(tag) if tag is not None else None)
    if MIRROR_HINT_WORDS_RE.search(query) and not lift_info["source_lift"]:
        warnings.append(
            "Query touches mail, calendar, or workspace concepts without triggering source_lift; include explicit source keywords ('gmail', 'email', 'calendar', 'meeting', 'notion') or matching tag so mirrored hits are not suppressed."
        )

    return {
        "ok": len(errors) == 0,
        "intent": predict_query_intent(query),
        "mirror_lift": lift_info,
        "errors": errors,
        "warnings": warnings,
    }


def lint_write_payload(
    payload: dict[str, Any],
    mode: str = "remember",
    expected_kind: str | None = None,
    expected_importance: int | None = None,
) -> dict[str, Any]:
    """Validate remember, append, or update payload against Worker and classifyEntry contracts."""
    errors: list[str] = []
    warnings: list[str] = []
    classifier_preview: dict[str, Any] | None = None

    content = payload.get("content")
    addition = payload.get("addition")
    text_body = addition if mode == "append" else content

    if mode == "remember":
        if not isinstance(text_body, str) or not text_body.strip():
            errors.append("content must be a non-empty string.")
    elif mode == "append":
        if not isinstance(text_body, str) or not text_body.strip():
            errors.append("addition must be a non-empty string.")
    elif mode == "update":
        has_valid = "valid_from" in payload or "valid_until" in payload
        if content is not None and (not isinstance(content, str) or not content.strip()):
            errors.append("content must be a non-empty string when provided on update.")
        if content is None and not has_valid:
            errors.append("update requires content unless changing only valid_from or valid_until.")
        if content is None and ("tags" in payload or "volatility" in payload):
            errors.append("update requires content whenever tags or volatility are supplied.")
        if content is not None and "valid_from" in payload and payload.get("valid_from") is not None:
            errors.append("update forbids combining valid_from with content.")

    if isinstance(text_body, str):
        if "\x00" in text_body:
            errors.append("text payload cannot contain NUL bytes.")
        byte_len = len(text_body.encode("utf-8"))
        if byte_len > MAX_CONTENT_BYTES:
            errors.append(f"UTF-8 byte length {byte_len} exceeds 128 KB limit ({MAX_CONTENT_BYTES} bytes).")
        if byte_len > 32_768:
            warnings.append("Payload exceeds 32 KB quarantine scan ceiling and will be held as quarantine:too_long.")
        if BANNED_AI_RE.search(text_body) or "\u2014" in text_body or "\u2013" in text_body or " -- " in text_body:
            warnings.append("Content contains AI filler words or em/en/double-hyphen dashes; apply humanizer before saving.")
        if mode in ("remember", "update"):
            raw_tags = payload.get("tags")
            preview_tags = [str(t) for t in raw_tags] if isinstance(raw_tags, list) else []
            if payload.get("project") and f"project:{payload['project']}" not in preview_tags:
                preview_tags.append(f"project:{payload['project']}")
            classifier_preview = analyze_classifier_window(
                text_body,
                expected_kind=expected_kind,
                expected_importance=expected_importance,
                tags=preview_tags,
                volatility=payload.get("volatility"),
                decision=payload.get("decision"),
                standing=payload.get("standing"),
                owed_by=payload.get("owed_by"),
                owed_to=payload.get("owed_to"),
                source=payload.get("source"),
            )
            warnings.extend(classifier_preview["warnings"])
            if mode == "update" and expected_importance is not None:
                warnings.append(
                    "Upstream update re-indexes vectors only and never updates importance_score; use a concise remember replacement plus supersedes link for critical 0-star entries."
                )

    tags = payload.get("tags")
    if tags is not None:
        if not isinstance(tags, list):
            errors.append("tags must be an array of strings.")
        else:
            _cleaned, stripped, tag_errs = normalize_tags([str(x) for x in tags], strip_reserved=True)
            errors.extend(tag_errs)
            if stripped:
                warnings.append(f"Reserved tags stripped by server: {stripped}")
            if any(str(x).lower().startswith(("capsule:", "capsule-slot:")) for x in tags) and mode == "update":
                warnings.append("Supplying any capsule tag on update clears and replaces both capsule namespaces.")

    if payload.get("project") is not None and not PROJECT_SLUG_RE.fullmatch(str(payload["project"])):
        errors.append("project slug must match ^[a-z0-9][a-z0-9_-]{0,63}$.")

    if payload.get("volatility") is not None and payload["volatility"] not in VOLATILITY_VALUES:
        errors.append(f"volatility must be one of {VOLATILITY_VALUES}.")

    if payload.get("when_kind") is not None:
        if payload["when_kind"] not in WHEN_KINDS:
            errors.append(f"when_kind must be one of {WHEN_KINDS}.")
        if payload.get("when") is None:
            errors.append("when_kind requires when.")

    if payload.get("when") is not None and parse_timestamp_ms(payload.get("when")) is None:
        errors.append("when must be a parseable date, ISO datetime, or epoch ms.")

    special_modes = 0
    if _is_enabled_flag(payload.get("standing")):
        special_modes += 1
        if isinstance(payload["standing"], str) and len(payload["standing"]) > MAX_STANDING_LEN:
            errors.append(f"standing exceeds {MAX_STANDING_LEN} chars.")
    if _is_enabled_flag(payload.get("decision")):
        special_modes += 1
        conf = payload.get("confidence")
        if conf is not None:
            if not isinstance(conf, (int, float)) or isinstance(conf, bool) or not math.isfinite(conf) or conf <= 0 or conf > 1:
                errors.append("confidence must be in (0, 1] (clamped server-side to 0.05..0.95).")
        csrc = payload.get("confidence_source")
        if csrc is not None and csrc not in CONFIDENCE_SOURCES:
            errors.append(f"confidence_source must be one of {CONFIDENCE_SOURCES}.")
    if payload.get("owed_by") is not None or payload.get("owed_to") is not None:
        special_modes += 1
        if payload.get("owed_by") is not None and payload.get("owed_to") is not None:
            errors.append("owed_by and owed_to are mutually exclusive.")
        for fld in ("owed_by", "owed_to"):
            val = payload.get(fld)
            if val is not None and len(str(val)) > MAX_COUNTERPARTY_LEN:
                errors.append(f"{fld} exceeds {MAX_COUNTERPARTY_LEN} chars.")

    if special_modes > 1:
        errors.append("standing, decision, and commitments (owed_by/owed_to) are mutually exclusive.")

    return {
        "ok": len(errors) == 0,
        "classifier_preview": classifier_preview,
        "errors": errors,
        "warnings": warnings,
    }


def lint_link_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate directional link rules, workspace parity, and episodic type gates."""
    errors: list[str] = []
    source_id = str(payload.get("source_id", "")).strip()
    target_id = str(payload.get("target_id", "")).strip()
    edge_type = str(payload.get("type", "relates_to"))
    if not source_id or not target_id:
        errors.append("source_id and target_id are required.")
    elif source_id == target_id:
        errors.append("Cannot link an entry to itself.")
    if edge_type not in EDGE_TYPES:
        errors.append(f"type must be one of {EDGE_TYPES}.")
    sw = payload.get("source_workspace")
    tw = payload.get("target_workspace")
    if sw is not None and tw is not None and sw != tw:
        errors.append("Cross-workspace link refused: source and target must belong to the same workspace.")
    if edge_type in EPISODIC_EDGE_TYPES:
        sk = payload.get("source_kind")
        tk = payload.get("target_kind")
        if sk != "episodic" or tk != "episodic":
            errors.append(f"Edge type '{edge_type}' requires both source and target to carry kind:episodic.")
    return {"ok": len(errors) == 0, "errors": errors, "warnings": []}


def lint_capsule_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate prompt-capsule.v1 blueprint slots, status, duplicates, and 12 KB cap."""
    errors: list[str] = []
    kind = payload.get("kind", "core")
    if kind not in ("core", "project"):
        return {"ok": False, "errors": ["kind must be 'core' or 'project'."], "char_count": 0}
    project_id = payload.get("project_id")
    if kind == "project" and not project_id:
        errors.append("project_id is required when kind='project'.")
    if kind == "core" and project_id:
        errors.append("project_id is forbidden when kind='core'.")

    allowed_slots = CORE_SLOTS if kind == "core" else PROJECT_SLOTS
    expected_base = "capsule:core" if kind == "core" else f"capsule:project:{project_id}"
    entries = payload.get("entries", [])
    by_slot: dict[str, str] = {}
    seen_slots: set[str] = set()

    for idx, entry in enumerate(entries):
        tags = [str(t).lower() for t in entry.get("tags", [])]
        content = str(entry.get("content", ""))
        if "\x00" in content or any("\x00" in t for t in tags):
            errors.append(f"Entry {idx} contains NUL byte.")
        statuses = [t for t in tags if t.startswith("status:")]
        if statuses != ["status:canonical"]:
            errors.append(f"Entry {idx} must carry strictly ['status:canonical']; got {statuses}.")
        bases = [t for t in tags if t.startswith("capsule:")]
        if bases != [expected_base]:
            errors.append(f"Entry {idx} base tags must equal ['{expected_base}']; got {bases}.")
        slots = [t.split(":", 1)[1] for t in tags if t.startswith("capsule-slot:")]
        if len(slots) != 1 or slots[0] not in allowed_slots:
            errors.append(f"Entry {idx} capsule-slot invalid: {slots} (allowed: {allowed_slots}).")
            continue
        slot = slots[0]
        if slot in seen_slots:
            errors.append(f"Duplicate canonical slot '{slot}'.")
        seen_slots.add(slot)
        normalized_content = "\n".join(line.rstrip() for line in content.replace("\r\n", "\n").splitlines()).strip()
        if not normalized_content:
            errors.append(f"Entry {idx} ({slot}) has empty normalized content.")
        by_slot[slot] = normalized_content

    ordered_sections = [{"slot": s, "content": by_slot[s]} for s in allowed_slots if s in by_slot]
    serialized = json.dumps({"schema": "prompt-capsule.v1", "kind": kind, "sections": ordered_sections}, indent=2)
    if len(serialized) > MAX_CAPSULE_CHARS:
        errors.append(f"Serialized capsule length {len(serialized)} exceeds 12,000 character cap.")
    return {"ok": len(errors) == 0, "errors": errors, "char_count": len(serialized), "serialized": serialized}


# ── Offline Second Brain Fallback Store ──────────────────────────────────────


def empty_store() -> dict[str, Any]:
    """Return initial offline store state."""
    return {
        "schema_version": 3,
        "workspaces": {
            "personal": {"id": "personal", "layer": "personal", "name": "Personal"},
            "company": {"id": "company", "layer": "company", "name": "Company", "memberCount": 1, "primary": True},
        },
        "projects": {},
        "entries": {},
        "trash": {},
        "edges": [],
        "events": [],
        "versions": {},
        "groups": {},
    }


class OfflineBrain:
    """Deterministic file-backed Second Brain mirror under .second-brain/."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.store_path = self.root / "store.json"
        self.md_path = self.root / "memories.md"

    def init(self) -> dict[str, Any]:
        self.root.mkdir(parents=True, exist_ok=True)
        if not self.store_path.exists():
            self._save(empty_store())
        else:
            self._write_markdown(self._load())
        return {"ok": True, "root": str(self.root), "store": str(self.store_path), "memories_md": str(self.md_path)}

    def _load(self) -> dict[str, Any]:
        if not self.store_path.exists():
            raise FileNotFoundError(f"Offline brain not initialized at {self.root}. Run 'init' first.")
        return json.loads(self.store_path.read_text(encoding="utf-8"))

    def _save(self, data: dict[str, Any]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.store_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        self._write_markdown(data)

    def _write_markdown(self, data: dict[str, Any]) -> None:
        lines = [
            "# Offline Second Brain Memories Ledger",
            "",
            f"Projects: {len(data['projects'])} | Active entries: {len(data['entries'])} | Trash entries: {len(data['trash'])} | Edges: {len(data['edges'])}",
            "",
        ]
        ordered = sorted(data["entries"].values(), key=lambda e: e["created_at"], reverse=True)
        for entry in ordered[:100]:
            date_s = fmt_date(entry["created_at"])
            proj = entry.get("project") or "unscoped"
            tags_s = ", ".join(entry.get("tags", [])) or "none"
            lines.append(f"- [{date_s}] `{entry['id']}` ({entry.get('workspace', 'personal')}, project: `{proj}`, tags: {tags_s})")
            preview = entry["content"].replace("\n", " ").strip()[:240]
            lines.append(f"  {preview}")
        self.md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _resolve_project_entries(self, data: dict[str, Any], slug: str) -> tuple[dict[str, Any] | None, list[str]]:
        proj = data["projects"].get(slug)
        if not proj:
            return None, sorted(data["projects"].keys())[:10]
        match_tags = {f"project:{slug}", *[a.lower() for a in proj.get("aliases", [])]}
        return match_tags, []

    def _record_version(self, data: dict[str, Any], entry: dict[str, Any], reason: str, event_id: str, now_ms: int) -> None:
        chain = data["versions"].setdefault(entry["id"], [])
        seq = (chain[-1]["seq"] + 1) if chain else 1
        chain.append(
            {
                "seq": seq,
                "created_at": now_ms,
                "reason": reason,
                "actor": entry.get("actor", "owner"),
                "channel": "offline-workbench",
                "content": entry["content"],
                "tags": list(entry["tags"]),
                "workspace": entry["workspace"],
                "valid_from": entry.get("valid_from"),
                "valid_until": entry.get("valid_until"),
                "when_at": entry.get("when_at"),
                "when_kind": entry.get("when_kind"),
                "event_id": event_id,
            }
        )
        if len(chain) > VERSION_KEEP:
            data["versions"][entry["id"]] = chain[-VERSION_KEEP:]

    def _record_event(self, data: dict[str, Any], entry_id: str, event: str, payload: dict[str, Any], now_ms: int, event_id: str | None = None) -> str:
        eid = event_id or str(uuid.uuid4())
        data["events"].append(
            {
                "id": eid,
                "entry_id": entry_id,
                "event": event,
                "created_at": now_ms,
                "actor": "owner",
                "payload": payload,
            }
        )
        return eid

    def list_teams(self) -> dict[str, Any]:
        data = self._load()
        company = data["workspaces"]["company"]
        return {"teams": [{"id": company["id"], "name": company["name"], "memberCount": company["memberCount"], "primary": True}]}

    def list_projects(self, workspace: str | None = None, include_archived: bool = False) -> dict[str, Any]:
        data = self._load()
        items = []
        for slug, proj in sorted(data["projects"].items()):
            if not include_archived and proj.get("status", "active") == "archived":
                continue
            if workspace and proj.get("workspace", "personal") != workspace:
                continue
            items.append(proj)
        return {"projects": items}

    def remember(
        self,
        content: str,
        tags: list[str] | None = None,
        project: str | None = None,
        source: str = "offline-workbench",
        volatility: str | None = None,
        workspace: str = "personal",
        when: str | int | None = None,
        when_kind: str | None = None,
        standing: str | None = None,
        decision: str | None = None,
        confidence: float | None = None,
        confidence_source: str | None = None,
        review_by: str | int | None = None,
        owed_by: str | None = None,
        owed_to: str | None = None,
        valid_from: str | int | None = None,
        valid_until: str | int | None = None,
        kind: str | None = None,
        quota_exhausted: bool = False,
    ) -> dict[str, Any]:
        payload = {
            "content": content,
            "tags": tags,
            "project": project,
            "volatility": volatility,
            "when": when,
            "when_kind": when_kind,
            "standing": standing,
            "decision": decision,
            "confidence": confidence,
            "confidence_source": confidence_source,
            "owed_by": owed_by,
            "owed_to": owed_to,
        }
        lint = lint_write_payload({k: v for k, v in payload.items() if v is not None}, mode="remember")
        if not lint["ok"]:
            return {"ok": False, "error": "; ".join(lint["errors"])}

        data = self._load()
        now_ms = utc_now_ms()
        cleaned_tags, stripped, _ = normalize_tags(tags, strip_reserved=True)

        # Preserve caller capsule: or kind: or status: tags while blocking reserved system namespaces.
        tokens_new = set(tokenize(content))
        is_capsule = any(t.startswith("capsule:") or t.startswith("capsule-slot:") for t in cleaned_tags)
        if tokens_new and not is_capsule:
            for existing in data["entries"].values():
                if existing["workspace"] != workspace:
                    continue
                if existing.get("valid_until") is not None and existing["valid_until"] <= now_ms:
                    continue
                tokens_old = set(tokenize(existing["content"]))
                if tokens_old:
                    sim = len(tokens_new & tokens_old) / math.sqrt(len(tokens_new) * len(tokens_old))
                    if sim >= 0.95:
                        return {"ok": False, "status": "blocked_duplicate", "match_id": existing["id"], "score": round(sim, 3)}

        final_tags = list(cleaned_tags)
        if project:
            if project not in data["projects"]:
                data["projects"][project] = {
                    "id": project,
                    "name": project,
                    "description": "",
                    "aliases": [],
                    "status": "active",
                    "workspace": workspace,
                    "created_at": now_ms,
                }
            ptag = f"project:{project}"
            if ptag not in final_tags:
                final_tags.append(ptag)
        if volatility and f"volatility:{volatility}" not in final_tags:
            final_tags.append(f"volatility:{volatility}")

        when_ms = parse_timestamp_ms(when)
        final_when_kind = (when_kind or "wake") if when_ms is not None else None
        if _is_enabled_flag(standing):
            final_tags.append("standing:active")
        if _is_enabled_flag(decision):
            final_tags.append("ledger:decision")
            if confidence is not None:
                clamped = max(0.05, min(0.95, round(round(confidence / 0.05) * 0.05, 2)))
                final_tags.append(f"confidence:{clamped:.2f}")
            if confidence_source is not None:
                final_tags.append(f"confidence-source:{confidence_source}")
            if review_by is not None and when_ms is None:
                when_ms = parse_timestamp_ms(review_by)
                final_when_kind = "due" if when_ms is not None else None
        if owed_by is not None:
            final_tags.extend(["task", "owed-to-me", f"counterparty:{owed_by.strip().lower()}"])
        if owed_to is not None:
            final_tags.extend(["task", f"counterparty:{owed_to.strip().lower()}"])

        recent_writes = sum(1 for ev in data["events"] if ev["event"] == "created" and now_ms - ev["created_at"] <= 600_000)
        hold_reasons = detect_quarantine_reasons(content, final_tags, burst_count=recent_writes + 1)
        if hold_reasons:
            final_tags = [t for t in final_tags if not t.startswith("status:")] + ["status:draft"] + [f"quarantine:{r}" for r in hold_reasons]
        else:
            if kind in KIND_VALUES and not quota_exhausted and not any(t.startswith("kind:") for t in final_tags):
                final_tags.append(f"kind:{kind}")
            if not any(t.startswith("status:") for t in final_tags) and not quota_exhausted:
                final_tags.append("status:draft")

        entry_id = str(uuid.uuid4())
        vf_ms = parse_timestamp_ms(valid_from) if valid_from is not None else now_ms
        vu_ms = parse_timestamp_ms(valid_until) if valid_until is not None else None
        if hold_reasons or quota_exhausted:
            sim_importance = 0
            sim_vectors: list[str] = []
            sim_indexed = False
        else:
            tier_res = lint.get("classifier_preview") or {}
            pred_imp = int(tier_res.get("predicted_importance", 2))
            sim_importance = max(1, pred_imp)
            chunks = max(1, int(tier_res.get("estimated_chunks", 1)))
            sim_vectors = [f"vec-{entry_id[:8]}-{idx}" for idx in range(chunks)]
            sim_indexed = True

        entry = {
            "id": entry_id,
            "content": content,
            "tags": final_tags,
            "project": project,
            "source": source,
            "workspace": workspace,
            "actor": "owner",
            "created_at": now_ms,
            "updated_at": now_ms,
            "valid_from": vf_ms,
            "valid_until": vu_ms,
            "when_at": when_ms,
            "when_kind": final_when_kind,
            "recall_count": 0,
            "importance_score": sim_importance,
            "vector_ids": sim_vectors,
            "indexed": sim_indexed,
        }
        data["entries"][entry_id] = entry
        eid = self._record_event(data, entry_id, "created", {"source": source, "channel": "offline-workbench"}, now_ms)
        self._record_version(data, entry, "created", eid, now_ms)
        self._save(data)
        return {
            "ok": True,
            "id": entry_id,
            "held": hold_reasons,
            "stripped_reserved_tags": stripped,
            "tags": final_tags,
            "importance_score": sim_importance,
            "indexed": sim_indexed,
            "vector_ids": sim_vectors,
        }

    def get(self, entry_id: str, version: int | None = None) -> dict[str, Any]:
        data = self._load()
        entry = data["entries"].get(entry_id)
        if not entry:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        if version is None:
            return {"ok": True, "entry": entry, "held": is_held(entry["tags"])}
        chain = data["versions"].get(entry_id, [])
        for idx, row in enumerate(chain):
            if row["seq"] == version:
                if idx == 0:
                    return {"ok": False, "error": f"No version prior to initial seq {version}."}
                prior = chain[idx - 1]
                return {"ok": True, "entry_id": entry_id, "version_before_seq": version, "content": prior["content"], "tags": prior["tags"]}
        return {"ok": False, "error": f"Version {version} not recorded for '{entry_id}'."}

    def _sync_entry_vectors(self, entry: dict[str, Any]) -> bool:
        """Keep vector_ids aligned with hold and deprecation eligibility."""
        if is_held(entry["tags"]) or entry_status(entry["tags"]) == "deprecated":
            entry["vector_ids"] = []
            entry["indexed"] = False
            return False
        chunks = estimate_chunks(entry["content"])
        entry["vector_ids"] = [f"vec-{entry['id'][:8]}-{idx}" for idx in range(chunks)]
        entry["indexed"] = True
        return True

    def append(
        self,
        entry_id: str,
        addition: str,
        volatility: str | None = None,
        when: str | int | None = None,
        when_kind: str | None = None,
    ) -> dict[str, Any]:
        lint = lint_write_payload({"addition": addition, "volatility": volatility, "when": when, "when_kind": when_kind}, mode="append")
        if not lint["ok"]:
            return {"ok": False, "error": "; ".join(lint["errors"])}
        data = self._load()
        entry = data["entries"].get(entry_id)
        if not entry:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        if entry.get("source", "").lower() in MANAGED_MIRROR_PROVIDERS:
            return {"ok": False, "error": f"This memory is synced from {entry['source']}. Edit it in {entry['source']} (the change syncs automatically), or disconnect the {entry['source']} integration to make it editable."}
        now_ms = utc_now_ms()
        new_content = f"{entry['content']}\n\n[Update {fmt_date(now_ms)}]: {addition.strip()}"
        if len(new_content.encode("utf-8")) > MAX_CONTENT_BYTES:
            return {"ok": False, "error": f"Combined content exceeds {MAX_CONTENT_BYTES} bytes."}
        entry["content"] = new_content
        entry["updated_at"] = max(now_ms, entry["updated_at"] + 1)
        entry["tags"] = [t for t in entry["tags"] if t != "stale:as-of"]
        if volatility:
            entry["tags"] = [t for t in entry["tags"] if not t.startswith("volatility:")] + [f"volatility:{volatility}"]
        if when is not None:
            entry["when_at"] = parse_timestamp_ms(when)
            entry["when_kind"] = when_kind or "wake"
        is_idx = self._sync_entry_vectors(entry)
        eid = self._record_event(data, entry_id, "appended", {"channel": "offline-workbench"}, now_ms)
        self._record_version(data, entry, "append", eid, now_ms)
        self._save(data)
        return {"ok": True, "id": entry_id, "updated_at": entry["updated_at"], "indexed": is_idx, "importance_score": entry.get("importance_score", 0)}

    def update(
        self,
        entry_id: str,
        content: str | None = None,
        tags: list[str] | None = None,
        volatility: str | None = None,
        valid_from: str | int | None = None,
        valid_until: str | int | None = None,
        clear_valid_until: bool = False,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if content is not None:
            payload["content"] = content
        if tags is not None:
            payload["tags"] = tags
        if volatility is not None:
            payload["volatility"] = volatility
        if valid_from is not None:
            payload["valid_from"] = valid_from
        if valid_until is not None or clear_valid_until:
            payload["valid_until"] = None if clear_valid_until else valid_until
        lint = lint_write_payload(payload, mode="update")
        if not lint["ok"]:
            return {"ok": False, "error": "; ".join(lint["errors"])}

        data = self._load()
        entry = data["entries"].get(entry_id)
        if not entry:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        if entry.get("source", "").lower() in MANAGED_MIRROR_PROVIDERS:
            return {"ok": False, "error": f"This memory is synced from {entry['source']}. Edit it in {entry['source']} (the change syncs automatically), or disconnect the {entry['source']} integration to make it editable."}

        now_ms = utc_now_ms()
        if content is not None:
            entry["content"] = content
            new_tags = list(entry["tags"])
            if tags is not None:
                cleaned, _stripped, _ = normalize_tags(tags, strip_reserved=True)
                new_tags = replace_tags_preserving_capsule_contract(new_tags, cleaned)
            if volatility is not None:
                new_tags = [t for t in new_tags if not t.startswith("volatility:")] + [f"volatility:{volatility}"]
            if entry_status(new_tags) == "canonical":
                stamp = f"edited-canonical:{datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
                new_tags = [t for t in new_tags if not t.startswith("edited-canonical:")] + [stamp]
            entry["tags"] = [t for t in new_tags if t != "stale:as-of" and t != "rolled-up"]
        if valid_from is not None:
            entry["valid_from"] = parse_timestamp_ms(valid_from)
        if clear_valid_until:
            entry["valid_until"] = None
        elif valid_until is not None:
            entry["valid_until"] = parse_timestamp_ms(valid_until)

        entry["updated_at"] = max(now_ms, entry["updated_at"] + 1)
        is_idx = self._sync_entry_vectors(entry)
        eid = self._record_event(data, entry_id, "updated", {"channel": "offline-workbench"}, now_ms)
        self._record_version(data, entry, "update", eid, now_ms)
        self._save(data)
        return {"ok": True, "id": entry_id, "tags": entry["tags"], "indexed": is_idx, "importance_score": entry.get("importance_score", 0)}

    def set_status(self, entry_id: str, status: str) -> dict[str, Any]:
        if status not in STATUS_VALUES:
            return {"ok": False, "error": f"status must be one of {STATUS_VALUES}."}
        data = self._load()
        entry = data["entries"].get(entry_id)
        if not entry:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        now_ms = utc_now_ms()
        old_status = entry_status(entry["tags"])
        entry["tags"] = [t for t in entry["tags"] if not t.startswith("status:")] + [f"status:{status}"]
        retracted_dependents: list[str] = []
        if status == "deprecated":
            for edge in data["edges"]:
                if edge["target_id"] == entry_id and edge["type"] in ("caused_by", "drawn_from", "decided"):
                    dep = data["entries"].get(edge["source_id"])
                    if dep and "retracted-source" not in dep["tags"]:
                        dep["tags"].append("retracted-source")
                        retracted_dependents.append(dep["id"])
                if edge["source_id"] == entry_id and edge["type"] == "supersedes":
                    target = data["entries"].get(edge["target_id"])
                    if target and target.get("valid_until") is not None:
                        target["valid_until"] = None
        elif old_status == "deprecated":
            for dep in data["entries"].values():
                if "retracted-source" in dep["tags"]:
                    dep["tags"] = [t for t in dep["tags"] if t != "retracted-source"]
        is_idx = self._sync_entry_vectors(entry)
        entry["updated_at"] = max(now_ms, entry["updated_at"] + 1)
        eid = self._record_event(data, entry_id, "status_changed", {"status": status, "retracted_dependents": retracted_dependents}, now_ms)
        self._record_version(data, entry, f"status:{status}", eid, now_ms)
        self._save(data)
        return {"ok": True, "id": entry_id, "status": status, "indexed": is_idx, "retracted_dependents": retracted_dependents}

    def share(self, entry_id: str, workspace: str = "company") -> dict[str, Any]:
        if workspace not in ("personal", "company"):
            return {"ok": False, "error": "workspace must be 'personal' or 'company'."}
        data = self._load()
        entry = data["entries"].get(entry_id)
        if not entry:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        old_ws = entry["workspace"]
        entry["workspace"] = workspace
        now_ms = utc_now_ms()
        for edge in data["edges"]:
            if edge["source_id"] == entry_id or edge["target_id"] == entry_id:
                edge["workspace"] = workspace
        self._record_event(data, entry_id, "shared" if workspace == "company" else "unshared", {"from": old_ws, "to": workspace}, now_ms)
        self._save(data)
        return {"ok": True, "id": entry_id, "workspace": workspace, "moved_from": old_ws}

    def forget(self, entry_id: str) -> dict[str, Any]:
        data = self._load()
        entry = data["entries"].get(entry_id)
        if not entry:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        now_ms = utc_now_ms()
        raw_bytes = len(json.dumps(entry).encode("utf-8"))
        del data["entries"][entry_id]
        if raw_bytes > TRASH_TIER3_BYTES:
            self._record_event(data, entry_id, "deleted", {"trash": False, "reason": "tier3"}, now_ms)
            self._save(data)
            return {"ok": True, "id": entry_id, "disposition": "tier3_permanent"}
        nonce = uuid.uuid4().hex[:12]
        data["trash"][entry_id] = {"entry": entry, "deleted_at": now_ms, "nonce": nonce, "reason": "forget"}
        self._record_event(data, entry_id, "deleted", {"trash": True, "nonce": nonce}, now_ms)
        self._save(data)
        return {"ok": True, "id": entry_id, "disposition": "trashed", "nonce": nonce, "retention_days": TRASH_RETENTION_DAYS}

    def undo(self, entry_id: str | None = None, to_version: int | None = None, group: str | None = None) -> dict[str, Any]:
        if bool(entry_id) == bool(group):
            return {"ok": False, "error": "Provide exactly one of entry_id or group."}
        data = self._load()
        now_ms = utc_now_ms()
        if group:
            members = data["groups"].get(group)
            if not members:
                return {"ok": False, "error": f"Unknown group '{group}'."}
            restored = []
            for mid in members:
                entry = data["entries"].get(mid)
                if entry and is_held(entry["tags"]):
                    entry["tags"] = [t for t in entry["tags"] if not t.startswith("quarantine:")]
                    self._sync_entry_vectors(entry)
                    restored.append(mid)
                elif mid in data["trash"]:
                    data["entries"][mid] = data["trash"].pop(mid)["entry"]
                    self._sync_entry_vectors(data["entries"][mid])
                    restored.append(mid)
            self._save(data)
            return {"ok": True, "group": group, "reverted_ids": restored, "remaining": 0}

        if entry_id in data["trash"] and to_version is None:
            tr = data["trash"].pop(entry_id)
            data["entries"][entry_id] = tr["entry"]
            self._record_event(data, entry_id, "restored", {"nonce": tr["nonce"]}, now_ms)
            self._save(data)
            out_res: dict[str, Any] = {"ok": True, "status": "restored", "id": entry_id}
            src = tr["entry"].get("source", "")
            if str(src).lower() in MANAGED_MIRROR_PROVIDERS:
                out_res["warning"] = f"Restored entry {entry_id}. {src} still controls sync state, so restore upstream if archived there."
            return out_res

        entry = data["entries"].get(entry_id)
        if not entry:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        if to_version is None and is_held(entry["tags"]):
            entry["tags"] = [t for t in entry["tags"] if not t.startswith("quarantine:")]
            is_idx = self._sync_entry_vectors(entry)
            self._record_event(data, entry_id, "released", {}, now_ms)
            self._save(data)
            return {"ok": True, "status": "released", "id": entry_id, "indexed": is_idx, "importance_score": entry.get("importance_score", 0)}
        if str(entry.get("source", "")).lower() in MANAGED_MIRROR_PROVIDERS:
            src = entry["source"]
            return {"ok": False, "error": f"This memory is synced from {src}. Change it in {src}; the change syncs back."}

        chain = data["versions"].get(entry_id, [])
        if to_version is not None:
            target = next((v for v in chain if v["seq"] == to_version), None)
            if not target:
                return {"ok": False, "error": f"Version {to_version} not found."}
        elif len(chain) >= 2:
            target = chain[-2]
        else:
            return {"ok": False, "error": "No earlier version to revert to."}

        entry["content"] = target["content"]
        entry["tags"] = list(target["tags"])
        entry["when_at"] = target.get("when_at")
        entry["when_kind"] = target.get("when_kind")
        entry["updated_at"] = max(now_ms, entry["updated_at"] + 1)
        is_idx = self._sync_entry_vectors(entry)
        eid = self._record_event(data, entry_id, "reverted", {"target_seq": target["seq"]}, now_ms)
        self._record_version(data, entry, "revert", eid, now_ms)
        self._save(data)
        return {"ok": True, "status": "reverted", "id": entry_id, "target_seq": target["seq"], "indexed": is_idx}

    def link(self, source_id: str, target_id: str, edge_type: str = "relates_to", weight: float = 1.0) -> dict[str, Any]:
        data = self._load()
        src = data["entries"].get(source_id)
        dst = data["entries"].get(target_id)
        if not src or not dst:
            return {"ok": False, "error": "Both source_id and target_id must exist."}
        lint = lint_link_payload(
            {
                "source_id": source_id,
                "target_id": target_id,
                "type": edge_type,
                "source_workspace": src["workspace"],
                "target_workspace": dst["workspace"],
                "source_kind": entry_kind(src["tags"]),
                "target_kind": entry_kind(dst["tags"]),
            }
        )
        if not lint["ok"]:
            return {"ok": False, "error": "; ".join(lint["errors"])}
        now_ms = utc_now_ms()
        for existing in data["edges"]:
            if existing["source_id"] == source_id and existing["target_id"] == target_id and existing["type"] == edge_type:
                return {"ok": True, "status": "already_exists", "edge": existing}
        edge = {
            "source_id": source_id,
            "target_id": target_id,
            "type": edge_type,
            "weight": weight,
            "provenance": "explicit",
            "workspace": src["workspace"],
            "created_at": now_ms,
        }
        data["edges"].append(edge)
        if edge_type == "supersedes" and dst.get("valid_until") is None:
            dst["valid_until"] = now_ms
        self._save(data)
        return {"ok": True, "edge": edge}

    def unlink(self, source_id: str, target_id: str, edge_type: str | None = None) -> dict[str, Any]:
        data = self._load()
        before_count = len(data["edges"])
        kept = []
        for edge in data["edges"]:
            pair_match = (edge["source_id"] == source_id and edge["target_id"] == target_id) or (
                edge["source_id"] == target_id and edge["target_id"] == source_id
            )
            type_match = edge_type is None or edge["type"] == edge_type
            if pair_match and type_match:
                continue
            kept.append(edge)
        data["edges"] = kept
        self._save(data)
        return {"ok": True, "removed": before_count - len(kept)}

    def connections(self, entry_id: str, edge_type: str | None = None, simulate_fanout_cap: bool = True) -> dict[str, Any]:
        data = self._load()
        if entry_id not in data["entries"]:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        neighbors: list[dict[str, Any]] = []
        for edge in data["edges"]:
            if edge["source_id"] == entry_id:
                other = data["entries"].get(edge["target_id"])
                if other:
                    neighbors.append({"direction": "outgoing", "type": edge["type"], "weight": edge.get("weight", 1.0), "neighbor": other})
            elif edge["target_id"] == entry_id:
                other = data["entries"].get(edge["source_id"])
                if other:
                    neighbors.append({"direction": "incoming", "type": edge["type"], "weight": edge.get("weight", 1.0), "neighbor": other})
        neighbors.sort(key=lambda n: (-float(n["weight"]), -n["neighbor"]["created_at"]))
        pool = neighbors[:GRAPH_FANOUT_CAP] if simulate_fanout_cap else neighbors
        if edge_type:
            pool = [n for n in pool if n["type"] == edge_type]
        return {"ok": True, "total_edges": len(neighbors), "capped_at": GRAPH_FANOUT_CAP if simulate_fanout_cap else None, "connections": pool}

    def history(self, entry_id: str) -> dict[str, Any]:
        data = self._load()
        versions = data["versions"].get(entry_id, [])
        events = [e for e in data["events"] if e["entry_id"] == entry_id]
        supersedes = [e for e in data["edges"] if e["type"] == "supersedes" and (e["source_id"] == entry_id or e["target_id"] == entry_id)]
        return {"ok": True, "entry_id": entry_id, "versions": versions, "events": events, "supersedes": supersedes}

    def list_recent(
        self,
        n: int = 10,
        project: str | None = None,
        tag: str | None = None,
        after: int | None = None,
        before: int | None = None,
        workspace: str | None = None,
        actor: str | None = None,
        in_trash: bool = False,
    ) -> dict[str, Any]:
        if not (1 <= n <= MAX_LIST_N):
            return {"ok": False, "error": f"n must be in 1..{MAX_LIST_N}."}
        data = self._load()
        if in_trash:
            if any(v is not None for v in (project, tag, after, before, actor)):
                return {"ok": False, "error": "in_trash=True forbids tag, project, after, before, and actor filters."}
            rows = sorted(data["trash"].values(), key=lambda t: (-t["deleted_at"], t["entry"]["id"]))
            if workspace:
                rows = [r for r in rows if r["entry"]["workspace"] == workspace]
            return {
                "ok": True,
                "in_trash": True,
                "items": [
                    {
                        "id": r["entry"]["id"],
                        "deleted_at": r["deleted_at"],
                        "nonce": r["nonce"],
                        "preview": "" if is_held(r["entry"]["tags"]) else r["entry"]["content"][:160],
                    }
                    for r in rows[:n]
                ],
            }

        project_tags = None
        if project:
            project_tags, known = self._resolve_project_entries(data, project)
            if project_tags is None:
                return {"ok": False, "error": f"unknown project '{project}'", "known_projects": known}

        matches = []
        for entry in sorted(data["entries"].values(), key=lambda e: (-e["updated_at"], -e["created_at"])):
            if is_held(entry["tags"]):
                continue
            if workspace and entry["workspace"] != workspace:
                continue
            if project_tags and not (project_tags & set(entry["tags"])):
                continue
            if tag and tag.lower() not in entry["tags"]:
                continue
            if after is not None and entry["created_at"] < after:
                continue
            if before is not None and entry["created_at"] >= before:
                continue
            if actor and actor not in ("me", entry.get("actor", "")):
                continue
            content = entry["content"]
            truncated = len(content) > SNIPPET_MAX_CHARS + TRUNCATION_SLACK
            preview = content[:SNIPPET_MAX_CHARS] + (f" [truncated, call get {entry['id']}]" if truncated else "")
            matches.append({"id": entry["id"], "preview": preview, "truncated": truncated, "tags": entry["tags"], "updated_at": entry["updated_at"]})
            if len(matches) >= n:
                break
        return {"ok": True, "items": matches}

    def recall(
        self,
        query: str,
        top_k: int = 5,
        project: str | None = None,
        tag: str | None = None,
        kind: str | None = None,
        after: int | None = None,
        before: int | None = None,
        as_of: int | None = None,
        workspace: str | None = None,
        hops: int = 0,
        explain: bool = False,
    ) -> dict[str, Any]:
        lint = lint_recall_payload({"query": query, "topK": top_k, "project": project, "tag": tag, "kind": kind, "after": after, "before": before, "as_of": as_of, "hops": hops})
        if not lint["ok"]:
            return {"ok": False, "error": "; ".join(lint["errors"])}
        data = self._load()
        now_ms = utc_now_ms()
        project_tags = None
        if project:
            project_tags, known = self._resolve_project_entries(data, project)
            if project_tags is None:
                return {"ok": False, "error": f"unknown project '{project}'", "known_projects": known}

        q_tokens = [t for t in tokenize(query) if t not in QUERY_FRAME_WORDS] or tokenize(query)
        q_set = set(q_tokens)
        active = list(data["entries"].values())
        df: dict[str, int] = {}
        for tok in q_set:
            df[tok] = sum(1 for e in active if tok in tokenize(e["content"]))
        n_docs = max(1, len(active))

        scored: list[tuple[float, dict[str, Any], list[str]]] = []
        belief_candidates: list[dict[str, Any]] = []
        for entry in active:
            if is_held(entry["tags"]):
                continue
            if workspace and entry["workspace"] != workspace:
                continue
            if project_tags and not (project_tags & set(entry["tags"])):
                continue
            if tag and tag.lower() not in entry["tags"]:
                continue
            if kind and entry_kind(entry["tags"]) != kind:
                continue

            status = entry_status(entry["tags"])
            if as_of is not None:
                if status == "deprecated":
                    if entry["created_at"] <= as_of:
                        belief_candidates.append(entry)
                    continue
                vf = entry.get("valid_from", entry["created_at"])
                vu = entry.get("valid_until")
                if not (vf <= as_of and (vu is None or vu > as_of)):
                    continue
            else:
                if status == "deprecated":
                    continue
                if entry.get("valid_until") is not None and entry["valid_until"] <= now_ms:
                    continue
                if after is not None and entry["created_at"] < after:
                    continue
                if before is not None and entry["created_at"] >= before:
                    continue

            doc_tokens = tokenize(entry["content"])
            doc_set = set(doc_tokens)
            matched = [t for t in q_set if t in doc_set]
            bm25 = sum(math.log((n_docs - df[t] + 0.5) / (df[t] + 0.5) + 1.0) for t in matched)
            if query.lower() in entry["content"].lower():
                bm25 += 2.0
            if bm25 <= 0:
                continue

            age_days = max(0.0, (now_ms - entry["created_at"]) / 86_400_000.0)
            vol = next((t.split(":", 1)[1] for t in entry["tags"] if t.startswith("volatility:")), None)
            imp = int(entry.get("importance_score", 0) or 0)
            floor = 0.9 if (status == "canonical" or imp >= 4 or vol == "durable") else (0.15 if vol == "volatile" else 0.6)
            recency = floor + (1.0 - floor) * math.exp(-age_days / 30.0)
            score = bm25 * recency
            scored.append((score, entry, matched))

        scored.sort(key=lambda item: (-item[0], -item[1]["created_at"]))
        top_hits = scored[:top_k]
        leader = top_hits[0][0] if top_hits else 1.0
        results = []
        used_chars = 0
        for idx, (sc, entry, matched) in enumerate(top_hits):
            rel = sc / leader if leader > 0 else 0.0
            limit = FULL_MATCH_MAX_CHARS if (idx < 2 and rel >= STRONG_MATCH_RATIO) else SNIPPET_MAX_CHARS
            body = entry["content"]
            truncated = len(body) > limit + TRUNCATION_SLACK
            snippet = body[:limit] + (f" [truncated, call get {entry['id']}]" if truncated else "")
            if used_chars + len(snippet) > RECALL_OUTPUT_BUDGET and results:
                break
            used_chars += len(snippet)
            item: dict[str, Any] = {
                "id": entry["id"],
                "score": round(rel, 3),
                "content": snippet,
                "truncated": truncated,
                "tags": entry["tags"],
                "hop": 0,
            }
            if explain:
                item["why"] = {"matched_tokens": matched, "raw_score": round(sc, 3), "slot": "direct"}
            results.append(item)
            entry["recall_count"] = entry.get("recall_count", 0) + 1

        if hops > 0 and results:
            seen_ids = {r["id"] for r in results}
            frontier = [r["id"] for r in results]
            for hop_num in range(1, hops + 1):
                next_frontier: list[str] = []
                for nid in frontier:
                    conns = self.connections(nid, simulate_fanout_cap=True).get("connections", [])
                    for edge in conns:
                        nb = edge["neighbor"]
                        if nb["id"] not in seen_ids and entry_status(nb["tags"]) != "deprecated" and not is_held(nb["tags"]):
                            seen_ids.add(nb["id"])
                            next_frontier.append(nb["id"])
                            results.append({"id": nb["id"], "score": 0.5 / hop_num, "content": nb["content"][:SNIPPET_MAX_CHARS], "truncated": len(nb["content"]) > SNIPPET_MAX_CHARS, "tags": nb["tags"], "hop": hop_num, "via": edge["type"]})
                frontier = next_frontier

        beliefs = []
        if as_of is not None:
            for b in belief_candidates[:3]:
                beliefs.append({"id": b["id"], "content": b["content"][:SNIPPET_MAX_CHARS], "retracted_belief": True})

        self._save(data)
        return {
            "ok": True,
            "matches": results[:top_k] if hops == 0 else results,
            "beliefs": beliefs,
            "receipt": build_receipt(query, now_ms),
            "semantic_unavailable": True,
            "warnings": lint["warnings"],
        }

    def brief(self, project: str | None = None, workspace: str | None = None) -> dict[str, Any]:
        data = self._load()
        now_ms = utc_now_ms()
        due: list[dict[str, Any]] = []
        decisions_due: list[dict[str, Any]] = []
        you_owe: list[dict[str, Any]] = []
        owed_to_you: list[dict[str, Any]] = []
        stale: list[dict[str, Any]] = []
        standing: list[dict[str, Any]] = []
        for entry in data["entries"].values():
            if workspace and entry["workspace"] != workspace:
                continue
            if project and entry.get("project") != project and f"project:{project}" not in entry["tags"]:
                continue
            tags = entry["tags"]
            if entry_status(tags) == "deprecated" or is_held(tags):
                continue
            if "ledger:decision" in tags and not any(t.startswith("outcome:") and t != "outcome:unknown" for t in tags):
                if entry.get("when_at") and entry["when_at"] <= now_ms + DUE_WINDOW_MS:
                    decisions_due.append({"id": entry["id"], "when_at": entry["when_at"], "preview": entry["content"][:120]})
            elif entry.get("when_at") is not None and entry["when_at"] <= now_ms + DUE_WINDOW_MS:
                due.append({"id": entry["id"], "when_at": entry["when_at"], "when_kind": entry.get("when_kind"), "preview": entry["content"][:120]})
            if "task" in tags and not any(t.startswith("outcome:") for t in tags):
                if "owed-to-me" in tags:
                    owed_to_you.append({"id": entry["id"], "preview": entry["content"][:120]})
                elif any(t.startswith("counterparty:") for t in tags):
                    you_owe.append({"id": entry["id"], "preview": entry["content"][:120]})
            if "stale:as-of" in tags or "retracted-source" in tags:
                stale.append({"id": entry["id"], "reason": "retracted_source" if "retracted-source" in tags else "stale", "preview": entry["content"][:120]})
            if "standing:active" in tags and len(standing) < 3:
                standing.append({"id": entry["id"], "preview": entry["content"][:120]})
        return {
            "ok": True,
            "due": due,
            "decisions_due": decisions_due,
            "loops": {"you_owe": you_owe, "owed_to_you": owed_to_you},
            "stale": stale[:2],
            "standing": standing if project else [],
            "changes": list(data["groups"].keys()),
        }

    def digest(self, project: str | None = None, tag: str | None = None) -> dict[str, Any]:
        if bool(project) == bool(tag):
            return {"ok": False, "error": "project and tag are mutually exclusive and one is required."}
        data = self._load()
        target_tag = f"project:{project}" if project else str(tag).lower()
        synthesized = [e for e in data["entries"].values() if "synthesized" in e["tags"] and target_tag in e["tags"]]
        if synthesized:
            newest = max(synthesized, key=lambda e: e["created_at"])
            return {"ok": True, "entry_id": newest["id"], "synthesis": newest["content"]}
        eligible = [e for e in data["entries"].values() if target_tag in e["tags"] and not is_held(e["tags"]) and entry_status(e["tags"]) != "deprecated" and "standing:active" not in e["tags"]]
        return {"ok": False, "error": f"No digest yet; found {len(eligible)} eligible entries (minimum {DIGEST_MIN_ELIGIBLE})."}

    def resolve(
        self,
        entry_id: str,
        action: str,
        until: str | int | None = None,
        result: str | None = None,
        note: str | None = None,
    ) -> dict[str, Any]:
        if action not in RESOLVE_ACTIONS:
            return {"ok": False, "error": f"action must be one of {RESOLVE_ACTIONS}."}
        data = self._load()
        entry = data["entries"].get(entry_id)
        if not entry:
            return {"ok": False, "error": f"Entry '{entry_id}' not found."}
        now_ms = utc_now_ms()
        tags = entry["tags"]
        if action == "snooze":
            until_ms = parse_timestamp_ms(until)
            if until_ms is None or until_ms <= now_ms:
                return {"ok": False, "error": "snooze requires a future 'until' date or timestamp."}
            entry["when_at"] = until_ms
        elif action in ("clear_date", "done", "not_a_task"):
            entry["when_at"] = None
            entry["when_kind"] = None
            if action == "done":
                tags = [t for t in tags if t != "task"] + ["done"]
            elif action == "not_a_task":
                tags = [t for t in tags if t != "task"]
        elif action == "still_true":
            tags = [t for t in tags if t not in ("stale:as-of", "retracted-source")]
        elif action == "received":
            if "owed-to-me" not in tags:
                return {"ok": False, "error": "received applies only to owed-to-me commitments."}
            tags = [t for t in tags if t != "task"] + ["done"]
        elif action == "stop_standing":
            tags = [t for t in tags if t != "standing:active"] + ["standing:stopped"]
        elif action == "outcome":
            if "ledger:decision" not in tags:
                return {"ok": False, "error": "outcome requires a ledger:decision entry."}
            if result not in ("right", "wrong", "mixed", "unknown"):
                return {"ok": False, "error": "result must be right, wrong, mixed, or unknown."}
            tags = [t for t in tags if not t.startswith("outcome:") and not t.startswith("review-rearms:")]
            if result == "unknown":
                prior_rearms = next((int(t.split(":", 1)[1]) for t in entry["tags"] if t.startswith("review-rearms:")), 0)
                if prior_rearms < 2:
                    tags.extend(["outcome:unknown", f"review-rearms:{prior_rearms + 1}"])
                    entry["when_at"] = now_ms + 14 * 86_400_000
                    entry["when_kind"] = "due"
                else:
                    tags.append("outcome:unknown")
                    entry["when_at"] = None
                    entry["when_kind"] = None
            else:
                tags.append(f"outcome:{result}")
                entry["when_at"] = None
                entry["when_kind"] = None
            if note:
                if len(note) > MAX_OUTCOME_NOTE_LEN:
                    return {"ok": False, "error": f"note exceeds {MAX_OUTCOME_NOTE_LEN} chars."}
                entry["content"] += f"\n\n[Update {fmt_date(now_ms)}]: Outcome ({datetime.now(timezone.utc).strftime('%Y-%m-%d')}): {result}. {note}"
        elif action == "confirm_insight":
            tags = [t for t in tags if not t.startswith("status:")] + ["status:canonical"]
        elif action == "dismiss_insight":
            tags = [t for t in tags if not t.startswith("status:")] + ["status:deprecated"]

        entry["tags"] = tags
        is_idx = self._sync_entry_vectors(entry)
        entry["updated_at"] = max(now_ms, entry["updated_at"] + 1)
        self._record_event(data, entry_id, f"resolved:{action}", {"result": result}, now_ms)
        self._save(data)
        return {"ok": True, "id": entry_id, "action": action, "tags": entry["tags"], "indexed": is_idx}

    def get_prompt_capsule(self, kind: str, project_id: str | None = None, workspace: str = "personal") -> dict[str, Any]:
        data = self._load()
        base = "capsule:core" if kind == "core" else f"capsule:project:{project_id}"
        matched_entries = [
            e
            for e in data["entries"].values()
            if e["workspace"] == workspace and entry_status(e["tags"]) == "canonical" and base in e["tags"] and not is_held(e["tags"])
        ]
        res = lint_capsule_payload({"kind": kind, "project_id": project_id, "entries": matched_entries})
        if res["ok"]:
            etag = f'"pcv1-{hashlib.sha256(res["serialized"].encode("utf-8")).hexdigest()}"'
            res["etag"] = etag
        return res

    def export_json(self) -> dict[str, Any]:
        data = self._load()
        ordered_entries = sorted(data["entries"].values(), key=lambda e: e["created_at"])
        return {"ok": True, "version": 3, "entries": ordered_entries, "edges": data["edges"], "projects": list(data["projects"].values())}

    def import_json(self, payload: dict[str, Any]) -> dict[str, Any]:
        data = self._load()
        imported = 0
        for p in payload.get("projects", []):
            data["projects"].setdefault(p["id"], p)
        for e in sorted(payload.get("entries", []), key=lambda item: item["created_at"]):
            if e["id"] not in data["entries"]:
                e_copy = dict(e)
                e_copy["workspace"] = "personal"
                data["entries"][e["id"]] = e_copy
                imported += 1
        for edge in payload.get("edges", []):
            if edge not in data["edges"]:
                data["edges"].append(edge)
        self._save(data)
        return {"ok": True, "imported": imported}


def build_parser() -> argparse.ArgumentParser:
    """Create CLI subcommand parser."""
    p = argparse.ArgumentParser(description="My Second Brain offline workbench, linter, and skill verifier")
    sub = p.add_subparsers(dest="cmd", required=True)

    s_init = sub.add_parser("init")
    s_init.add_argument("--root", type=Path, default=Path(".second-brain"))

    s_rem = sub.add_parser("remember")
    s_rem.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_rem.add_argument("--content", required=True)
    s_rem.add_argument("--project")
    s_rem.add_argument("--tags", default="")
    s_rem.add_argument("--source", default="offline-workbench")
    s_rem.add_argument("--volatility", choices=VOLATILITY_VALUES)
    s_rem.add_argument("--workspace", choices=("personal", "company"), default="personal")
    s_rem.add_argument("--kind", choices=KIND_VALUES)
    s_rem.add_argument("--when")
    s_rem.add_argument("--when-kind", choices=WHEN_KINDS)
    s_rem.add_argument("--standing", nargs="?", const=True)
    s_rem.add_argument("--decision", nargs="?", const=True)
    s_rem.add_argument("--confidence", type=float)
    s_rem.add_argument("--confidence-source", choices=CONFIDENCE_SOURCES)
    s_rem.add_argument("--owed-by")
    s_rem.add_argument("--owed-to")
    s_rem.add_argument("--valid-from")
    s_rem.add_argument("--valid-until")
    s_rem.add_argument("--quota-exhausted", action="store_true")

    s_rec = sub.add_parser("recall")
    s_rec.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_rec.add_argument("--query", required=True)
    s_rec.add_argument("--top-k", type=int, default=5)
    s_rec.add_argument("--project")
    s_rec.add_argument("--tag")
    s_rec.add_argument("--kind", choices=KIND_VALUES)
    s_rec.add_argument("--hops", type=int, default=0)
    s_rec.add_argument("--as-of")
    s_rec.add_argument("--explain", action="store_true")

    s_get = sub.add_parser("get")
    s_get.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_get.add_argument("--id", required=True)
    s_get.add_argument("--version", type=int)

    s_app = sub.add_parser("append")
    s_app.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_app.add_argument("--id", required=True)
    s_app.add_argument("--addition", required=True)

    s_upd = sub.add_parser("update")
    s_upd.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_upd.add_argument("--id", required=True)
    s_upd.add_argument("--content")
    s_upd.add_argument("--tags")
    s_upd.add_argument("--volatility", choices=VOLATILITY_VALUES)
    s_upd.add_argument("--valid-from")
    s_upd.add_argument("--valid-until")
    s_upd.add_argument("--clear-valid-until", action="store_true")

    s_st = sub.add_parser("set-status")
    s_st.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_st.add_argument("--id", required=True)
    s_st.add_argument("--status", required=True, choices=STATUS_VALUES)

    s_sh = sub.add_parser("share")
    s_sh.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_sh.add_argument("--id", required=True)
    s_sh.add_argument("--workspace", choices=("personal", "company"), default="company")

    s_fg = sub.add_parser("forget")
    s_fg.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_fg.add_argument("--id", required=True)

    s_un = sub.add_parser("undo")
    s_un.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_un.add_argument("--id")
    s_un.add_argument("--to-version", type=int)
    s_un.add_argument("--group")

    s_res = sub.add_parser("resolve")
    s_res.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_res.add_argument("--id", required=True)
    s_res.add_argument("--action", required=True, choices=RESOLVE_ACTIONS)
    s_res.add_argument("--until")
    s_res.add_argument("--result", choices=("right", "wrong", "mixed", "unknown"))
    s_res.add_argument("--note")

    s_lnk = sub.add_parser("link")
    s_lnk.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_lnk.add_argument("--source-id", required=True)
    s_lnk.add_argument("--target-id", required=True)
    s_lnk.add_argument("--type", default="relates_to", choices=EDGE_TYPES)

    s_ulk = sub.add_parser("unlink")
    s_ulk.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_ulk.add_argument("--source-id", required=True)
    s_ulk.add_argument("--target-id", required=True)
    s_ulk.add_argument("--type", choices=EDGE_TYPES)

    s_con = sub.add_parser("connections")
    s_con.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_con.add_argument("--id", required=True)
    s_con.add_argument("--type", choices=EDGE_TYPES)
    s_con.add_argument("--all-edges", action="store_true")

    s_hst = sub.add_parser("history")
    s_hst.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_hst.add_argument("--id", required=True)

    s_lr2 = sub.add_parser("list-recent")
    s_lr2.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_lr2.add_argument("-n", type=int, default=10)
    s_lr2.add_argument("--project")
    s_lr2.add_argument("--tag")
    s_lr2.add_argument("--workspace", choices=("personal", "company"))
    s_lr2.add_argument("--actor")
    s_lr2.add_argument("--in-trash", action="store_true")

    s_lp = sub.add_parser("list-projects")
    s_lp.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_lp.add_argument("--workspace", choices=("personal", "company"))
    s_lp.add_argument("--include-archived", action="store_true")

    s_lt = sub.add_parser("list-teams")
    s_lt.add_argument("--root", type=Path, default=Path(".second-brain"))

    s_br = sub.add_parser("brief")
    s_br.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_br.add_argument("--project")
    s_br.add_argument("--workspace", choices=("personal", "company"))

    s_dg = sub.add_parser("digest")
    s_dg.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_dg.add_argument("--project")
    s_dg.add_argument("--tag")

    s_cap = sub.add_parser("get-prompt-capsule")
    s_cap.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_cap.add_argument("--kind", required=True, choices=("core", "project"))
    s_cap.add_argument("--project-id")
    s_cap.add_argument("--workspace", choices=("personal", "company"), default="personal")

    s_exp = sub.add_parser("export")
    s_exp.add_argument("--root", type=Path, default=Path(".second-brain"))

    s_imp = sub.add_parser("import")
    s_imp.add_argument("--root", type=Path, default=Path(".second-brain"))
    s_imp.add_argument("--json-file", type=Path, required=True)

    s_lr = sub.add_parser("lint-recall")
    s_lr.add_argument("--query", required=True)
    s_lr.add_argument("--top-k", type=int, default=5)
    s_lr.add_argument("--project")
    s_lr.add_argument("--tag")
    s_lr.add_argument("--hops", type=int, default=0)
    s_lr.add_argument("--as-of")

    s_lw = sub.add_parser("lint-write")
    s_lw.add_argument("--mode", choices=("remember", "append", "update"), default="remember")
    s_lw.add_argument("--expected-kind", choices=KIND_VALUES)
    s_lw.add_argument("--expected-importance", type=int, choices=(0, 1, 2, 3, 4, 5))
    s_lw.add_argument("--json-file", type=Path, required=True)

    s_ll = sub.add_parser("lint-link")
    s_ll.add_argument("--json-file", type=Path, required=True)

    s_lc = sub.add_parser("lint-capsule")
    s_lc.add_argument("--json-file", type=Path, required=True)

    s_cd = sub.add_parser("check-disclosures")
    s_cd.add_argument("--text-file", type=Path)
    s_cd.add_argument("--text")
    s_cd.add_argument("--expected-ids", default="")
    s_cd.add_argument("--expect-zero", action="store_true")

    s_vp = sub.add_parser("verify-prose")
    s_vp.add_argument("target", type=Path)
    s_vp.add_argument("--require-boundaries", action="store_true")

    s_vs = sub.add_parser("verify-skill")
    s_vs.add_argument("skill_dir", type=Path, default=SKILL_ROOT, nargs="?")
    s_vs.add_argument("--gemini-bundle", action="store_true")

    return p


def main() -> int:
    """CLI entrypoint."""
    args = build_parser().parse_args()
    if args.cmd == "verify-prose":
        errs = check_prose_file(args.target, require_boundaries=args.require_boundaries, check_author_leak=False)
        print(json.dumps({"ok": len(errs) == 0, "file": str(args.target), "errors": errs}, indent=2))
        return 0 if not errs else 1
    if args.cmd == "verify-skill":
        errs = verify_skill_directory(args.skill_dir, gemini_bundle=args.gemini_bundle)
        print(json.dumps({"ok": len(errs) == 0, "skill_dir": str(args.skill_dir), "errors": errs}, indent=2))
        return 0 if not errs else 1
    if args.cmd == "lint-recall":
        res = lint_recall_payload({"query": args.query, "topK": args.top_k, "project": args.project, "tag": args.tag, "hops": args.hops, "as_of": parse_timestamp_ms(args.as_of) if args.as_of else None})
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "lint-write":
        data = json.loads(args.json_file.read_text(encoding="utf-8"))
        res = lint_write_payload(data, mode=args.mode, expected_kind=args.expected_kind, expected_importance=args.expected_importance)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "lint-link":
        data = json.loads(args.json_file.read_text(encoding="utf-8"))
        res = lint_link_payload(data)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "lint-capsule":
        data = json.loads(args.json_file.read_text(encoding="utf-8"))
        res = lint_capsule_payload(data)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "check-disclosures":
        if args.text_file is not None:
            raw_text = args.text_file.read_text(encoding="utf-8")
        elif args.text is not None:
            raw_text = args.text
        else:
            print(json.dumps({"ok": False, "errors": ["Provide --text-file or --text."]}, indent=2))
            return 1
        expected = [x.strip() for x in args.expected_ids.split(",") if x.strip()] if args.expected_ids else None
        res = lint_disclosures(raw_text, expected_ids=expected, expect_zero=args.expect_zero)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1

    brain = OfflineBrain(args.root)
    if args.cmd == "init":
        res = brain.init()
    elif args.cmd == "remember":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else None
        res = brain.remember(
            content=args.content,
            tags=tags,
            project=args.project,
            source=args.source,
            volatility=args.volatility,
            workspace=args.workspace,
            kind=args.kind,
            when=args.when,
            when_kind=args.when_kind,
            standing=args.standing,
            decision=args.decision,
            confidence=args.confidence,
            confidence_source=args.confidence_source,
            owed_by=args.owed_by,
            owed_to=args.owed_to,
            valid_from=args.valid_from,
            valid_until=args.valid_until,
            quota_exhausted=args.quota_exhausted,
        )
    elif args.cmd == "recall":
        res = brain.recall(
            query=args.query,
            top_k=args.top_k,
            project=args.project,
            tag=args.tag,
            kind=args.kind,
            hops=args.hops,
            as_of=parse_timestamp_ms(args.as_of) if args.as_of else None,
            explain=args.explain,
        )
    elif args.cmd == "get":
        res = brain.get(args.id, version=args.version)
    elif args.cmd == "append":
        res = brain.append(args.id, args.addition)
    elif args.cmd == "update":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags is not None else None
        res = brain.update(args.id, content=args.content, tags=tags, volatility=args.volatility, valid_from=args.valid_from, valid_until=args.valid_until, clear_valid_until=args.clear_valid_until)
    elif args.cmd == "set-status":
        res = brain.set_status(args.id, args.status)
    elif args.cmd == "share":
        res = brain.share(args.id, workspace=args.workspace)
    elif args.cmd == "forget":
        res = brain.forget(args.id)
    elif args.cmd == "undo":
        res = brain.undo(entry_id=args.id, to_version=args.to_version, group=args.group)
    elif args.cmd == "resolve":
        res = brain.resolve(args.id, action=args.action, until=args.until, result=args.result, note=args.note)
    elif args.cmd == "link":
        res = brain.link(args.source_id, args.target_id, edge_type=args.type)
    elif args.cmd == "unlink":
        res = brain.unlink(args.source_id, args.target_id, edge_type=args.type)
    elif args.cmd == "connections":
        res = brain.connections(args.id, edge_type=args.type, simulate_fanout_cap=not args.all_edges)
    elif args.cmd == "history":
        res = brain.history(args.id)
    elif args.cmd == "list-recent":
        res = brain.list_recent(n=args.n, project=args.project, tag=args.tag, workspace=args.workspace, actor=args.actor, in_trash=args.in_trash)
    elif args.cmd == "list-projects":
        res = brain.list_projects(workspace=args.workspace, include_archived=args.include_archived)
    elif args.cmd == "list-teams":
        res = brain.list_teams()
    elif args.cmd == "brief":
        res = brain.brief(project=args.project, workspace=args.workspace)
    elif args.cmd == "digest":
        res = brain.digest(project=args.project, tag=args.tag)
    elif args.cmd == "get-prompt-capsule":
        res = brain.get_prompt_capsule(kind=args.kind, project_id=args.project_id, workspace=args.workspace)
    elif args.cmd == "export":
        res = brain.export_json()
    elif args.cmd == "import":
        res = brain.import_json(json.loads(args.json_file.read_text(encoding="utf-8")))
    else:
        return 2
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    sys.exit(main())
