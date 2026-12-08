# Upstream origin, architecture, and provider compatibility

This skill extends Reverse Engineer Anything (REA) by `morluto` (`https://github.com/morluto/rea`, documentation at `https://rea.tools/`, MIT License `Copyright (c) 2026 morluto`). Baseline research for `my-rea` inspected `morluto/rea` at commit `8bd2768` alongside the `rea-agents@7.0.0` release exposing `274` MCP tools, `217` CLI commands, and `6` guided prompts.

## Core architectural invariants from upstream REA

1. **Contracts-first layering**: Upstream `src/` strictly separates `contracts/` -> `domain/` -> `providers/` -> `application/` -> `server/` and `cli/`. Evidence records obey strict schema shapes so offline parsers, live MCP servers, and auditors read the same structure.
2. **Content-addressed retained evidence (`ev_<sha256>`)**: Large inspections return compact summaries paired with deterministic SHA-256 identifiers (`evidence_id` / `parent_evidence_id`). Subsequent steps page or filter retained views (`{"kind": "retained-evidence", "evidence_id": "..."}`) rather than re-reading raw megabytes into model context.
3. **Container byte-accounting**: ZIP/APK inspection verifies central-directory byte spans before the central directory record, accounting for valid `APK Sig Block 42` structures and alignment padding while marking unexpected trailing or unclaimed byte ranges as incomplete (`unknown`). Electron ASAR inspection verifies header sizes, packed bounds, and optional unpacked companion SHA-256 digests cleanly.
4. **Partial coverage semantics**: When any scan skips files, truncates output, misses origins (`completeness.excluded`), or encounters an unsupported host engine, conclusions stay marked `unknown` rather than claiming absence of functionality or clean equivalence.

## Host compatibility and dual-engine fallback map

Use live `rea_rea` MCP tools first whenever connected, inspect live host provider status with `binary_session({"detail": "summary"})`, and fall back cleanly when running on restricted hosts or offline sandboxes:

- **Available built-in on Windows with Node (`rea-agents@7.0.0`)**: Artifact graph (`rea-artifact-graph`), `.NET`/NativeAOT static analysis (`rea-dotnet-static`), JavaScript/web bundles (`analyze_javascript_application`, `analyze_web_bundle`), Electron fuses (`inspect_electron_fuses`), release exposure auditing, PE/ELF/Mach-O structural readers, Go/Rust/IL2CPP/GGUF/`.pyc`/BEAM/WASM metadata/SQLite/HAR readers, ADB, Frida discovery, and verification ledger tools.
- **Externally configured engines (require separate binaries/servers)**: Ghidra (`GHIDRA_INSTALL_DIR`), IDA Pro MCP (`REA_IDA_MCP_CONFIG`), Kuna (`REA_KUNA_COMMAND`), JADX headless MCP (`REA_JADX_MCP_JAR`), JEB (`REA_JEB_MCP_URL`), and WABT (`REA_WABT_BIN_DIRECTORY`). Report `"provider_missing"` honestly instead of fabricating decompiled output.
- **Linux/macOS host-only engines (`unsupported_host` on Windows)**: Hopper, macOS `otool`/`codesign`/`xcrun`/`lldb`, Linux `pwntools`, `binwalk`/`unblob`, `wakaru`, `tshark`, `sigrok-cli`, `capture_process_scenario`, `inspect_evm_interface`, `start_gdb_session`, and `start_rizin_debug_session`.
- **Offline / Gemini Apps sandbox engine (`scripts/rea_workbench.py`)**: Pure Python 3.12+ standard-library fallback implementing byte-level triage for PE, ELF, Mach-O, ZIP/APK (including APK Signing Block v2/v3 markers), Electron ASAR, PyInstaller/Bun/Deno markers, CPython `.pyc`, WASM sections, GGUF headers, ESP32 `0xE9` firmware images, SQLite read-only schema checks, HAR endpoint grouping, static JS triage, canonical `ev_<sha256>` Evidence JSON emission, structural diffing, typed obligation ledgers, residual unknown tracking, and prose hygiene checks.
