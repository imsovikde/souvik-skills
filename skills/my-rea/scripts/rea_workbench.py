#!/usr/bin/env python3
"""Offline reverse-engineering evidence workbench, ledger manager, and prose linter for My REA.

Pure Python 3.12+ standard library implementation with zero external dependencies.
Supports read-only magic-first triage across PE, ELF, Mach-O, ZIP/APK (including
APK Signing Block v2/v3), Electron ASAR, PyInstaller/Bun/Deno trailers, CPython .pyc,
WASM, GGUF, ESP32 images, SQLite snapshots, HAR captures, and JavaScript bundles.
"""

import argparse
import hashlib
import json
import marshal
import math
from pathlib import Path
import re
import sqlite3
import struct
import sys
import types
from typing import Any
from urllib.parse import urlparse
import zipfile


SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LEDGER_TEMPLATE = SKILL_ROOT / "assets" / "obligation-ledger.template.json"
MAX_INSPECT_BYTES = 64 * 1024 * 1024
MAX_STRINGS_SUMMARY = 60
MAX_STRINGS_COMPLETE = 500
MAX_MEMBERS_SUMMARY = 50

VALID_STATUSES = (
    "unowned",
    "characterized",
    "implemented",
    "verified",
    "contradicted",
    "blocked",
    "out-of-scope",
    "unknown",
)
VALID_APPLICATION_LAYERS = (
    "cli",
    "protocol",
    "electron",
    "persistence",
    "process",
    "runtime",
    "packaging",
    "native-abi",
    "application",
    "other",
)
VALID_SOURCE_STATES = ("candidate", "observed", "reviewed", "unknown")

APK_BLOCK_IDS = {
    0x7109871A: "v2",
    0xF05368C0: "v3",
    0x1B93AD61: "v3.1",
    0x2B09189E: "source-stamp-v1",
    0x6DFF800D: "source-stamp-v2",
}

PYC_MAGIC_MAP = {
    **{m: "3.7" for m in (3390, 3391, 3392, 3393, 3394)},
    **{m: "3.8" for m in (3400, 3401, 3410, 3411, 3412, 3413)},
    **{m: "3.9" for m in range(3420, 3426)},
    **{m: "3.10" for m in range(3430, 3440)},
    **{m: "3.11" for m in range(3494, 3496)},
    **{m: "3.11" for m in range(3500, 3532)},
    **{m: "3.12" for m in range(3550, 3572)},
    3627: "3.14",
    3666: "3.15",
}

PE_MACHINE_MAP = {
    0x014C: "x86",
    0x8664: "x86_64",
    0xAA64: "arm64",
    0x01C0: "arm",
    0x01C4: "arm-thumb2",
}

ELF_MACHINE_MAP = {
    3: "x86",
    40: "arm",
    62: "x86_64",
    183: "aarch64",
    243: "riscv",
}

WASM_SECTIONS = {
    0: "custom",
    1: "type",
    2: "import",
    3: "function",
    4: "table",
    5: "memory",
    6: "global",
    7: "export",
    8: "start",
    9: "element",
    10: "code",
    11: "data",
    12: "datacount",
}

CRED_RULE_DETECTORS: list[tuple[str, re.Pattern[str]]] = [
    ("CRED-01", re.compile("gh" + r"[pousr]_[A-Za-z0-9_]{20,}")),
    ("CRED-02", re.compile("github" + r"_pat_[A-Za-z0-9_]{22,}")),
    ("CRED-03", re.compile("npm" + r"_[A-Za-z0-9]{20,}")),
    ("CRED-04", re.compile("AKI" + r"A[0-9A-Z]{16}")),
    ("CRED-05", re.compile("s" + r"k-[A-Za-z0-9]{24,}")),
    ("CRED-06", re.compile("AI" + r"za[0-9A-Za-z_-]{35}")),
    (
        "CRED-07",
        re.compile("-----" + r"BEGIN (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    ),
]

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
)
BANNED_AI_PATTERN = re.compile(r"\b(" + "|".join(BANNED_AI_WORDS) + r")\b", re.IGNORECASE)
SPECULATIVE_PATTERN = re.compile(
    r"\b(should work|looks good|probably resolves|will probably work|great work on this pr|certainly!)\b",
    re.IGNORECASE,
)
LOCAL_PATH_PATTERN = re.compile(
    r"(?:C:\\Users\\|/Users/|/home/)[A-Za-z0-9._-]+",
    re.IGNORECASE,
)


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize data deterministically for canonical SHA-256 Evidence digests."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def shannon_entropy(data: bytes) -> float:
    """Compute Shannon entropy in bits per byte over a byte slice."""
    if not data:
        return 0.0
    counts = [0] * 256
    for byte in data:
        counts[byte] += 1
    total = float(len(data))
    entropy = 0.0
    for count in counts:
        if count:
            p = count / total
            entropy -= p * math.log2(p)
    return round(entropy, 4)


def entropy_profile(data: bytes, window: int = 4096) -> dict[str, Any]:
    """Summarize overall and windowed entropy without claiming encryption or compression."""
    high_spans: list[dict[str, Any]] = []
    low_spans: list[dict[str, Any]] = []
    for offset in range(0, min(len(data), 1024 * 1024), window):
        chunk = data[offset : offset + window]
        score = shannon_entropy(chunk)
        if score >= 7.2 and len(high_spans) < 16:
            high_spans.append({"offset": offset, "length": len(chunk), "entropy": score})
        elif score <= 0.5 and len(low_spans) < 16:
            low_spans.append({"offset": offset, "length": len(chunk), "entropy": score})
    return {
        "overall_entropy": shannon_entropy(data[: 1024 * 1024]),
        "window_bytes": window,
        "high_entropy_windows": high_spans,
        "low_entropy_windows": low_spans,
    }


def extract_printable_strings(data: bytes, max_items: int) -> dict[str, Any]:
    """Extract ASCII and UTF-16LE printable strings cleanly up to max_items."""
    ascii_matches: list[dict[str, Any]] = []
    utf16_matches: list[dict[str, Any]] = []
    ascii_re = re.compile(rb"[\x20-\x7e]{5,240}")
    for m in ascii_re.finditer(data):
        if len(ascii_matches) >= max_items:
            break
        text = m.group(0).decode("ascii", errors="replace")
        ascii_matches.append({"offset": m.start(), "value": text})

    utf16_re = re.compile(rb"(?:[\x20-\x7e]\x00){5,120}")
    for m in utf16_re.finditer(data):
        if len(utf16_matches) >= max_items:
            break
        text = m.group(0).decode("utf-16-le", errors="replace")
        utf16_matches.append({"offset": m.start(), "value": text})

    return {
        "ascii_count_returned": len(ascii_matches),
        "utf16le_count_returned": len(utf16_matches),
        "ascii": ascii_matches,
        "utf16le": utf16_matches,
        "truncated": len(ascii_matches) >= max_items or len(utf16_matches) >= max_items,
    }


def scan_cred_markers_text(text: str) -> list[dict[str, Any]]:
    """Detect token markers by rule ID and line/offset without emitting secret material."""
    hits: list[dict[str, Any]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        for rule_id, pattern in CRED_RULE_DETECTORS:
            for match in pattern.finditer(line):
                hits.append({"rule_id": rule_id, "line": line_no, "column": match.start() + 1})
    return hits


def read_bounded_file(path: Path) -> tuple[bytes, int, str, bool]:
    """Read file hash streaming and return bounded byte prefix up to MAX_INSPECT_BYTES."""
    file_size = path.stat().st_size
    hasher = hashlib.sha256()
    buf = bytearray()
    with path.open("rb") as handle:
        while chunk := handle.read(65536):
            hasher.update(chunk)
            if len(buf) < MAX_INSPECT_BYTES:
                take = MAX_INSPECT_BYTES - len(buf)
                buf.extend(chunk[:take])
    return bytes(buf), file_size, hasher.hexdigest(), file_size > MAX_INSPECT_BYTES


def read_c_string(data: bytes, offset: int, limit: int = 256) -> str:
    """Read a NUL-terminated ASCII/UTF-8 string safely within data bounds."""
    if offset < 0 or offset >= len(data):
        return ""
    end = data.find(b"\x00", offset, min(len(data), offset + limit))
    if end < 0:
        end = min(len(data), offset + limit)
    return data[offset:end].decode("utf-8", errors="replace")


def read_uleb128(data: bytes, offset: int) -> tuple[int, int] | None:
    """Decode unsigned LEB128 integer and next offset safely."""
    value = 0
    shift = 0
    idx = offset
    while idx < len(data) and shift < 64:
        byte = data[idx]
        idx += 1
        value |= (byte & 0x7F) << shift
        if (byte & 0x80) == 0:
            return value, idx
        shift += 7
    return None


def looks_like_asar(data: bytes) -> bool:
    """Detect Electron ASAR header pickle layout before trusting suffixes."""
    if len(data) < 20:
        return False
    p1, p2, p3, str_len = struct.unpack_from("<IIII", data, 0)
    if p1 != 4 or str_len < 2 or 16 + str_len > len(data):
        return False
    if p2 < 8 or p3 < str_len:
        return False
    return data[16:17] == b"{"


def looks_like_pyc(data: bytes) -> bool:
    """Detect CPython 3.7+ .pyc 16-byte header magic and CRLF marker."""
    if len(data) < 16 or data[2:4] != b"\r\n":
        return False
    magic = struct.unpack_from("<H", data, 0)[0]
    return magic in PYC_MAGIC_MAP or (3300 <= magic <= 3900)


def detect_format(path: Path, data: bytes) -> str:
    """Determine artifact format from magic bytes first, then structural JSON checks."""
    if data.startswith(b"GGUF"):
        return "gguf"
    if data.startswith(b"\x00asm"):
        return "wasm"
    if data.startswith(b"SQLite format 3\x00"):
        return "sqlite"
    if data.startswith(b"\x7fELF"):
        return "elf"
    if data[:4] in (
        b"\xfe\xed\xfa\xce",
        b"\xce\xfa\xed\xfe",
        b"\xfe\xed\xfa\xcf",
        b"\xcf\xfa\xed\xfe",
    ):
        return "macho"
    if data[:4] in (b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca") and len(data) >= 8:
        nfat = struct.unpack_from(">I", data, 4)[0]
        if 1 <= nfat <= 32:
            return "macho-fat"
    if data.startswith(b"MZ") and len(data) >= 0x40:
        pe_off = struct.unpack_from("<I", data, 0x3C)[0]
        if pe_off + 4 <= len(data) and data[pe_off : pe_off + 4] == b"PE\x00\x00":
            return "pe"
    if looks_like_asar(data):
        return "asar"
    if data.startswith(b"PK\x03\x04") or b"PK\x05\x06" in data[-65557:]:
        return "zip"
    if data[:1] == b"\xe9" and len(data) >= 24 and 1 <= data[1] <= 16:
        return "esp32"
    if looks_like_pyc(data):
        return "pyc"

    suffix = path.suffix.lower()
    if suffix == ".har" or (data.lstrip()[:1] == b"{" and b'"entries"' in data[:4096]):
        return "har"
    if suffix in (".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx"):
        return "javascript"
    return "unknown-binary"


def _rva_to_offset(rva: int, sections: list[dict[str, Any]]) -> int | None:
    """Map a PE RVA to its file offset across parsed section headers."""
    for sec in sections:
        v_start = sec["virtual_address"]
        v_span = max(sec["virtual_size"], sec["raw_size"])
        if v_start <= rva < v_start + v_span:
            rel = rva - v_start
            if rel < sec["raw_size"]:
                return sec["raw_offset"] + rel
    return None


def inspect_pe(data: bytes, detail: str) -> tuple[dict[str, Any], list[str]]:
    """Inspect PE32/PE32+ COFF headers, sections, imports, exports, CLR, and overlay."""
    limitations: list[str] = []
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    if pe_off + 24 > len(data):
        return {"error": "truncated COFF header"}, ["PE COFF header is truncated."]

    machine, num_sections, timestamp, _, _, opt_size, chars = struct.unpack_from(
        "<HHIIIHH", data, pe_off + 4
    )
    opt_off = pe_off + 24
    if opt_off + 2 > len(data):
        return {"error": "truncated optional header"}, ["PE optional header is truncated."]

    opt_magic = struct.unpack_from("<H", data, opt_off)[0]
    is_pe64 = opt_magic == 0x20B
    entry_rva = struct.unpack_from("<I", data, opt_off + 16)[0] if opt_off + 20 <= len(data) else 0
    dd_off = opt_off + (112 if is_pe64 else 96)
    dd_count = 0
    if opt_off + (112 if is_pe64 else 96) <= len(data):
        rva_count_off = opt_off + (108 if is_pe64 else 92)
        dd_count = min(16, struct.unpack_from("<I", data, rva_count_off)[0])

    directories: dict[int, tuple[int, int]] = {}
    for idx in range(dd_count):
        pos = dd_off + idx * 8
        if pos + 8 <= len(data):
            directories[idx] = struct.unpack_from("<II", data, pos)

    sec_off = opt_off + opt_size
    sections: list[dict[str, Any]] = []
    max_raw_end = sec_off + num_sections * 40
    for idx in range(num_sections):
        pos = sec_off + idx * 40
        if pos + 40 > len(data):
            limitations.append(f"Section header {idx} truncated.")
            break
        raw_name = data[pos : pos + 8].split(b"\x00", 1)[0].decode("ascii", errors="replace")
        vsize, va, rsize, roff = struct.unpack_from("<IIII", data, pos + 8)
        sec_end = min(len(data), roff + rsize)
        slice_bytes = data[roff:sec_end] if roff < len(data) and rsize > 0 else b""
        sections.append(
            {
                "name": raw_name,
                "virtual_address": va,
                "virtual_size": vsize,
                "raw_offset": roff,
                "raw_size": rsize,
                "entropy": shannon_entropy(slice_bytes[: 512 * 1024]),
            }
        )
        max_raw_end = max(max_raw_end, roff + rsize)

    imports: list[str] = []
    imp_rva, imp_size = directories.get(1, (0, 0))
    if imp_rva and imp_size:
        imp_off = _rva_to_offset(imp_rva, sections)
        if imp_off is not None:
            cursor = imp_off
            while cursor + 20 <= len(data) and len(imports) < 256:
                orig_first, _, _, name_rva, first_thunk = struct.unpack_from("<IIIII", data, cursor)
                if orig_first == 0 and name_rva == 0 and first_thunk == 0:
                    break
                name_off = _rva_to_offset(name_rva, sections)
                if name_off is not None:
                    dll_name = read_c_string(data, name_off, 128)
                    if dll_name:
                        imports.append(dll_name)
                cursor += 20

    exports: list[str] = []
    exp_rva, exp_size = directories.get(0, (0, 0))
    if exp_rva and exp_size:
        exp_off = _rva_to_offset(exp_rva, sections)
        if exp_off is not None and exp_off + 40 <= len(data):
            num_names = min(500 if detail == "complete" else 60, struct.unpack_from("<I", data, exp_off + 24)[0])
            names_rva = struct.unpack_from("<I", data, exp_off + 32)[0]
            names_off = _rva_to_offset(names_rva, sections)
            if names_off is not None:
                for idx in range(num_names):
                    if names_off + idx * 4 + 4 > len(data):
                        break
                    fn_rva = struct.unpack_from("<I", data, names_off + idx * 4)[0]
                    fn_off = _rva_to_offset(fn_rva, sections)
                    if fn_off is not None:
                        exports.append(read_c_string(data, fn_off, 128))

    sec_dir_off, sec_dir_size = directories.get(4, (0, 0))
    clr_rva, clr_size = directories.get(14, (0, 0))
    overlay_size = max(0, len(data) - max_raw_end) if max_raw_end < len(data) else 0
    markers = []
    if b"MEI\x0c\x0b\x0a\x0b\x0e" in data[-4096:]:
        markers.append("pyinstaller-mei")
    if b"---- Bun!" in data[-8192:] or b"Bun!" in data[-4096:]:
        markers.append("bun-standalone-candidate")
    if b"d3n0l4nd" in data[-8192:]:
        markers.append("deno-standalone-candidate")

    return (
        {
            "machine": PE_MACHINE_MAP.get(machine, hex(machine)),
            "pe_class": "PE32+" if is_pe64 else "PE32",
            "timestamp_utc_epoch": timestamp,
            "characteristics": hex(chars),
            "entry_point_rva": hex(entry_rva),
            "is_dotnet_cli": bool(clr_rva and clr_size),
            "authenticode_table": {"file_offset": sec_dir_off, "size": sec_dir_size} if sec_dir_size else None,
            "sections": sections,
            "import_dlls": imports,
            "export_names": exports,
            "overlay": {"offset": max_raw_end, "size": overlay_size} if overlay_size else None,
            "standalone_markers": markers,
        },
        limitations,
    )


def inspect_elf(data: bytes) -> tuple[dict[str, Any], list[str]]:
    """Inspect ELF32/ELF64 headers, sections, and DT_NEEDED shared libraries."""
    limitations: list[str] = []
    if len(data) < 52:
        return {"error": "truncated ELF header"}, ["ELF header smaller than 52 bytes."]
    ei_class = data[4]
    ei_data = data[5]
    endian = "<" if ei_data == 1 else ">" if ei_data == 2 else ""
    if ei_class not in (1, 2) or not endian:
        return {"error": "unsupported ELF class/endian"}, ["Unsupported ELF class or byte order."]

    is_64 = ei_class == 2
    min_hdr = 64 if is_64 else 52
    if len(data) < min_hdr:
        return {"error": "truncated ELF header"}, ["ELF header truncated."]

    e_type, e_machine = struct.unpack_from(endian + "HH", data, 16)
    if is_64:
        e_entry, e_phoff, e_shoff = struct.unpack_from(endian + "QQQ", data, 24)
        e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from(endian + "HHHH", data, 56)
    else:
        e_entry, e_phoff, e_shoff = struct.unpack_from(endian + "III", data, 24)
        e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from(endian + "HHHH", data, 44)

    sections: list[dict[str, Any]] = []
    shstr_bytes = b""
    if e_shoff and e_shentsize >= (64 if is_64 else 40) and e_shoff + e_shnum * e_shentsize <= len(data):
        if e_shstrndx < e_shnum:
            str_hdr_pos = e_shoff + e_shstrndx * e_shentsize
            str_off, str_size = struct.unpack_from(
                endian + ("QQ" if is_64 else "II"), data, str_hdr_pos + (24 if is_64 else 16)
            )
            shstr_bytes = data[str_off : str_off + str_size]

        for idx in range(min(e_shnum, 128)):
            pos = e_shoff + idx * e_shentsize
            sh_name_idx, sh_type = struct.unpack_from(endian + "II", data, pos)
            sh_offset, sh_size = struct.unpack_from(
                endian + ("QQ" if is_64 else "II"), data, pos + (24 if is_64 else 16)
            )
            sh_link = struct.unpack_from(endian + "I", data, pos + (40 if is_64 else 24))[0]
            name = read_c_string(shstr_bytes, sh_name_idx, 64) if shstr_bytes else f"sec_{idx}"
            sections.append(
                {
                    "name": name,
                    "type": sh_type,
                    "offset": sh_offset,
                    "size": sh_size,
                    "link": sh_link,
                }
            )
    else:
        limitations.append("ELF section header table absent or outside bounded read.")

    needed: list[str] = []
    for sec in sections:
        if sec["type"] == 6 and sec["link"] < len(sections):
            dynstr = sections[sec["link"]]
            dyn_bytes = data[sec["offset"] : sec["offset"] + sec["size"]]
            str_bytes = data[dynstr["offset"] : dynstr["offset"] + dynstr["size"]]
            step = 16 if is_64 else 8
            fmt = endian + ("qQ" if is_64 else "iI")
            for off in range(0, len(dyn_bytes) - step + 1, step):
                tag, val = struct.unpack_from(fmt, dyn_bytes, off)
                if tag == 0:
                    break
                if tag == 1:
                    lib = read_c_string(str_bytes, int(val), 128)
                    if lib:
                        needed.append(lib)

    elf_types = {1: "ET_REL", 2: "ET_EXEC", 3: "ET_DYN", 4: "ET_CORE"}
    return (
        {
            "elf_class": "ELF64" if is_64 else "ELF32",
            "endian": "little" if endian == "<" else "big",
            "type": elf_types.get(e_type, hex(e_type)),
            "machine": ELF_MACHINE_MAP.get(e_machine, str(e_machine)),
            "entry_point": hex(e_entry),
            "program_header_count": e_phnum,
            "sections": sections[:40],
            "dt_needed": needed,
        },
        limitations,
    )


def inspect_macho(data: bytes) -> tuple[dict[str, Any], list[str]]:
    """Inspect thin Mach-O or Fat Universal slices."""
    magic = data[:4]
    if magic in (b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca"):
        endian = ">" if magic == b"\xca\xfe\xba\xbe" else "<"
        nfat = struct.unpack_from(endian + "I", data, 4)[0]
        slices = []
        for idx in range(min(nfat, 16)):
            pos = 8 + idx * 20
            if pos + 20 > len(data):
                break
            cputype, cpusubtype, offset, size, _ = struct.unpack_from(endian + "IIIII", data, pos)
            slices.append({"cputype": hex(cputype), "cpusubtype": hex(cpusubtype), "offset": offset, "size": size})
        return {"kind": "fat-universal", "slice_count": nfat, "slices": slices}, []
    is_le = magic in (b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe")
    endian = "<" if is_le else ">"
    is_64 = magic in (b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf")
    cputype, cpusubtype, filetype, ncmds = struct.unpack_from(endian + "IIII", data, 4)
    return (
        {
            "kind": "macho-64" if is_64 else "macho-32",
            "cputype": hex(cputype),
            "cpusubtype": hex(cpusubtype),
            "filetype": filetype,
            "load_command_count": ncmds,
        },
        [],
    )


def _scan_apk_signing_block(data: bytes, cd_offset: int) -> dict[str, Any] | None:
    """Locate and decode APK Signing Block v2/v3 IDs right before ZIP central directory."""
    if cd_offset < 32 or cd_offset > len(data):
        return None
    if data[cd_offset - 16 : cd_offset] != b"APK Sig Block 42":
        return None
    block_size = struct.unpack_from("<Q", data, cd_offset - 24)[0]
    block_start = cd_offset - 8 - block_size
    if block_start < 0 or block_start + 8 > cd_offset - 24:
        return {"status": "malformed-block", "block_start": block_start}
    lead_size = struct.unpack_from("<Q", data, block_start)[0]
    if lead_size != block_size:
        return {"status": "size-mismatch", "block_start": block_start}

    schemes: list[str] = []
    pair_ids: list[str] = []
    cursor = block_start + 8
    limit = cd_offset - 24
    while cursor + 12 <= limit and len(pair_ids) < 256:
        pair_len = struct.unpack_from("<Q", data, cursor)[0]
        if pair_len < 4 or cursor + 8 + pair_len > limit:
            break
        pair_id = struct.unpack_from("<I", data, cursor + 8)[0]
        pair_ids.append(hex(pair_id))
        if pair_id in APK_BLOCK_IDS:
            schemes.append(APK_BLOCK_IDS[pair_id])
        cursor += 8 + pair_len

    return {
        "status": "present",
        "block_start": block_start,
        "block_end": cd_offset,
        "schemes": sorted(set(schemes)),
        "pair_ids": pair_ids,
    }


def inspect_zip_apk(path: Path, data: bytes, detail: str) -> tuple[dict[str, Any], list[str], str]:
    """Inspect ZIP/APK central directory, byte accounting, and APK signing block."""
    limitations: list[str] = []
    coverage_status = "complete"
    eocd_pos = data.rfind(b"PK\x05\x06")
    cd_offset = None
    cd_size = None
    if eocd_pos >= 0 and eocd_pos + 22 <= len(data):
        cd_size, cd_offset = struct.unpack_from("<II", data, eocd_pos + 12)

    apk_sig = _scan_apk_signing_block(data, cd_offset) if cd_offset is not None else None
    members: list[dict[str, Any]] = []
    first_header_offset: int | None = None
    android_markers = {"manifest": False, "dex_files": [], "native_abis": set()}

    try:
        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            for info in infos:
                if first_header_offset is None or info.header_offset < first_header_offset:
                    first_header_offset = info.header_offset
                if info.filename == "AndroidManifest.xml":
                    android_markers["manifest"] = True
                elif info.filename.startswith("classes") and info.filename.endswith(".dex"):
                    android_markers["dex_files"].append(info.filename)
                elif info.filename.startswith("lib/") and info.filename.endswith(".so"):
                    parts = info.filename.split("/")
                    if len(parts) >= 3:
                        android_markers["native_abis"].add(parts[1])
                cap = len(infos) if detail == "complete" else MAX_MEMBERS_SUMMARY
                if len(members) < cap:
                    members.append(
                        {
                            "name": info.filename,
                            "compress_size": info.compress_size,
                            "file_size": info.file_size,
                            "header_offset": info.header_offset,
                            "crc32": hex(info.CRC),
                        }
                    )
            total_entries = len(infos)
    except zipfile.BadZipFile as exc:
        return {"error": f"invalid zip container: {exc}"}, [str(exc)], "unknown"

    if first_header_offset and first_header_offset > 0:
        coverage_status = "unknown"
        limitations.append(
            f"Unaccounted prefix of {first_header_offset} bytes precedes first ZIP local header."
        )
    if apk_sig and apk_sig.get("status") != "present":
        coverage_status = "unknown"
        limitations.append(f"APK signing block anomaly: {apk_sig.get('status')}.")

    return (
        {
            "container_subtype": "apk" if android_markers["manifest"] else "zip",
            "entry_count": total_entries,
            "central_directory_offset": cd_offset,
            "central_directory_size": cd_size,
            "first_local_header_offset": first_header_offset,
            "apk_signing_block": apk_sig,
            "android": {
                "has_manifest": android_markers["manifest"],
                "dex_files": sorted(android_markers["dex_files"]),
                "native_abis": sorted(android_markers["native_abis"]),
            },
            "members": members,
            "members_truncated": total_entries > len(members),
        },
        limitations,
        coverage_status,
    )


def _walk_asar_nodes(
    node: dict[str, Any],
    prefix: str,
    data_base: int,
    file_size: int,
    unpacked_root: Path | None,
    entries: list[dict[str, Any]],
    mismatches: list[dict[str, Any]],
) -> None:
    """Recursively inventory ASAR entries, bounds, and companion .unpacked digests."""
    files = node.get("files")
    if not isinstance(files, dict):
        return
    for name, child in sorted(files.items()):
        rel = f"{prefix}/{name}" if prefix else name
        if not isinstance(child, dict):
            continue
        if "files" in child:
            _walk_asar_nodes(child, rel, data_base, file_size, unpacked_root, entries, mismatches)
            continue
        is_unpacked = bool(child.get("unpacked"))
        declared_size = int(child.get("size", 0)) if isinstance(child.get("size"), int) else None
        raw_offset = child.get("offset")
        offset_int = int(raw_offset) if isinstance(raw_offset, str) and raw_offset.isdigit() else None
        integrity = child.get("integrity") if isinstance(child.get("integrity"), dict) else None
        in_bounds = True
        if not is_unpacked and offset_int is not None and declared_size is not None:
            in_bounds = data_base + offset_int + declared_size <= file_size

        unpacked_status = None
        if is_unpacked and unpacked_root and unpacked_root.is_dir():
            target = (unpacked_root / rel).resolve()
            try:
                target.relative_to(unpacked_root.resolve())
                if target.is_file():
                    actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
                    expected = integrity.get("hash") if integrity else None
                    alg = integrity.get("algorithm") if integrity else None
                    if alg == "SHA256" and expected and actual_sha != expected:
                        unpacked_status = "digest-mismatch"
                        mismatches.append({"path": rel, "expected": expected, "actual": actual_sha})
                    else:
                        unpacked_status = "present"
                else:
                    unpacked_status = "missing"
            except ValueError:
                unpacked_status = "path-escape-rejected"

        entries.append(
            {
                "path": rel,
                "size": declared_size,
                "offset": offset_int,
                "unpacked": is_unpacked,
                "in_bounds": in_bounds,
                "unpacked_status": unpacked_status,
                "has_integrity": integrity is not None,
            }
        )


def inspect_asar(path: Path, data: bytes, detail: str) -> tuple[dict[str, Any], list[str], str]:
    """Parse Electron ASAR pickle header, verify member ranges, and check .unpacked hashes."""
    limitations: list[str] = []
    coverage = "complete"
    p1, p2, p3, str_len = struct.unpack_from("<IIII", data, 0)
    data_base = 8 + p2
    if 16 + str_len > len(data):
        return {"error": "asar header truncated"}, ["ASAR header exceeds readable buffer."], "unknown"
    try:
        header = json.loads(data[16 : 16 + str_len].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"error": f"invalid asar json: {exc}"}, [str(exc)], "unknown"

    unpacked_candidate = Path(str(path) + ".unpacked")
    entries: list[dict[str, Any]] = []
    mismatches: list[dict[str, Any]] = []
    _walk_asar_nodes(header, "", data_base, len(data), unpacked_candidate, entries, mismatches)
    out_of_bounds = [e["path"] for e in entries if not e["in_bounds"]]
    if out_of_bounds or mismatches:
        coverage = "unknown"
        if out_of_bounds:
            limitations.append(f"{len(out_of_bounds)} ASAR packed entries leave archive bounds.")
        if mismatches:
            limitations.append(f"{len(mismatches)} .unpacked files contradict header SHA256 integrity.")

    cap = len(entries) if detail == "complete" else MAX_MEMBERS_SUMMARY
    return (
        {
            "header_pickle": {"payload_size": p1, "header_size": p2, "object_size": p3, "json_bytes": str_len},
            "data_base_offset": data_base,
            "entry_count": len(entries),
            "unpacked_dir_present": unpacked_candidate.is_dir(),
            "unpacked_mismatches": mismatches,
            "out_of_bounds_entries": out_of_bounds,
            "entries": entries[:cap],
            "entries_truncated": len(entries) > cap,
        },
        limitations,
        coverage,
    )


def _walk_code_object(code: types.CodeType, depth: int, names_out: list[str], consts_out: list[str]) -> None:
    """Safely summarize compiled Python code object names and literal constants."""
    if depth > 6 or len(names_out) > 200:
        return
    label = getattr(code, "co_qualname", None) or code.co_name
    if label:
        names_out.append(str(label))
    for item in code.co_consts:
        if isinstance(item, types.CodeType):
            _walk_code_object(item, depth + 1, names_out, consts_out)
        elif isinstance(item, (int, float, str, bool)) and len(consts_out) < 120:
            preview = str(item)[:80]
            if preview not in consts_out:
                consts_out.append(preview)


def inspect_pyc(data: bytes) -> tuple[dict[str, Any], list[str], str]:
    """Decode CPython .pyc 16-byte header and inspect code objects without execution."""
    limitations: list[str] = []
    magic = struct.unpack_from("<H", data, 0)[0]
    flags = struct.unpack_from("<I", data, 4)[0]
    hash_based = (flags & 0x1) != 0
    check_source = (flags & 0x2) != 0
    field_a, field_b = struct.unpack_from("<II", data, 8)
    bytecode = data[16:]
    bytecode_sha256 = hashlib.sha256(bytecode).hexdigest()

    code_names: list[str] = []
    const_previews: list[str] = []
    coverage = "complete"
    try:
        loaded = marshal.loads(bytecode)
        if isinstance(loaded, types.CodeType):
            _walk_code_object(loaded, 0, code_names, const_previews)
    except Exception as exc:
        coverage = "unknown"
        limitations.append(f"marshal payload could not be decoded cleanly ({type(exc).__name__}): {exc}")

    return (
        {
            "magic": magic,
            "cpython_series": PYC_MAGIC_MAP.get(magic, "unknown"),
            "flags": flags,
            "hash_based": hash_based,
            "check_source": check_source,
            "source_hash_hex": data[8:16].hex() if hash_based else None,
            "mtime_epoch": field_a if not hash_based else None,
            "source_size_bytes": field_b if not hash_based else None,
            "bytecode_sha256": bytecode_sha256,
            "code_object_names": code_names,
            "constant_previews": const_previews,
        },
        limitations,
        coverage,
    )


def inspect_wasm(data: bytes) -> tuple[dict[str, Any], list[str]]:
    """Decode WASM binary header, sections, and export symbols."""
    if len(data) < 8:
        return {"error": "truncated wasm header"}, ["WASM binary shorter than 8 bytes."]
    version = struct.unpack_from("<I", data, 4)[0]
    cursor = 8
    sections: list[dict[str, Any]] = []
    exports: list[dict[str, Any]] = []
    custom_names: list[str] = []
    limitations: list[str] = []

    while cursor < len(data) and len(sections) < 128:
        sec_id = data[cursor]
        cursor += 1
        decoded = read_uleb128(data, cursor)
        if decoded is None:
            limitations.append(f"Truncated WASM section length near offset {cursor}.")
            break
        sec_size, payload_start = decoded
        payload_end = payload_start + sec_size
        if payload_end > len(data):
            limitations.append(f"WASM section {sec_id} truncated beyond EOF.")
            break
        sections.append(
            {
                "id": sec_id,
                "name": WASM_SECTIONS.get(sec_id, f"sec_{sec_id}"),
                "offset": payload_start,
                "size": sec_size,
            }
        )
        if sec_id == 0:
            name_dec = read_uleb128(data, payload_start)
            if name_dec and name_dec[1] + name_dec[0] <= payload_end:
                cname = data[name_dec[1] : name_dec[1] + name_dec[0]].decode("utf-8", errors="replace")
                custom_names.append(cname)
        elif sec_id == 7:
            cnt_dec = read_uleb128(data, payload_start)
            if cnt_dec:
                exp_cnt, exp_pos = cnt_dec
                for _ in range(min(exp_cnt, 200)):
                    nlen_dec = read_uleb128(data, exp_pos)
                    if not nlen_dec or nlen_dec[1] + nlen_dec[0] + 1 > payload_end:
                        break
                    nlen, nstart = nlen_dec
                    ename = data[nstart : nstart + nlen].decode("utf-8", errors="replace")
                    kind = data[nstart + nlen]
                    idx_dec = read_uleb128(data, nstart + nlen + 1)
                    if not idx_dec:
                        break
                    exports.append({"name": ename, "kind": kind, "index": idx_dec[0]})
                    exp_pos = idx_dec[1]
        cursor = payload_end

    return (
        {
            "version": version,
            "sections": sections,
            "custom_sections": custom_names,
            "exports": exports,
        },
        limitations,
    )


def inspect_gguf(data: bytes) -> tuple[dict[str, Any], list[str]]:
    """Decode GGUF magic header, version, tensor count, and metadata count."""
    if len(data) < 24:
        return {"error": "truncated gguf header"}, ["GGUF header smaller than 24 bytes."]
    version = struct.unpack_from("<I", data, 4)[0]
    tensor_count, kv_count = struct.unpack_from("<QQ", data, 8)
    return (
        {
            "version": version,
            "declared_tensor_count": tensor_count,
            "declared_metadata_kv_count": kv_count,
        },
        [],
    )


def inspect_esp32(data: bytes) -> tuple[dict[str, Any], list[str]]:
    """Decode ESP32 0xE9 image header, segment layout, and app descriptor."""
    magic = data[0]
    seg_count = data[1]
    spi_mode = data[2]
    entry_addr = struct.unpack_from("<I", data, 4)[0]
    chip_id = struct.unpack_from("<H", data, 12)[0]
    cursor = 24
    segments: list[dict[str, Any]] = []
    limitations: list[str] = []
    app_desc: dict[str, Any] | None = None

    for idx in range(seg_count):
        if cursor + 8 > len(data):
            limitations.append(f"ESP segment {idx} header truncated.")
            break
        load_addr, seg_len = struct.unpack_from("<II", data, cursor)
        data_off = cursor + 8
        if idx == 0 and data_off + 256 <= len(data):
            desc_magic = struct.unpack_from("<I", data, data_off)[0]
            if desc_magic == 0xABCD5432:
                app_desc = {
                    "version": read_c_string(data, data_off + 16, 32),
                    "project_name": read_c_string(data, data_off + 48, 32),
                    "compile_time": read_c_string(data, data_off + 80, 16),
                    "compile_date": read_c_string(data, data_off + 96, 16),
                    "idf_ver": read_c_string(data, data_off + 112, 32),
                }
        segments.append({"index": idx, "load_address": hex(load_addr), "data_offset": data_off, "length": seg_len})
        cursor = data_off + seg_len

    return (
        {
            "magic": hex(magic),
            "segment_count": seg_count,
            "spi_mode": spi_mode,
            "entry_address": hex(entry_addr),
            "chip_id": chip_id,
            "segments": segments,
            "app_descriptor": app_desc,
        },
        limitations,
    )


def inspect_sqlite(path: Path) -> tuple[dict[str, Any], list[str], str]:
    """Read SQLite schema tables, indexes, and row counts strictly in read-only mode."""
    uri = path.resolve().as_uri() + "?mode=ro"
    tables: list[dict[str, Any]] = []
    indexes: list[str] = []
    limitations: list[str] = []
    try:
        conn = sqlite3.connect(uri, uri=True)
        try:
            cur = conn.cursor()
            rows = cur.execute(
                "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
            ).fetchall()
            for obj_type, name, ddl in rows:
                if obj_type == "index":
                    indexes.append(name)
                elif obj_type == "table":
                    safe_ident = '"' + str(name).replace('"', '""') + '"'
                    count = cur.execute(f"SELECT COUNT(*) FROM {safe_ident}").fetchone()[0]
                    tables.append({"name": name, "row_count": count, "ddl": ddl})
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return {"error": f"sqlite read error: {exc}"}, [str(exc)], "unknown"
    return {"tables": tables, "indexes": indexes}, limitations, "complete"


def inspect_har(path: Path) -> tuple[dict[str, Any], list[str], str]:
    """Summarize HAR endpoints without emitting auth headers, cookies, or secret tokens."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError as exc:
        return {"error": f"invalid HAR json: {exc}"}, [str(exc)], "unknown"

    entries = payload.get("log", {}).get("entries", [])
    if not isinstance(entries, list):
        return {"error": "HAR missing log.entries list"}, ["HAR log.entries missing."], "unknown"

    grouped: dict[tuple[str, str, str], dict[str, Any]] = {}
    origins: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        req = entry.get("request", {})
        resp = entry.get("response", {})
        method = str(req.get("method", "GET")).upper()
        url = str(req.get("url", ""))
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else ""
        if origin:
            origins.add(origin)
        key = (method, origin, parsed.path or "/")
        bucket = grouped.setdefault(key, {"method": method, "origin": origin, "path": key[2], "count": 0, "statuses": []})
        bucket["count"] += 1
        status = resp.get("status")
        if isinstance(status, int) and status not in bucket["statuses"]:
            bucket["statuses"].append(status)

    return (
        {
            "entry_count": len(entries),
            "origins": sorted(origins),
            "endpoints": list(grouped.values())[:200],
        },
        [],
        "complete",
    )


def inspect_js_bundle(data: bytes) -> dict[str, Any]:
    """Extract URLs, candidate paths, Electron IPC channels, and sourcemap links safely."""
    text = data.decode("utf-8", errors="replace")
    urls = sorted(
        set(re.findall(r"(?:https?|wss?)://[A-Za-z0-9._~:/?#\[\]@!$&*+,=%-]{4,180}", text))
    )
    routes = sorted(set(re.findall(r"[\"'](/api/[A-Za-z0-9_./:-]{1,120}|/v\d+/[A-Za-z0-9_./:-]{1,120})[\"']", text)))
    ipc = sorted(
        set(
            re.findall(
                r"(?:ipcRenderer|ipcMain)\.(?:on|once|handle|invoke|send)\(\s*[\"']([^\"']{1,100})[\"']",
                text,
            )
        )
    )
    sourcemaps = sorted(set(re.findall(r"sourceMappingURL=([^\s*\"']+)", text)))
    return {
        "line_count": text.count("\n") + 1,
        "origins_and_urls": urls[:100],
        "api_routes": routes[:100],
        "electron_ipc_channels": ipc[:100],
        "sourcemaps": sourcemaps[:20],
        "credential_markers": scan_cred_markers_text(text),
    }


def make_evidence(
    command: str,
    target: dict[str, Any],
    observations: dict[str, Any],
    inferences: list[str],
    limitations: list[str],
    unknowns: list[str],
    probes: list[str],
    coverage_status: str = "complete",
    coverage_scope: str = "root",
) -> dict[str, Any]:
    """Assemble canonical REA-shaped Evidence JSON with SHA-256 content ID."""
    body = {
        "schema_version": "my-rea.evidence.v1",
        "command": command,
        "authority": "observed",
        "coverage": {"scope": coverage_scope, "status": coverage_status},
        "target": target,
        "observations": observations,
        "inferences": inferences,
        "limitations": limitations,
        "unknowns": unknowns,
        "recommended_probes": probes,
    }
    digest = hashlib.sha256(canonical_json_bytes(body)).hexdigest()
    return {"evidence_id": f"ev_{digest}", **body}


def run_inspect(path: Path, detail: str = "summary") -> dict[str, Any]:
    """Inspect a local binary, archive, database, HAR capture, or JS file read-only."""
    if not path.is_file():
        raise FileNotFoundError(f"Target file does not exist: {path}")

    data, file_size, sha256_hex, file_truncated = read_bounded_file(path)
    fmt = detect_format(path, data)
    limitations: list[str] = []
    if file_truncated:
        limitations.append(
            f"File size {file_size} bytes exceeds read budget {MAX_INSPECT_BYTES}; prefix analyzed only."
        )
    unknowns: list[str] = []
    inferences: list[str] = []
    probes: list[str] = []
    coverage_status = "unknown" if file_truncated else "complete"
    coverage_scope = "root"
    observations: dict[str, Any] = {
        "detected_format": fmt,
        "leading_bytes_hex": data[:32].hex(),
        "entropy": entropy_profile(data),
    }

    if fmt == "pe":
        pe_obs, pe_lim = inspect_pe(data, detail)
        observations["pe"] = pe_obs
        limitations.extend(pe_lim)
        if pe_obs.get("is_dotnet_cli"):
            inferences.append("PE declares a CLR/.NET CLI header; inspect managed metadata before native assumptions.")
            probes.append("Run REA inspect_managed_artifact or ILSpy on this .NET assembly.")
        if pe_obs.get("overlay"):
            unknowns.append("PE trailing overlay bytes exist past declared section bounds.")
            probes.append("Check overlay start offset for installer payloads or PyInstaller CArchive.")
    elif fmt == "elf":
        elf_obs, elf_lim = inspect_elf(data)
        observations["elf"] = elf_obs
        limitations.extend(elf_lim)
        probes.append("Inspect dynamic symbols or load into Ghidra/pwntools for control-flow recovery.")
    elif fmt in ("macho", "macho-fat"):
        macho_obs, macho_lim = inspect_macho(data)
        observations["macho"] = macho_obs
        limitations.extend(macho_lim)
    elif fmt == "zip":
        zip_obs, zip_lim, zip_cov = inspect_zip_apk(path, data, detail)
        observations["archive"] = zip_obs
        limitations.extend(zip_lim)
        coverage_scope = "container-entries"
        if zip_cov == "unknown":
            coverage_status = "unknown"
            unknowns.append("ZIP byte accounting or APK signing block reported unaccounted ranges.")
        if zip_obs.get("container_subtype") == "apk":
            probes.append("Run REA inspect_android_package or JADX on extracted classes.dex.")
    elif fmt == "asar":
        asar_obs, asar_lim, asar_cov = inspect_asar(path, data, detail)
        observations["asar"] = asar_obs
        limitations.extend(asar_lim)
        coverage_scope = "container-entries"
        if asar_cov == "unknown":
            coverage_status = "unknown"
            unknowns.append("ASAR bounds or .unpacked integrity verification flagged discrepancies.")
        probes.append("Inspect entrypoint main/preload JavaScript modules extracted from ASAR.")
    elif fmt == "pyc":
        pyc_obs, pyc_lim, pyc_cov = inspect_pyc(data)
        observations["pyc"] = pyc_obs
        limitations.extend(pyc_lim)
        if pyc_cov == "unknown":
            coverage_status = "unknown"
            unknowns.append("Marshal payload did not fully decode under current interpreter.")
        inferences.append("Decoded header/code names do not prove corresponding .py source exists.")
    elif fmt == "wasm":
        wasm_obs, wasm_lim = inspect_wasm(data)
        observations["wasm"] = wasm_obs
        limitations.extend(wasm_lim)
        if wasm_lim:
            coverage_status = "unknown"
            unknowns.append("WASM section stream hit truncation or parse boundaries.")
    elif fmt == "gguf":
        gguf_obs, gguf_lim = inspect_gguf(data)
        observations["gguf"] = gguf_obs
        limitations.extend(gguf_lim)
        inferences.append("GGUF header declarations do not establish runtime inference behavior.")
    elif fmt == "esp32":
        esp_obs, esp_lim = inspect_esp32(data)
        observations["esp32"] = esp_obs
        limitations.extend(esp_lim)
        if esp_lim:
            coverage_status = "unknown"
    elif fmt == "sqlite":
        sql_obs, sql_lim, sql_cov = inspect_sqlite(path)
        observations["sqlite"] = sql_obs
        limitations.extend(sql_lim)
        coverage_status = "unknown" if file_truncated or sql_cov == "unknown" else "complete"
    elif fmt == "har":
        har_obs, har_lim, har_cov = inspect_har(path)
        observations["har"] = har_obs
        limitations.extend(har_lim)
        coverage_status = "unknown" if file_truncated or har_cov == "unknown" else "complete"
    elif fmt == "javascript":
        observations["javascript"] = inspect_js_bundle(data)
    else:
        max_str = MAX_STRINGS_COMPLETE if detail == "complete" else MAX_STRINGS_SUMMARY
        observations["strings"] = extract_printable_strings(data, max_str)
        coverage_status = "unknown"
        unknowns.append("Binary magic did not match a structured parser; only byte/string surface read.")
        probes.append("Identify magic header or open with Ghidra raw-binary if architecture is known.")

    if detail == "complete" and "strings" not in observations and fmt not in ("har", "javascript", "sqlite"):
        observations["strings"] = extract_printable_strings(data, MAX_STRINGS_COMPLETE)

    target_info = {
        "name": path.name,
        "suffix": path.suffix.lower(),
        "size_bytes": file_size,
        "sha256": sha256_hex,
    }
    return make_evidence(
        "inspect",
        target_info,
        observations,
        inferences,
        limitations,
        unknowns,
        probes,
        coverage_status=coverage_status,
        coverage_scope=coverage_scope,
    )


def _extract_comparable_sets(ev: dict[str, Any]) -> tuple[dict[str, str], set[str]]:
    """Extract normalized member map and symbol names from an Evidence record."""
    obs = ev.get("observations", {})
    members: dict[str, str] = {}
    symbols: set[str] = set()

    if "archive" in obs and isinstance(obs["archive"], dict):
        for item in obs["archive"].get("members", []):
            members[item["name"]] = f"size={item.get('file_size')},crc={item.get('crc32')}"
    if "asar" in obs and isinstance(obs["asar"], dict):
        for item in obs["asar"].get("entries", []):
            members[item["path"]] = f"size={item.get('size')},unpacked={item.get('unpacked')}"
    if "pe" in obs and isinstance(obs["pe"], dict):
        symbols.update(obs["pe"].get("export_names", []))
        symbols.update(obs["pe"].get("import_dlls", []))
    if "wasm" in obs and isinstance(obs["wasm"], dict):
        for exp in obs["wasm"].get("exports", []):
            symbols.add(f"{exp.get('kind')}:{exp.get('name')}")
    if "pyc" in obs and isinstance(obs["pyc"], dict):
        symbols.update(obs["pyc"].get("code_object_names", []))
    if "sqlite" in obs and isinstance(obs["sqlite"], dict):
        for tbl in obs["sqlite"].get("tables", []):
            members[tbl["name"]] = f"rows={tbl.get('row_count')}"
    return members, symbols


def _load_or_inspect(spec: Path) -> dict[str, Any]:
    """Load an existing Evidence JSON if valid, otherwise inspect target file."""
    if spec.suffix.lower() == ".json":
        try:
            loaded = json.loads(spec.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded.get("schema_version") == "my-rea.evidence.v1":
                return loaded
        except (OSError, json.JSONDecodeError):
            pass
    return run_inspect(spec, detail="complete")


def run_compare(left_path: Path, right_path: Path) -> dict[str, Any]:
    """Compare two Evidence JSON records or two artifacts and preserve partial-coverage unknowns."""
    left = _load_or_inspect(left_path)
    right = _load_or_inspect(right_path)
    l_members, l_syms = _extract_comparable_sets(left)
    r_members, r_syms = _extract_comparable_sets(right)

    added_members = sorted(set(r_members) - set(l_members))
    removed_members = sorted(set(l_members) - set(r_members))
    changed_members = sorted(k for k in (set(l_members) & set(r_members)) if l_members[k] != r_members[k])

    added_symbols = sorted(r_syms - l_syms)
    removed_symbols = sorted(l_syms - r_syms)

    left_cov = left.get("coverage", {}).get("status", "unknown")
    right_cov = right.get("coverage", {}).get("status", "unknown")
    unknown_deltas: list[str] = []
    if left_cov != "complete" or right_cov != "complete":
        unknown_deltas.append(
            f"Incomplete source coverage (left={left_cov}, right={right_cov}); absence of delta does not prove identical behavior."
        )

    observations = {
        "left_evidence_id": left.get("evidence_id"),
        "right_evidence_id": right.get("evidence_id"),
        "sha256_changed": left.get("target", {}).get("sha256") != right.get("target", {}).get("sha256"),
        "added_members": added_members,
        "removed_members": removed_members,
        "changed_members": changed_members,
        "added_symbols": added_symbols,
        "removed_symbols": removed_symbols,
        "unknown_deltas": unknown_deltas,
    }
    return make_evidence(
        "compare",
        {"left": left.get("target"), "right": right.get("target")},
        observations,
        [],
        [],
        unknown_deltas,
        ["Inspect modified exports or runtime flows on changed members."] if changed_members or added_members else [],
        coverage_status="unknown" if unknown_deltas else "complete",
        coverage_scope="container-entries",
    )


def evaluate_ledger(ledger: dict[str, Any], unknowns_data: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute REA reconstruction obligation ledger summary and gate status."""
    obligations = ledger.get("obligations", [])
    if not isinstance(obligations, list) or len(obligations) == 0:
        return {"status": "unknown", "total": 0, "required": 0, "verified": 0, "required_open": 0, "reasons": ["Empty obligation list."]}

    unknown_heads: dict[str, dict[str, Any]] = {}
    if unknowns_data and isinstance(unknowns_data.get("unknowns"), list):
        for item in unknowns_data["unknowns"]:
            uid = item.get("unknown_id")
            if uid and (uid not in unknown_heads or item.get("revision", 0) > unknown_heads[uid].get("revision", 0)):
                unknown_heads[uid] = item

    required_items = [o for o in obligations if o.get("required", True)]
    required_open = [o for o in required_items if o.get("status") != "verified"]
    verified_count = sum(1 for o in obligations if o.get("status") == "verified")
    limitations = ledger.get("coverage", {}).get("limitations", []) or []

    reasons: list[str] = []
    status = "open"
    for item in required_open:
        diags = item.get("diagnostics", []) or []
        if item.get("status") == "contradicted" or "verifier-failed" in diags or "fixture-failed" in diags:
            status = "failed"
            reasons.append(f"{item.get('obligation_id')}: status={item.get('status')}, diagnostics={diags}")

    if status != "failed":
        if limitations:
            status = "unknown"
            reasons.append("Ledger declares coverage limitations.")
        elif any(o.get("status") == "unknown" for o in required_open):
            status = "unknown"
            reasons.append("One or more required obligations hold unknown status.")
        elif any(
            uid in unknown_heads and unknown_heads[uid].get("status") != "resolved"
            for o in required_items
            for uid in (o.get("residual_unknown_ids") or [])
        ):
            status = "open"
            reasons.append("Open residual unknowns remain bound to required obligations.")
        elif len(required_open) == 0:
            missing_oracles = [
                o.get("obligation_id")
                for o in required_items
                if not isinstance(o.get("oracle"), dict) or not o.get("authority_references")
            ]
            if missing_oracles:
                status = "open"
                reasons.append(f"Verified required items lack oracle or authority_references: {missing_oracles}")
            else:
                status = "ready"

    return {
        "status": status,
        "total": len(obligations),
        "required": len(required_items),
        "verified": verified_count,
        "required_open": len(required_open),
        "reasons": reasons,
    }


def ledger_init(ledger_path: Path, target_path: Path | None, project_slug: str) -> dict[str, Any]:
    """Initialize a typed obligation ledger JSON file from bundled template defaults."""
    if DEFAULT_LEDGER_TEMPLATE.is_file():
        data = json.loads(DEFAULT_LEDGER_TEMPLATE.read_text(encoding="utf-8"))
    else:
        data = {"project": project_slug, "target": {}, "coverage": {"status": "complete", "limitations": []}, "obligations": []}

    data["project"] = project_slug
    if target_path and target_path.is_file():
        _, _, sha, _ = read_bounded_file(target_path)
        data["target"] = {"name": target_path.name, "path": target_path.name, "sha256": sha}
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


def ledger_update(
    ledger_path: Path,
    obligation_id: str,
    status: str,
    layer: str | None = None,
    evidence_id: str | None = None,
    oracle_note: str | None = None,
) -> dict[str, Any]:
    """Update or insert a typed obligation while enforcing valid statuses and layers."""
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Expected one of {VALID_STATUSES}")
    if layer and layer not in VALID_APPLICATION_LAYERS:
        raise ValueError(f"Invalid application_layer '{layer}'. Expected one of {VALID_APPLICATION_LAYERS}")

    data = json.loads(ledger_path.read_text(encoding="utf-8"))
    obligations = data.setdefault("obligations", [])
    target_item = next((o for o in obligations if o.get("obligation_id") == obligation_id), None)
    if target_item is None:
        target_item = {
            "obligation_id": obligation_id,
            "title": obligation_id,
            "application_layer": layer or "other",
            "required": True,
            "status": status,
            "source_state": "observed" if evidence_id else "candidate",
            "owner": None,
            "verifier": "rea_workbench" if status == "verified" else None,
            "oracle": {},
            "authority_references": [],
            "diagnostics": [],
            "residual_unknown_ids": [],
            "revision": 1,
        }
        obligations.append(target_item)
    else:
        target_item["status"] = status
        if layer:
            target_item["application_layer"] = layer
        target_item["revision"] = int(target_item.get("revision", 1)) + 1

    if evidence_id:
        refs = target_item.setdefault("authority_references", [])
        if not any(r.get("evidence_id") == evidence_id for r in refs):
            refs.append({"evidence_id": evidence_id, "authority": "observed"})
        target_item["source_state"] = "observed"
    if oracle_note:
        target_item.setdefault("oracle", {})["behavioral"] = oracle_note

    eval_summary = evaluate_ledger(data)
    data["status"] = eval_summary["status"]
    ledger_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return eval_summary


def unknown_mutate(
    unknowns_path: Path,
    unknown_id: str,
    summary_text: str,
    status: str,
    evidence_id: str | None = None,
) -> dict[str, Any]:
    """Append a new revision of a residual unknown to .rea/unknowns.json."""
    if unknowns_path.is_file():
        doc = json.loads(unknowns_path.read_text(encoding="utf-8"))
    else:
        doc = {"unknowns": []}
    items = doc.setdefault("unknowns", [])
    prev_rev = max((i.get("revision", 0) for i in items if i.get("unknown_id") == unknown_id), default=0)
    entry = {
        "unknown_id": unknown_id,
        "revision": prev_rev + 1,
        "status": status,
        "summary": summary_text,
        "supporting_evidence_ids": [evidence_id] if evidence_id else [],
    }
    items.append(entry)
    unknowns_path.parent.mkdir(parents=True, exist_ok=True)
    unknowns_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return entry


def check_prose_file(file_path: Path, require_boundaries: bool = False) -> list[str]:
    """Verify a Markdown deliverable against humanizer, PII, and three-boundary rules."""
    raw = file_path.read_bytes()
    errors: list[str] = []
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append("File starts with UTF-8 BOM.")
    text = raw.decode("utf-8", errors="replace")

    if any(m in text for m in ("\u00e2\u20ac\u201d", "\u00e2\u20ac\u201c", "\u0393\u00c7")):
        errors.append("Mojibake characters detected.")

    for line_no, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if "\u2014" in line or "\u2013" in line:
            errors.append(f"Line {line_no}: Unicode em/en dash found.")
        if any(q in line for q in ("\u2018", "\u2019", "\u201c", "\u201d")):
            errors.append(f"Line {line_no}: Curly quotation mark found.")
        if " -- " in line and not stripped.startswith("```"):
            errors.append(f"Line {line_no}: Spaced double-hyphen dash found.")
        if LOCAL_PATH_PATTERN.search(line):
            errors.append(f"Line {line_no}: Local home directory path found.")
        if scan_cred_markers_text(line):
            errors.append(f"Line {line_no}: Possible credential marker pattern found.")
        if stripped.startswith("`") or stripped.startswith(">"):
            continue
        if BANNED_AI_PATTERN.search(line):
            word = BANNED_AI_PATTERN.search(line).group(0)
            errors.append(f"Line {line_no}: Banned AI word '{word}'.")
        if SPECULATIVE_PATTERN.search(line):
            phrase = SPECULATIVE_PATTERN.search(line).group(0)
            errors.append(f"Line {line_no}: Speculative phrase '{phrase}'.")

    if require_boundaries:
        for heading in ("Verified", "Unverified", "Unknown"):
            if not re.search(rf"(^|\n)(?:#+\s*|\*\*){heading}\b", text):
                errors.append(f"Missing required three-boundary heading '{heading}'.")
    return errors


def build_parser() -> argparse.ArgumentParser:
    """Construct CLI subcommands for rea_workbench."""
    parser = argparse.ArgumentParser(description="My REA pure-Python offline RE workbench")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect a binary, archive, SQLite, HAR, or JS artifact")
    p_ins.add_argument("target", type=Path)
    p_ins.add_argument("--detail", choices=("summary", "complete"), default="summary")
    p_ins.add_argument("--json", action="store_true")
    p_ins.add_argument("--out-evidence", type=Path)

    p_cmp = sub.add_parser("compare", help="Compare two artifacts or Evidence JSON files")
    p_cmp.add_argument("left", type=Path)
    p_cmp.add_argument("right", type=Path)
    p_cmp.add_argument("--json", action="store_true")

    p_li = sub.add_parser("ledger-init", help="Initialize .rea/obligations.json")
    p_li.add_argument("--ledger", type=Path, default=Path(".rea/obligations.json"))
    p_li.add_argument("--target", type=Path)
    p_li.add_argument("--project", default="target-project")

    p_lu = sub.add_parser("ledger-update", help="Update an obligation status cleanly")
    p_lu.add_argument("--ledger", type=Path, default=Path(".rea/obligations.json"))
    p_lu.add_argument("--id", required=True)
    p_lu.add_argument("--status", required=True, choices=VALID_STATUSES)
    p_lu.add_argument("--layer", choices=VALID_APPLICATION_LAYERS)
    p_lu.add_argument("--evidence-id")
    p_lu.add_argument("--oracle")

    p_le = sub.add_parser("ledger-eval", help="Evaluate obligation ledger readiness")
    p_le.add_argument("--ledger", type=Path, default=Path(".rea/obligations.json"))
    p_le.add_argument("--unknowns", type=Path, default=Path(".rea/unknowns.json"))

    p_ur = sub.add_parser("unknown-record", help="Record an open residual unknown")
    p_ur.add_argument("--unknowns", type=Path, default=Path(".rea/unknowns.json"))
    p_ur.add_argument("--id", required=True)
    p_ur.add_argument("--summary", required=True)
    p_ur.add_argument("--evidence-id")

    p_ux = sub.add_parser("unknown-resolve", help="Resolve an open residual unknown")
    p_ux.add_argument("--unknowns", type=Path, default=Path(".rea/unknowns.json"))
    p_ux.add_argument("--id", required=True)
    p_ux.add_argument("--summary", required=True)
    p_ux.add_argument("--evidence-id")

    p_vp = sub.add_parser("verify-prose", help="Lint prose deliverables against humanizer and leak rules")
    p_vp.add_argument("target", type=Path)
    p_vp.add_argument("--require-boundaries", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Dispatch CLI commands cleanly and emit deterministic JSON summaries."""
    args = build_parser().parse_args(argv)

    if args.cmd == "inspect":
        result = run_inspect(args.target, detail=args.detail)
        if args.out_evidence:
            args.out_evidence.parent.mkdir(parents=True, exist_ok=True)
            args.out_evidence.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
        return 0

    if args.cmd == "compare":
        result = run_compare(args.left, args.right)
        print(json.dumps(result, indent=2))
        return 0

    if args.cmd == "ledger-init":
        data = ledger_init(args.ledger, args.target, args.project)
        print(json.dumps({"ledger": str(args.ledger), "status": data["status"]}, indent=2))
        return 0

    if args.cmd == "ledger-update":
        summary = ledger_update(args.ledger, args.id, args.status, args.layer, args.evidence_id, args.oracle)
        print(json.dumps(summary, indent=2))
        return 0

    if args.cmd == "ledger-eval":
        ledger_data = json.loads(args.ledger.read_text(encoding="utf-8"))
        unk_data = json.loads(args.unknowns.read_text(encoding="utf-8")) if args.unknowns.is_file() else None
        summary = evaluate_ledger(ledger_data, unk_data)
        print(json.dumps(summary, indent=2))
        return 0 if summary["status"] == "ready" else 2

    if args.cmd == "unknown-record":
        entry = unknown_mutate(args.unknowns, args.id, args.summary, "open", args.evidence_id)
        print(json.dumps(entry, indent=2))
        return 0

    if args.cmd == "unknown-resolve":
        entry = unknown_mutate(args.unknowns, args.id, args.summary, "resolved", args.evidence_id)
        print(json.dumps(entry, indent=2))
        return 0

    if args.cmd == "verify-prose":
        files = sorted(args.target.glob("*.md")) if args.target.is_dir() else [args.target]
        all_errors: dict[str, list[str]] = {}
        for item in files:
            errs = check_prose_file(item, require_boundaries=args.require_boundaries)
            if errs:
                all_errors[str(item)] = errs
        if all_errors:
            print(json.dumps({"status": "FAIL", "errors": all_errors}, indent=2))
            return 1
        print(json.dumps({"status": "PASS", "checked_files": len(files)}, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
