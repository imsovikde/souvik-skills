# Third-party notices

The `my-rea` skill builds on upstream patterns, schemas, and reference manuals published by `morluto` under the MIT License in Reverse Engineer Anything (REA), https://github.com/morluto/rea and https://rea.tools/.

REA-authored material retains `Copyright (c) 2026 morluto` under MIT terms. Third-party engines, libraries, and proprietary analysis software retain their own copyright, license, attribution, and notice requirements. Neither MIT license grants rights to proprietary analysis products, license keys, or activation entitlements.

## Derived material and reference upstream components

- **REA Reference Guides and Obligation Schemas**: Derived from `morluto/rea` (`8bd2768`), `.agents/skills/reverse-engineer-anything/`, `src/domain/reconstructionObligationCategories.ts`, `src/domain/reconstructionObligationLedgerIntegrity.ts`, `src/domain/reconstructionUnknowns.ts`, `src/domain/apkSignature/apkSigningBlock.ts`, `src/domain/firmware/espImageStructures.ts`, and `src/domain/python/pythonPyc.ts`.
- **pefile ordinal names reference**: Upstream REA references ordinal mappings derived from `pefile 2024.8.26`, Copyright 2004-2024 Ero Carrera (MIT).
- **UF2 family identifiers**: Upstream REA references UF2 family IDs derived from `microsoft/uf2`, Copyright Microsoft Corporation (MIT).
- **WPF BAML known types and NativeAOT metadata**: Upstream REA references `dotnet/wpf` and `dotnet/runtime` (.NET Foundation, MIT) alongside Washi1337 `ghidra-nativeaot` (MIT).
- **UEFI x86 BCJ decoder attribution**: Upstream REA notes adaptation of Igor Pavlov's public-domain `Bra86.c` as used in EDK II.

## Separately obtained external tools referenced by workflow routes

Calling `my-rea` or running upstream `rea-agents` does not bundle, license, or grant rights to optional external engines:

- **Ghidra** (`Apache-2.0`, NSA): Bring your own installation; REA is not affiliated with or endorsed by the NSA.
- **JADX** (`Apache-2.0`, skylot) and **jadx-headless-mcp** (`Apache-2.0`, 1013503897): Separately supplied Java/Android decompiler and headless server.
- **Kuna** (`Apache-2.0`, Noelo-Lab), **Apktool** (`Apache-2.0`), **Binwalk** (`MIT`), **Unblob** (`MIT`), **Wakaru** (`Apache-2.0`), **WABT** (`Apache-2.0`), **pwntools** (`MIT`), **pyelftools** (`Public Domain`), **Unicorn** (`GPL-2.0`), **pwndbg** (`MIT`), **GNU GDB** (`GPL-3.0-or-later`), **LLDB / LLVM** (`Apache-2.0 with LLVM exceptions`), **mitmproxy** (`MIT`), **Android Debug Bridge (adb)** (`Apache-2.0` / Android SDK Terms), **ILSpy** (`MIT`), **Frida** (`LGPL-2.0 WITH WxWindows-exception-3.1`), **Node.js** (`MIT`), **Python** (`PSF`).

## Proprietary decompilers and reverse-engineering bridges

Users must legally obtain valid licenses and permissions before invoking optional proprietary bridges (`ida-pro-mcp` MIT bridge to Hex-Rays IDA Pro / Hex-Rays EULA, Hopper Disassembler license agreement, JEB PNF Software EULA including publication/disclosure restrictions). Cracked copies, shared keys, or license bypasses are strictly prohibited.
