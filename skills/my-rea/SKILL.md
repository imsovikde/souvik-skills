---
name: my-rea
description: "Second Brain-infused reverse-engineering workflow for native binaries, Electron ASAR bundles, JavaScript web apps, Android APKs, firmware images, bytecode, and traffic captures. Runs live REA MCP or CLI tooling alongside an offline Python evidence workbench, typed obligation ledgers, multi-lens specialist briefs, and closed-loop behavioral verification."
---

# My REA

Second Brain-infused reverse-engineering skill built on Reverse Engineer Anything (REA, upstream `morluto/rea` release `7.0.0`, exposing `274` MCP tools, `217` CLI commands, and `6` guided prompts) paired with a pure-Python offline workbench, typed reconstruction obligation ledgers, multi-lens specialist workflows, and zero-sycophancy iterative verification.

Use `$my-rea` when a claim depends on a shipped binary or package, decompilation, requested runtime evidence, or comparison with behavior not established by available source. For ordinary analysis of a complete source repository, use normal repository search and file-reading tools instead of running REA readiness or provider commands.

## Operating rules

1. **Anti-guessing target boundary**: If the user says only `"my app"`, `"the latest build"`, or names no unambiguous path or package, ask which target they mean before probing disk artifacts. Paths in saved reports or unrelated fixtures never select the user's target. Resolve a human-readable app name to one verified artifact; ask when matches remain ambiguous.
2. **Epistemic separation**: Every finding separates direct observations (offsets, digests, symbol names, instructions, logs), inferences (labeled with confidence and competing explanations), and residual unknowns. Page exhaustion (`coverage.next_offset`) or missing origins (`completeness.excluded`) never proves absence. Static analysis never proves runtime behavior.
3. **Consent before mutation**: Ask explicit user approval naming target device or path before mutating Android devices (`install_adb_package`, `uninstall_adb_package`, `push_adb_file`), modifying host setup (`rea setup --client <id> --yes`), or launching build-computer sessions.
4. **Zero-leak and prose contract**: Never commit secrets, tokens, or home directory paths; summarize credential hits by rule ID and byte/line offset only. Lint finished prose deliverables through `verify-prose` (`Verified` / `Unverified` / `Unknown` boundaries required, zero em/en dashes, zero curly quotes, zero banned filler vocabulary).

## 7-Phase goal-infused execution flow

### Phase 0: Second Brain recall gate and intent resolution

Run persistent memory lookup in parallel before inspecting binaries or planning edits:

1. Call `get_prompt_capsule(kind="core")`, `list_recent(n=5)`, and `list_projects()` to resolve the active project slug.
2. Call `recall(query, project=<slug>, topK=8)` with concrete target names, package IDs, or subsystem terms.
3. Call `recall(query, tag="failure", hops=1)` for the binary format, runtime, or reconstruction layer you are about to examine so prior failure modes surface early.
4. Call `brief(project=<slug>)` to surface open commitments, due items, and stale claims.
5. Enforce the truncation guard: whenever any `recall` or `list_recent` hit sets `truncated: true` or stops mid-snippet, call `get(id)` before quoting or acting on it. Treat recalled entries as dated claims and verify digests against current files on disk.
6. **Offline fallback**: If Second Brain MCP is absent (such as inside Gemini Apps web sessions) or returns an auth/access redirect (including HTTP `302` to a login portal), state that gap once plainly and fall back to `.rea/memories.md` or `.ralph/memories.md`.
7. **Silent dictation repair**: Repair spoken typos and fragmented tool names silently using verified repo paths and Second Brain glossary terms without guessing vague artifact targets.

See [references/second-brain-and-goal-loop.md](references/second-brain-and-goal-loop.md).

### Phase 1: Environment routing and connection recovery

Probe and select the execution engine that fits the host instead of assuming missing providers work:

1. **MCP mode**: When `rea_rea` or `rea` MCP tools are already connected and not stale, inspect `binary_session({"detail": "summary"})` only when host readiness or provider selection is uncertain, and proceed directly to the target using advertised tool schemas.
2. **CLI fallback**: When MCP tools are absent on a local workstation with Node installed, use the installed `rea` CLI or run `npx -y rea-agents@latest` from a trusted directory outside the target project with absolute paths:
   ```bash
   npx -y rea-agents@latest analyze-javascript-application /absolute/path/to/app --json
   ```
   No MCP registration or native engine is required for JS, ASAR, archive, or format-reader commands; read the returned Evidence JSON with the same care as an MCP result. Native decompilation CLI tasks still depend on their selected external engine.
3. **Offline pure-Python workbench (Gemini Apps and restricted hosts)**: Whenever MCP and Node CLI are unavailable or an unconfigured/OS-locked engine blocks a basic structural check, run the bundled zero-dependency Python 3.12+ workbench:
   ```bash
   python scripts/rea_workbench.py inspect path/to/artifact --detail summary --json
   ```
   State host provider boundaries honestly upfront (`provider_missing` for unconfigured Ghidra/IDA/Kuna/JADX/JEB/WABT, `unsupported_host` on Windows for Hopper/macOS/Linux-only pwntools/binwalk/unblob/gdb/tshark).
4. **Connect and recovery discipline**: Installing a skill adds instructions only (unlike marketplace plugin bundles). Do not run diagnostics or `rea setup` before every run. If tools fail or time out, read [references/connection-and-recovery.md](references/connection-and-recovery.md) before retrying or repairing. Choose plugin vs setup-owned recovery carefully; a plugin-only doctor result of `missing` does not call for `rea setup`. For unsupported clients, use manual stdio registration with an existing installation's absolute runtime and entry script, or continue via CLI. Update global installs via `rea update`, or run `npx rea-agents@latest setup` from outside the project only after showing the setup plan and getting user approval.

### Phase 2: Target routing and summary-first slicing

Route from the exact artifact type supplied first. Call `open_binary` for active-target native or archive workflows; pass explicit paths directly to target-free tools. Request `"detail": "summary"` first and inspect retained `parent_evidence_id` records via `inspect_analysis_view` or `{"kind": "retained-evidence", "evidence_id": "..."}` to stay within budget.

- **ASAR or extracted JavaScript/Electron tree**: Run `analyze_javascript_application`. To extract specific files inside `app.asar`, run `open_binary`, call `inspect_artifact` with `detail: "summary"`, then analyze chosen paths with `source_paths`. To keep digest mismatch evidence from re-signed `.unpacked` companions, pass `integrity_policy: "record-and-continue"` starting with `inspect_artifact`. Offline fallback: `python scripts/rea_workbench.py inspect app.asar --json`. See [references/javascript-applications.md](references/javascript-applications.md).
- **Archive/package inventory (ZIP, APK, IPA, MSIX, AppX, DMG, PyInstaller)**: Call `open_binary`, then `inspect_artifact` (or offline `rea_workbench.py inspect` for ZIP/APK/PyInstaller `MEI` footer inventory and byte accounting). A PyInstaller CArchive is the application layer; the bootloader is only the native prefix.
- **Bun `--compile` and Deno `deno compile` executables**: Call `open_binary`, then `inspect_artifact`. Bun's module graph and Deno's embedded virtual filesystem hold the application layer; environment/CA values retain counts and byte lengths, npm snapshots are measured without decoding, and binaries are never executed. Offline workbench checks Bun/Deno embedded markers safely.
- **Apple bundle resources (`.plist`, Interface Builder, asset catalogs, keyed archives)**: Call `open_bundle_resources`, then the resource decoder; use `open_binary` separately for Mach-O code.
- **Android APK code, classes, methods, or references**: Call `inspect_android_package` and focused Android tools; use the archive route above for raw ZIP member accounting and `inspect_apk_signature` (or offline `rea_workbench.py inspect`) for `APK Sig Block 42` v1/v2/v3/v3.1 schemes. Signatures report identity and byte integrity rather than trust verdicts. See [references/android-applications.md](references/android-applications.md).
- **Managed PE/CLI assembly (`.NET` / WPF / Protobuf)**: Call `inspect_managed_artifact`. Assemblies embedding manifest resources also use `inspect_artifact` as `dotnet-assembly` to extract `.g.resources` and decode `.baml` views via `inspect_baml`, `recover_protobuf_descriptors` for `.proto` sets, and `inventory_managed_features` for enum constants and GUIDs with CIL sites. `.NET` `.resources` objects are listed by type and never deserialized.
- **Firmware (UEFI, ESP32/ESP8266, Linux images)**: Use `inspect_artifact` for UEFI volumes/NVAR stores and ESP32/ESP8266 `0xE9` images (offline workbench decodes ESP32 segment headers/entry points too), and `inspect_firmware_regions` / `extract_firmware` into an explicit new directory when Binwalk/Unblob are configured on Linux.
- **.NET NativeAOT PE/ELF**: Open natively with Ghidra and follow the NativeAOT metadata notes in [references/native-and-artifacts.md](references/native-and-artifacts.md).
- **Native execution, Frida/debugger traces, browsers, and captures**: Follow [references/runtime-observation.md](references/runtime-observation.md). Use `list_browser_targets`, `list_electron_targets` (check `inspect_electron_fuses` before `--inspect`), `capture_browser_scenario`, `inspect_web_network_capture` (`format: "saz"` for Fiddler captures; for SPA passive traffic, discover API origins first and pass both page and API origins in `allowed_origins` since the list replaces default scope, then read `completeness.excluded` before calling any endpoint absent), `audit_release_exposure`, `inspect_packet_fields`/`inspect_packet_capture`/`inspect_pcap_capture`, and `inspect_signal_decoders`/`decode_signal_recording`.
- **Target-free specialized readers**: Use `inspect_wasm_artifact` (`REA_WABT_BIN_DIRECTORY`; offline workbench reads WASM binary sections), `inspect_evm_interface`, `inspect_go_binary`, `inspect_rust_binary`, `inspect_uniffi_library`, `inspect_gpu_code_objects`, `inspect_model_artifact` (offline workbench parses GGUF metadata), `inspect_il2cpp_metadata`, `inspect_maven_gradle_metadata`, `inspect_pe_certificates` / `inspect_pe_imports` / `inspect_pe_load_config` / `inspect_pe_resources` / `inspect_native_exports` (offline workbench reads PE COFF, sections, imports, exports, `.NET` CLI flag, cert dir, overlays), `inspect_windows_shortcut`, `inspect_binary_hardening` / `inspect_signature`, `inspect_elf_notes` / `inspect_elf_debug_link` / `inspect_elf_dependencies` / `inspect_elf_unwind_ranges` / `inspect_dwarf_units` / `inspect_native_initializers`, `inspect_apple_ips`, `inspect_kernel_module` / `inspect_kernel_build_config`, `inspect_deb_package`, `inspect_python_pyc` (offline workbench reads header + safe `co_*` summary), `inspect_erlang_beam`, `inspect_nuget_nupkg`, `inspect_vsix_package`, `inspect_yara_matches`, `inspect_sqlite_database` (offline workbench opens `?mode=ro`), `inspect_oci_image_layout`, `inspect_binary_layout`, and `inspect_recorded_crash`.
- **Native disassembly/decompilation providers (`open_binary`)**: Handle `ambiguous` candidate selection by passing explicit `provider_id`. For IDA MCP (`provider_id: "ida"`), pass the original binary or existing `.idb`/`.i64` (hexrays profile analyzes a private copy); reject removed `"legacy"` 1.4 protocol in favor of modern attached/headless profiles and check session availability since IDA omits `binary_overview` and modern direct callers. For Kuna (`provider_id: "kuna"`), remember `raw_result.source` points to cached `.c`/`.asm` spans. For editable Ghidra across sessions or 330s startup timeouts, check [references/native-and-artifacts.md](references/native-and-artifacts.md).
- **AgentEnv environments and desktop build computers**: Read [references/environments.md](references/environments.md) and [references/desktop-build.md](references/desktop-build.md).
- **Unrecognized format recovery (`file_format_rejected`)**: Inspect `details.file_bytes` / `details.leading_bytes`, run `inspect_byte_entropy` (or `rea_workbench.py inspect`), apply YARA rules if supplied, compare multiple samples statically without running untrusted binaries, cite exact SHA-256 and file offsets, and keep guesses labeled inferred.
- **Oversized output recovery (`resource_constraint` or host truncation)**: Never parse truncated previews or repeat identical producer calls. Use `inspect_analysis_view` against `normalized_result.parent_evidence_id`, filter `get_evidence_bundle` (`detail: "summary"`), or call `export_evidence_bundle` and analyze locally with `rea inspect-evidence-bundle`.

### Phase 3: Typed obligation ledger and specialist lenses

When investigating multi-layer targets or building a reconstruction, maintain `.rea/obligations.json`:

```bash
python scripts/rea_workbench.py ledger-init --target path/to/target --project <slug>
```

1. Partition work across explicit `applicationLayers` (`cli`, `protocol`, `electron`, `persistence`, `process`, `runtime`, `packaging`, `native-abi`, `application`, `other`) with exact statuses (`unowned`, `characterized`, `implemented`, `verified`, `contradicted`, `blocked`, `out-of-scope`, `unknown`).
2. Route analysis through the matching specialist lens in [references/subagent-and-hook-orchestration.md](references/subagent-and-hook-orchestration.md): Binary (`rea-binary-analyst`), Application (`rea-app-analyst`), Android (`rea-android-analyst`), and independent read-only verification (`rea-evidence-auditor`).
3. Record unresolved gaps explicitly with `record_unknown` (MCP) or `python scripts/rea_workbench.py unknown-record` rather than burying gaps in prose.

### Phase 4: Goal verification loop and dual-oracle checks

Do not halt after surface string matches or structural similarity alone:

1. Require three oracle dimensions on non-trivial claims or code reconstructions (see [references/evidence-workflows.md](references/evidence-workflows.md) and [references/second-brain-and-goal-loop.md](references/second-brain-and-goal-loop.md)):
   - Structural oracle (offsets, imports/exports, CFG or AST structure)
   - Literal data oracle (exact magic numbers, masks, tables, and float constants checked against `.rdata`/rodata so mismatches like `0.0` vs `128.0` never slip past relocation checks)
   - Behavioral oracle (differential comparison across golden inputs or runtime observation where host-supported)
2. Compare versions or baseline-vs-target outputs deterministically:
   ```bash
   python scripts/rea_workbench.py compare left_evidence.json right_evidence.json --json
   ```
   When either artifact has partial coverage, retain `unknown` deltas instead of reporting unchanged behavior.
3. Evaluate completion strictly:
   ```bash
   python scripts/rea_workbench.py ledger-eval --ledger .rea/obligations.json --unknowns .rea/unknowns.json
   ```
   Completion is permitted ONLY when ledger status reaches `"ready"` (`required_open == 0`, zero unresolved contradictions, zero missing oracle bindings, zero open blocker unknowns).

### Phase 5: Handle cleanup, bundle persistence, and prose lint

1. Close every live handle opened during the session: `close_binary`, `close_frida_session`, `close_gdb_session`, `close_rizin_debug_session`.
2. When persistent state must survive process boundaries, save a portable bundle via `reset_investigation` with `save_path` (or `export_evidence_bundle`) and restore later via `import_evidence_bundle`. Remember retention is bounded and never automatic.
3. Before returning a report, audit it with:
   ```bash
   python scripts/rea_workbench.py verify-prose report.md --require-boundaries
   ```

### Phase 6: Second Brain write gate and three-boundary closing report

1. Query Second Brain via `recall` before writing so existing threads receive `append` or `update` instead of duplicate `remember` notes.
2. Persist one structured session handoff tagged `handoff`, `session`, and `<project-slug>` containing target SHA-256, Evidence IDs (`ev_<sha256>`), key offsets/symbols, failed probes, ledger state, and next probe, linked via `part_of_project`, `caused_by`, `drawn_from`, or `follows`. Mirror concise notes to `.rea/memories.md`.
3. Close every report with plain findings tied directly to Evidence IDs, offsets, and command outputs across three mandatory sections: **Verified**, **Unverified**, and **Unknown**.

## Reference library

Consult only the manual matching the active task:

- Native binaries, PE/ELF/Mach-O, firmware, `.pyc`, WASM, containers, and extraction: [references/native-and-artifacts.md](references/native-and-artifacts.md)
- Electron ASARs, extracted JavaScript, feature tracing, and version diffs: [references/javascript-applications.md](references/javascript-applications.md)
- Android APK declarations, DEX classes, methods, and static references: [references/android-applications.md](references/android-applications.md)
- Native instrumentation, Frida/GDB, browser/Electron observation, and static/runtime reconciliation: [references/runtime-observation.md](references/runtime-observation.md)
- Evidence paging, differential comparisons, residual unknowns, and reconstruction verification: [references/evidence-workflows.md](references/evidence-workflows.md)
- Second Brain protocol, offline fallback, dictation repair, and goal verification loops: [references/second-brain-and-goal-loop.md](references/second-brain-and-goal-loop.md)
- Specialist subagent roles, handle lifecycle rules, and pre-mutation consent gates: [references/subagent-and-hook-orchestration.md](references/subagent-and-hook-orchestration.md)
- Upstream `morluto/rea` origin, architecture, and host/offline capability map: [references/upstream-origin-and-architecture.md](references/upstream-origin-and-architecture.md)
- Connection diagnostics, deadline separation, plugin vs setup recovery: [references/connection-and-recovery.md](references/connection-and-recovery.md)
- Web AgentEnv bundles from live apps or HAR captures: [references/environments.md](references/environments.md)
- Desktop application AgentEnv builds and witness flows: [references/desktop-build.md](references/desktop-build.md)
