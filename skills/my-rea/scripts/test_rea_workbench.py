#!/usr/bin/env python3
"""Unit tests for the My REA pure-Python offline reverse-engineering workbench."""

import importlib.util
import io
import json
import marshal
from pathlib import Path
import sqlite3
import struct
import sys
import tempfile
import unittest
import zipfile


SCRIPT_PATH = Path(__file__).resolve().parent / "rea_workbench.py"
SKILL_ROOT = SCRIPT_PATH.parent.parent


def load_module():
    """Import rea_workbench without relying on cwd sys.path side effects."""
    spec = importlib.util.spec_from_file_location("rea_workbench", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


rw = load_module()


def build_synthetic_pe64() -> bytes:
    """Construct a minimal valid PE32+ executable with CLR marker, .rdata export/import, and overlay."""
    buf = bytearray(0x600)
    buf[0:2] = b"MZ"
    struct.pack_into("<I", buf, 0x3C, 0x80)
    buf[0x80:0x84] = b"PE\x00\x00"
    # COFF: x86_64 (0x8664), 2 sections, OptionalHeaderSize=0xF0
    struct.pack_into("<HHIIIHH", buf, 0x84, 0x8664, 2, 1700000000, 0, 0, 0xF0, 0x22)
    opt = 0x98
    struct.pack_into("<H", buf, opt, 0x020B)  # PE32+
    struct.pack_into("<I", buf, opt + 16, 0x1000)  # AddressOfEntryPoint
    struct.pack_into("<I", buf, opt + 108, 16)  # NumberOfRvaAndSizes
    dd = opt + 112
    struct.pack_into("<II", buf, dd + 0 * 8, 0x2080, 40)  # Export RVA=0x2080
    struct.pack_into("<II", buf, dd + 1 * 8, 0x2000, 40)  # Import RVA=0x2000
    struct.pack_into("<II", buf, dd + 14 * 8, 0x2100, 72)  # CLR/.NET header

    sec = opt + 0xF0
    # Section 0: .text VA=0x1000 RawOffset=0x200 RawSize=0x200
    buf[sec : sec + 5] = b".text"
    struct.pack_into("<IIII", buf, sec + 8, 0x200, 0x1000, 0x200, 0x200)
    # Section 1: .rdata VA=0x2000 RawOffset=0x400 RawSize=0x200
    buf[sec + 40 : sec + 46] = b".rdata"
    struct.pack_into("<IIII", buf, sec + 48, 0x200, 0x2000, 0x200, 0x400)

    # Import descriptor at 0x400 (RVA 0x2000): NameRVA = 0x2040 -> "KERNEL32.dll"
    struct.pack_into("<IIIII", buf, 0x400, 0, 0, 0, 0x2040, 1)
    buf[0x440 : 0x440 + 13] = b"KERNEL32.dll\x00"

    # Export directory at 0x480 (RVA 0x2080): 1 named export "InitEngine"
    struct.pack_into("<I", buf, 0x480 + 24, 1)
    struct.pack_into("<I", buf, 0x480 + 32, 0x20C0)  # AddressOfNames RVA
    struct.pack_into("<I", buf, 0x4C0, 0x20D0)
    buf[0x4D0 : 0x4D0 + 11] = b"InitEngine\x00"

    buf.extend(b"OVERLAY_DATA_TAG")
    return bytes(buf)


def build_synthetic_elf64() -> bytes:
    """Construct a minimal ELF64 LE ET_DYN shared object with .dynamic DT_NEEDED."""
    buf = bytearray(0x400)
    buf[0:4] = b"\x7fELF"
    buf[4] = 2  # ELF64
    buf[5] = 1  # LE
    buf[6] = 1
    struct.pack_into("<HH", buf, 16, 3, 62)  # ET_DYN, x86_64
    shoff = 0x100
    struct.pack_into("<QQQ", buf, 24, 0x1000, 64, shoff)
    struct.pack_into("<HHHH", buf, 56, 0, 64, 4, 1)  # 4 sections, shstrndx=1

    # .shstrtab payload at 0x200, .dynstr at 0x280, .dynamic at 0x300
    buf[0x200 : 0x200 + 30] = b"\x00.shstrtab\x00.dynstr\x00.dynamic\x00"
    buf[0x280 : 0x280 + 16] = b"\x00libcrypto.so.3\x00"
    # DT_NEEDED (tag=1, val=1), DT_NULL (tag=0, val=0)
    struct.pack_into("<qQ", buf, 0x300, 1, 1)
    struct.pack_into("<qQ", buf, 0x310, 0, 0)

    def set_shdr(idx: int, name_off: int, sh_type: int, offset: int, size: int, link: int = 0) -> None:
        pos = shoff + idx * 64
        struct.pack_into("<IIQQQQII", buf, pos, name_off, sh_type, 0, 0, offset, size, link, 0)

    set_shdr(1, 1, 3, 0x200, 30)  # .shstrtab
    set_shdr(2, 11, 3, 0x280, 16)  # .dynstr
    set_shdr(3, 19, 6, 0x300, 32, link=2)  # SHT_DYNAMIC -> .dynstr
    return bytes(buf)


def build_synthetic_apk_with_sigblock(tmp_dir: Path, name: str = "sample.apk") -> Path:
    """Build a valid APK/ZIP containing an APK Signing Block 42 v2+v3 before EOCD."""
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, "w") as zf:
        zf.writestr("AndroidManifest.xml", b"<manifest/>")
        zf.writestr("classes.dex", b"dex\n035\x00")
        zf.writestr("lib/arm64-v8a/libnative.so", b"\x7fELF")
    raw = mem.getvalue()
    eocd = raw.rfind(b"PK\x05\x06")
    cd_size, cd_offset = struct.unpack_from("<II", raw, eocd + 12)

    # Build APK Sig Block 42: pair v2 (0x7109871a), pair v3 (0xf05368c0)
    pairs = bytearray()
    for scheme_id in (0x7109871A, 0xF05368C0):
        pairs.extend(struct.pack("<QI", 8, scheme_id) + b"\x01\x02\x03\x04")
    # block_size = len(pairs) + 8 (second uint64 size) + 16 (magic)
    block_size = len(pairs) + 24
    sig_block = struct.pack("<Q", block_size) + pairs + struct.pack("<Q", block_size) + b"APK Sig Block 42"

    new_cd_offset = cd_offset + len(sig_block)
    new_eocd = bytearray(raw[eocd:])
    struct.pack_into("<I", new_eocd, 16, new_cd_offset)

    out_path = tmp_dir / name
    out_path.write_bytes(raw[:cd_offset] + sig_block + raw[cd_offset:eocd] + new_eocd)
    return out_path


def build_synthetic_asar(tmp_dir: Path) -> Path:
    """Build a synthetic app.asar alongside a mismatched .unpacked file."""
    unpacked_file = tmp_dir / "app.asar.unpacked" / "addon.node"
    unpacked_file.parent.mkdir(parents=True, exist_ok=True)
    unpacked_file.write_bytes(b"actual-binary-bytes")

    payload_js = b"console.log('main');"
    header_obj = {
        "files": {
            "main.js": {"size": len(payload_js), "offset": "0"},
            "addon.node": {
                "size": 19,
                "unpacked": True,
                "integrity": {"algorithm": "SHA256", "hash": "0" * 64},
            },
        }
    }
    json_bytes = json.dumps(header_obj, separators=(",", ":")).encode("utf-8")
    pad = (4 - (len(json_bytes) % 4)) % 4
    header_size = 8 + len(json_bytes) + pad
    pickle = struct.pack("<IIII", 4, header_size, 4 + len(json_bytes), len(json_bytes))
    asar_bytes = pickle + json_bytes + (b"\x00" * pad) + payload_js
    asar_path = tmp_dir / "app.asar"
    asar_path.write_bytes(asar_bytes)
    return asar_path


class ReaWorkbenchTests(unittest.TestCase):
    def test_pe_inspect_imports_exports_clr_and_overlay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pe_path = Path(tmp) / "sample.exe"
            pe_path.write_bytes(build_synthetic_pe64())
            ev = rw.run_inspect(pe_path, detail="complete")
            self.assertTrue(ev["evidence_id"].startswith("ev_"))
            pe = ev["observations"]["pe"]
            self.assertEqual(pe["machine"], "x86_64")
            self.assertEqual(pe["pe_class"], "PE32+")
            self.assertTrue(pe["is_dotnet_cli"])
            self.assertIn("KERNEL32.dll", pe["import_dlls"])
            self.assertIn("InitEngine", pe["export_names"])
            self.assertIsNotNone(pe["overlay"])

    def test_elf64_and_macho_fat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            elf_path = Path(tmp) / "libmod.so"
            elf_path.write_bytes(build_synthetic_elf64())
            ev_elf = rw.run_inspect(elf_path)
            self.assertEqual(ev_elf["observations"]["elf"]["elf_class"], "ELF64")
            self.assertEqual(ev_elf["observations"]["elf"]["dt_needed"], ["libcrypto.so.3"])

            fat_path = Path(tmp) / "universal"
            fat = struct.pack(">II", 0xCAFEBABE, 1) + struct.pack(">IIIII", 0x0100000C, 0, 0x1000, 0x200, 14)
            fat_path.write_bytes(fat)
            ev_macho = rw.run_inspect(fat_path)
            self.assertEqual(ev_macho["observations"]["macho"]["kind"], "fat-universal")
            self.assertEqual(ev_macho["observations"]["macho"]["slice_count"], 1)

    def test_apk_signing_block_and_unclaimed_prefix_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            apk = build_synthetic_apk_with_sigblock(Path(tmp))
            ev = rw.run_inspect(apk, detail="complete")
            arch = ev["observations"]["archive"]
            self.assertEqual(arch["container_subtype"], "apk")
            self.assertEqual(arch["apk_signing_block"]["schemes"], ["v2", "v3"])
            self.assertEqual(arch["android"]["native_abis"], ["arm64-v8a"])
            self.assertEqual(ev["coverage"]["status"], "complete")

            prefixed = Path(tmp) / "prefixed.zip"
            prefixed.write_bytes(b"SFX_PREFIX" + apk.read_bytes())
            ev_pre = rw.run_inspect(prefixed)
            self.assertEqual(ev_pre["coverage"]["status"], "unknown")

    def test_asar_unpacked_contradiction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            asar_path = build_synthetic_asar(Path(tmp))
            ev = rw.run_inspect(asar_path, detail="complete")
            self.assertEqual(ev["coverage"]["status"], "unknown")
            mismatches = ev["observations"]["asar"]["unpacked_mismatches"]
            self.assertEqual(len(mismatches), 1)
            self.assertEqual(mismatches[0]["path"], "addon.node")

    def test_pyc_wasm_gguf_and_esp32(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            code = compile("def compute_threshold(): return 128.0", "<synth>", "exec")
            pyc_path = p / "mod.pyc"
            pyc_path.write_bytes(struct.pack("<H2sIII", 3571, b"\r\n", 0, 1700000000, 32) + marshal.dumps(code))
            ev_pyc = rw.run_inspect(pyc_path)
            self.assertIn("compute_threshold", ev_pyc["observations"]["pyc"]["code_object_names"])
            self.assertIn("128.0", ev_pyc["observations"]["pyc"]["constant_previews"])

            # WASM export section: 1 export "add" (func index 0)
            exp_payload = b"\x01\x03add\x00\x00"
            wasm_bytes = b"\x00asm\x01\x00\x00\x00" + bytes([7, len(exp_payload)]) + exp_payload
            wasm_path = p / "kern.wasm"
            wasm_path.write_bytes(wasm_bytes)
            ev_wasm = rw.run_inspect(wasm_path)
            self.assertEqual(ev_wasm["observations"]["wasm"]["exports"][0]["name"], "add")

            gguf_path = p / "tiny.gguf"
            gguf_path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 12, 4))
            ev_gguf = rw.run_inspect(gguf_path)
            self.assertEqual(ev_gguf["observations"]["gguf"]["declared_tensor_count"], 12)

            esp_hdr = bytearray(24)
            esp_hdr[0] = 0xE9
            esp_hdr[1] = 1
            struct.pack_into("<I", esp_hdr, 4, 0x40080000)
            struct.pack_into("<H", esp_hdr, 12, 0)
            seg_hdr = struct.pack("<II", 0x3F400020, 256)
            app_desc = bytearray(256)
            struct.pack_into("<I", app_desc, 0, 0xABCD5432)
            app_desc[16:22] = b"1.2.3\x00"
            app_desc[48:58] = b"sensor-fw\x00"
            esp_path = p / "firmware.bin"
            esp_path.write_bytes(bytes(esp_hdr) + seg_hdr + bytes(app_desc))
            ev_esp = rw.run_inspect(esp_path)
            self.assertEqual(ev_esp["observations"]["esp32"]["app_descriptor"]["project_name"], "sensor-fw")

    def test_sqlite_har_js_and_compare(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            db_path = p / "state.sqlite"
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
            conn.execute("INSERT INTO items (name) VALUES ('alpha'), ('beta')")
            conn.commit()
            conn.close()
            ev_sql = rw.run_inspect(db_path)
            self.assertEqual(ev_sql["observations"]["sqlite"]["tables"][0]["row_count"], 2)

            har_path = p / "trace.har"
            har_doc = {
                "log": {
                    "entries": [
                        {
                            "request": {
                                "method": "POST",
                                "url": "https://localhost:8443/v1/login",
                                "headers": [{"name": "Authorization", "value": "Bearer SECRET"}],
                            },
                            "response": {"status": 200},
                        }
                    ]
                }
            }
            har_path.write_text(json.dumps(har_doc), encoding="utf-8")
            ev_har = rw.run_inspect(har_path)
            self.assertEqual(ev_har["observations"]["har"]["origins"], ["https://localhost:8443"])
            self.assertNotIn("Bearer SECRET", json.dumps(ev_har))

            js_path = p / "bundle.js"
            fake_tok = "ghp_" + "A1B2C3D4E5F6G7H8I9J0K1L2"
            js_path.write_text(
                f"ipcRenderer.invoke('open-vault'); fetch('https://127.0.0.1:9000/api/v2/items'); const k='{fake_tok}';",
                encoding="utf-8",
            )
            ev_js = rw.run_inspect(js_path)
            js_obs = ev_js["observations"]["javascript"]
            self.assertIn("open-vault", js_obs["electron_ipc_channels"])
            self.assertIn("https://127.0.0.1:9000/api/v2/items", js_obs["origins_and_urls"])
            self.assertEqual(js_obs["credential_markers"][0]["rule_id"], "CRED-01")
            self.assertNotIn(fake_tok, json.dumps(ev_js))

            db2 = p / "state2.sqlite"
            conn2 = sqlite3.connect(db2)
            conn2.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
            conn2.execute("INSERT INTO items (name) VALUES ('alpha'), ('beta'), ('gamma')")
            conn2.commit()
            conn2.close()
            cmp_res = rw.run_compare(db_path, db2)
            self.assertEqual(cmp_res["observations"]["changed_members"], ["items"])

    def test_malformed_inputs_and_ledger_state_machine(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            broken = p / "broken.exe"
            broken.write_bytes(b"MZ" + b"\x00" * 0x3A + struct.pack("<I", 0x9000))
            ev_broken = rw.run_inspect(broken)
            self.assertEqual(ev_broken["coverage"]["status"], "unknown")

            ledger_path = p / ".rea" / "obligations.json"
            unk_path = p / ".rea" / "unknowns.json"
            rw.ledger_init(ledger_path, broken, "demo-proj")
            res1 = rw.ledger_update(
                ledger_path,
                "obl-entry-bootstrap",
                "verified",
                layer="cli",
                evidence_id=ev_broken["evidence_id"],
                oracle_note="behavioral check passed",
            )
            self.assertEqual(res1["status"], "ready")

            rw.unknown_mutate(unk_path, "unk-1", "Unchecked fallback branch", "open")
            data = json.loads(ledger_path.read_text(encoding="utf-8"))
            data["obligations"][0]["residual_unknown_ids"] = ["unk-1"]
            unk_doc = json.loads(unk_path.read_text(encoding="utf-8"))
            self.assertEqual(rw.evaluate_ledger(data, unk_doc)["status"], "open")

            rw.unknown_mutate(unk_path, "unk-1", "Verified via test input", "resolved")
            unk_doc = json.loads(unk_path.read_text(encoding="utf-8"))
            self.assertEqual(rw.evaluate_ledger(data, unk_doc)["status"], "ready")

    def test_skill_markdown_passes_verify_prose(self) -> None:
        files = [SKILL_ROOT / "SKILL.md", SKILL_ROOT / "THIRD-PARTY-NOTICES.md"] + sorted(
            (SKILL_ROOT / "references").glob("*.md")
        )
        for md in files:
            errors = rw.check_prose_file(md, require_boundaries=False)
            self.assertEqual(errors, [], f"Prose errors in {md.name}: {errors}")

    def test_cli_end_to_end_dispatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            target = p / "kern.wasm"
            target.write_bytes(b"\x00asm\x01\x00\x00\x00\x01\x04\x01`\x00\x00")
            out_ev = p / "ev.json"
            ledger = p / ".rea" / "obligations.json"
            buf = io.StringIO()
            old_stdout = sys.stdout
            sys.stdout = buf
            try:
                self.assertEqual(rw.main(["inspect", str(target), "--json", "--out-evidence", str(out_ev)]), 0)
                self.assertTrue(out_ev.is_file())
                ev_id = json.loads(out_ev.read_text(encoding="utf-8"))["evidence_id"]
                self.assertEqual(rw.main(["ledger-init", "--ledger", str(ledger), "--target", str(target)]), 0)
                self.assertEqual(
                    rw.main(
                        [
                            "ledger-update",
                            "--ledger",
                            str(ledger),
                            "--id",
                            "obl-entry-bootstrap",
                            "--status",
                            "verified",
                            "--evidence-id",
                            ev_id,
                            "--oracle",
                            "type section verified",
                        ]
                    ),
                    0,
                )
                self.assertEqual(rw.main(["ledger-eval", "--ledger", str(ledger)]), 0)
                report = p / "report.md"
                report.write_text("# Report\n\n## Verified\nOK\n\n## Unverified\nNone\n\n## Unknown\nNone\n", encoding="utf-8")
                self.assertEqual(rw.main(["verify-prose", str(report), "--require-boundaries"]), 0)
                self.assertEqual(rw.main(["compare", str(out_ev), str(out_ev), "--json"]), 0)
            finally:
                sys.stdout = old_stdout


if __name__ == "__main__":
    unittest.main(verbosity=2)
