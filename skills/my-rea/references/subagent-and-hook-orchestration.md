# Subagent lenses, handle cleanup, and safety gates

This manual captures the specialist roles, handle lifecycle rules, and device confirmation boundaries extracted from upstream `morluto/rea` plugin definitions (`agents/rea-*.md` and `hooks/rea-hooks.mjs`) so `$my-rea` enforces them consistently across every MCP client and CLI workflow.

## Four specialist analysis lenses

Delegate or rotate cleanly through four focused roles rather than overloading one context window:

1. **Binary analyst lens (`rea-binary-analyst`)**:
   - Scope: PE, ELF, Mach-O, Go, Rust, WASM, EVM, standalone Bun/Deno/PyInstaller containers, firmware/UEFI/ESP images, and crash dumps.
   - Required discipline: Check format headers and target layout via summary inspection first (`open_binary`, `inspect_artifact` with `detail: "summary"`, or `rea_workbench.py inspect`), track exact file offsets and virtual addresses, and pair static disassembly/decompilation with explicit architecture and image-base facts.
2. **Application and runtime analyst lens (`rea-app-analyst`)**:
   - Scope: Electron `app.asar` packages and fuses, JavaScript/TypeScript web bundles, Chrome/Electron runtime targets, HAR/SAZ/qlog network captures, SQLite databases, and managed `.NET`/NativeAOT binaries.
   - Required discipline: Run byte accounting on unpacked vs packed archives, preserve cookie/token minimization rules when summarizing traffic, inspect DOM/runtime/IPC state without assuming page exhaustion proves feature absence, and inspect `.NET` metadata boundaries before runtime assumptions.
3. **Android analyst lens (`rea-android-analyst`)**:
   - Scope: APKs, AABs, DEX bytecode, APK Signature Scheme v1/v2/v3/v3.1, Flutter AOT/Android packages, JNI native bridges, ADB device state, and Frida runtime instrumentation.
   - Required discipline: Inspect static container structure (`APK Sig Block 42`, native `.so` ABIs, manifest permissions, DEX classes) before device attachment, and request explicit user consent prior to installing, replacing, or pushing files onto a physical device or emulator.
4. **Read-only evidence auditor lens (`rea-evidence-auditor`)**:
   - Scope: Independent verification, cross-version diff review, static-vs-runtime reconciliation, and obligation closure.
   - Constraints: Strictly read-only. Must not author production edits or invent missing source parity; validates every claim against cited `evidence_id` records, checks open `residual_unknown_ids`, and rejects partial-coverage comparisons that claim behavior is unchanged.

## Mandatory handle lifecycle hygiene

Live debugging and binary inspection servers allocate persistent state across tool calls. Never leave handles dangling when a session finishes, fails, or rotates context:

- Pair every `open_binary` call with `close_binary` once extraction or symbol resolution completes (or keep an explicit single active target handle per investigation and release it at session close).
- Pair every `start_frida_session` with `close_frida_session` after collecting bounded runtime events.
- Pair every `start_gdb_session` with `close_gdb_session` on Linux/WSL targets.
- Pair every `start_rizin_debug_session` with `close_rizin_debug_session`.

If a session crashes or times out on the client side while a backend operation may still own handles, run `binary_session({"detail": "summary"})` or check `frida_session_status` / `gdb_session_status` / `rizin_debug_session_status` before retrying or closing cleanly.

## Pre-mutation device and host consent gates

Where plugin hooks (`hooks/rea-hooks.mjs`) are active, device-mutating calls trigger a warning or approval prompt. When invoking `$my-rea` through plain MCP, CLI, or other clients without hook enforcement, apply the same mandatory consent rules manually before running mutations:

1. **Android device writes**: Obtain explicit user approval naming target device serial, package name, or remote path before invoking `install_adb_package`, `uninstall_adb_package`, or `push_adb_file`.
2. **Host configuration edits**: Obtain explicit approval naming exact files and changes before running `rea setup --client <id> --yes` or enabling optional engines (for example `--install-hopper`).
3. **Live build-computer capture**: Confirm explicit consent (`record_build_consent`) and target scope before launching captured desktop/web AgentEnv workflows.
4. **No secret exfiltration**: Never commit or dump extracted API tokens, session cookies, private keys, or keystore secrets into git repositories or public outputs. Summarize credential findings by rule ID (`CRED-01..07`) and file/offset location.
