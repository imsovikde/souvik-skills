# Skill Catalog and Capabilities

Souvik Skills ships 33 self-contained agent skills across nine functional categories inferred dynamically by `lib/skills.js`. Across the catalog, 21 skills include Python (`3.12+`) automation scripts, 14 include Node.js/JavaScript helpers (4 use both Python and Node.js), and 2 (`brand-naming`, `magento-team-lead`) ship pure prompt and reference specifications.

## How are skills grouped across the catalog?

| Category (`lib/skills.js`) | Count | Skills Included | Primary Output Artifacts |
| --- | --- | --- | --- |
| Agent Workflow | 8 | `agy-skill-installer`, `browser-triage`, `gemini-skill-packager`, `my-ralph-loop`, `my-rea`, `my-second-brain`, `pdf-vector-engine`, `universal-video-downloader` | Installed skill directories, ZIP bundles, loop plans/handoffs, binary/app evidence ledgers, offline Second Brain stores, calibrated PDFs, verified media downloads |
| Bug Hunting & Review | 3 | `apex-bug-hunter`, `merge-gate`, `pr-pilot` | Differential PR audits, queue triage waves, head-SHA CI locks, tri-state verdicts |
| Brand Strategy & Visual Identity | 2 | `brand-naming`, `logocraft` | Scored naming matrices, crisp SVG marks, favicons, monochrome variants |
| Commerce Leadership | 1 | `magento-team-lead` | Magento Open Source and Adobe Commerce architecture reviews |
| Documentation | 3 | `local-systematic-verification-ocr`, `presscraft`, `readable-pdf` | Cross-checked OCR Markdown, publication PDFs, Bionic-reading A4 PDFs |
| Exam Preparation | 2 | `cbse-exam-predictor`, `exam-predictor` | Ranked practice question sets and questions-only PDFs |
| Interface Motion | 3 | `ars`, `motioncraft`, `wpcraft` | Geometric compositions, accessible CSS motion systems, WordPress FSE block customizations |
| Legal & Compliance | 5 | `cic-second-appeal`, `financial-rti-filer`, `indian-legal-verification`, `rti-filer`, `rti-second-appeal` | Portal-ready RTI filings, PDF 1.4 packages, statutory drafting checklists |
| Music Conversion & Repo Safety & Release | 6 | `score2md`, `delink-github`, `claude-md-init`, `gh-max`, `gh-ready`, `skill-ship` | Playable Markdown ABC scores, clean git histories, `CLAUDE.md`, full-surface GitHub maximization, readiness audits |

## What does every skill in the catalog provide?

Every version, resource count, and runtime in the table below reflects the current live manifests on `main`. Each entry opens directly on the web catalog at `https://souvik-skills.vercel.app/skills/<skill-name>/`.

| Skill Slug | Version | Category | Runtime | Bundled Resources | Purpose |
| --- | --- | --- | --- | --- | --- |
| [`agy-skill-installer`](https://souvik-skills.vercel.app/skills/agy-skill-installer/) | `0.20.2` | Agent Workflow | Node.js | 1 ref, 3 scripts | Validate YAML frontmatter, scan scripts, and install skills into Anti-Gravity IDE. |
| [`apex-bug-hunter`](https://souvik-skills.vercel.app/skills/apex-bug-hunter/) | `0.20.1` | Bug Hunting & Review | Node.js | 4 refs, 6 scripts | Run differential code reviews, AST boundary scans, MCP audits, and targeted fixes. |
| [`ars`](https://souvik-skills.vercel.app/skills/ars/) | `0.20.1` | Interface Motion | Node.js | 8 refs, 1 script, 2 assets | Apply classical geometry grids, value staging, and visual composition across media. |
| [`brand-naming`](https://souvik-skills.vercel.app/skills/brand-naming/) | `0.20.1` | Brand Strategy | Instructions | 2 refs | Generate and score brand names with SMILE, SCRATCH, phonosemantics, and Neumeier checks. |
| [`browser-triage`](https://souvik-skills.vercel.app/skills/browser-triage/) | `0.20.1` | Agent Workflow | Python + Node.js | 2 refs, 4 scripts | Diagnose Chromium and Brave UI freezes, capture-phase extension listeners, and storage stalls. |
| [`cbse-exam-predictor`](https://souvik-skills.vercel.app/skills/cbse-exam-predictor/) | `0.1.0` | Exam Preparation | Python + Node.js | 1 ref, 5 scripts, 1 asset, 2 examples | Rank candidate CBSE Class 11 and 12 study questions from past papers and NCERT books. |
| [`cic-second-appeal`](https://souvik-skills.vercel.app/skills/cic-second-appeal/) | `0.20.1` | Legal & Compliance | Python `3.12+` | 2 refs, 3 scripts, 2 assets | Draft Section 19(3) CIC Second Appeals and Section 18 Complaints with PDF 1.4 assembly. |
| [`claude-md-init`](https://souvik-skills.vercel.app/skills/claude-md-init/) | `0.20.1` | Release Readiness | Node.js | 1 ref, 2 scripts, 1 asset | Scaffold or update `CLAUDE.md` with owner-locked verified-commit rules. |
| [`delink-github`](https://souvik-skills.vercel.app/skills/delink-github/) | `0.20.4` | Repository Safety | Python `3.12+` | 2 scripts | Strip inherited `.git`, workflows, stale contacts, and GitHub links before clean init. |
| [`exam-predictor`](https://souvik-skills.vercel.app/skills/exam-predictor/) | `0.1.0` | Exam Preparation | Python + Node.js | 1 ref, 5 scripts, 1 asset, 2 examples | Score candidate study topics across past papers, textbooks, and blueprints into PDF sets. |
| [`financial-rti-filer`](https://souvik-skills.vercel.app/skills/financial-rti-filer/) | `0.20.1` | Legal & Compliance | Python `3.12+` | 2 refs, 3 scripts, 1 asset | Draft and compile under-1-MB Initial RTIs and First Appeals for RBI and PSU banks. |
| [`gemini-skill-packager`](https://souvik-skills.vercel.app/skills/gemini-skill-packager/) | `0.20.1` | Agent Workflow | Python `3.12+` | 3 refs, 4 scripts | Transpile, sanitize, validate, and ZIP-package agent skills for `gemini.google.com`. |
| [`gh-max`](https://souvik-skills.vercel.app/skills/gh-max/) | `0.1.0` | Release Readiness | Python `3.12+` | 4 refs, 5 scripts, 3 assets | Maximize every GitHub surface with AEO-first docs, token-locked anti-slop visuals, Wiki/Discussions/Agents setup, and security workflows. |
| [`gh-ready`](https://souvik-skills.vercel.app/skills/gh-ready/) | `0.20.2` | Release Readiness | Node.js | 1 ref, 1 script, 9 assets | Audit and configure GitHub metadata, AEO feeds, CI checks, and release readiness (50-point rubric). |
| [`indian-legal-verification`](https://souvik-skills.vercel.app/skills/indian-legal-verification/) | `0.20.1` | Legal & Compliance | Python `3.12+` | 5 refs, 2 scripts | Audit correspondence histories and draft structured notices and complaints under Indian law. |
| [`local-systematic-verification-ocr`](https://souvik-skills.vercel.app/skills/local-systematic-verification-ocr/) | `0.20.2` | Documentation | Python `3.12+` | 4 refs, 2 scripts, 2 examples | Transcribe non-OCR PDFs and math images with multi-engine OCR cross-verification. |
| [`logocraft`](https://souvik-skills.vercel.app/skills/logocraft/) | `0.20.1` | Visual Identity | Python `3.12+` | 3 refs, 7 scripts, 2 examples | Design and verify minimalist SVG logos, monochrome marks, and multi-size favicon bundles. |
| [`magento-team-lead`](https://souvik-skills.vercel.app/skills/magento-team-lead/) | `0.20.1` | Commerce Leadership | Instructions | 1 ref | Lead Magento Open Source and Adobe Commerce architecture reviews and release planning. |
| [`merge-gate`](https://souvik-skills.vercel.app/skills/merge-gate/) | `0.20.2` | Bug Hunting & Review | Node.js | 4 refs, 2 scripts | Run pre-merge branch audits against `main` with AST blast-radius and security checks. |
| [`motioncraft`](https://souvik-skills.vercel.app/skills/motioncraft/) | `0.20.1` | Interface Motion | Node.js | 1 ref, 1 script, 5 assets | Build GPU-composited motion systems with intent maps, CSS tokens, and reduced-motion fallbacks. |
| [`my-ralph-loop`](https://souvik-skills.vercel.app/skills/my-ralph-loop/) | `0.1.0` | Agent Workflow | Python `3.12+` | 3 refs, 2 scripts, 1 asset | Second Brain recall, intent deduction, smart-zone handoffs, circuit breakers, and hard verification loops. |
| [`my-rea`](https://souvik-skills.vercel.app/skills/my-rea/) | `0.1.0` | Agent Workflow | Python `3.12+` | 11 refs, 2 scripts, 1 asset | Second Brain recall, live REA MCP/CLI routing, offline Python RE workbench, obligation ledgers, and verification loops. |
| [`my-second-brain`](https://souvik-skills.vercel.app/skills/my-second-brain/) | `0.3.5` | Agent Workflow | Python `3.12+` | 5 refs, 2 scripts, 3 assets | 20-tool Second Brain Cloudflare MCP manual with 0-to-5 importance gating, lifespan shaping, 1,600-char chunk budgets, indexability repair, 500-char classifier shaping, Gmail/Calendar/Notion lift recall, bare created-UUID confirmation, and offline Python fallback. |
| [`pdf-vector-engine`](https://souvik-skills.vercel.app/skills/pdf-vector-engine/) | `0.20.1` | Agent Workflow | Python `3.12+` | 3 refs, 5 scripts | Compress vector PDFs into target byte windows and merge files while keeping crisp text. |
| [`pr-pilot`](https://souvik-skills.vercel.app/skills/pr-pilot/) | `0.1.0` | Bug Hunting & Review | Python `3.12+` | 2 refs, 2 scripts | Triage PR queues, run Safety+Productivity and head-SHA CI gates, grill conflicts, and Draft blocked PRs. |
| [`presscraft`](https://souvik-skills.vercel.app/skills/presscraft/) | `0.20.2` | Documentation | Node.js | 3 refs, 5 scripts, 9 assets | Convert Markdown, HTML, and code into formatted PDFs with typography and wrap verification. |
| [`readable-pdf`](https://souvik-skills.vercel.app/skills/readable-pdf/) | `0.20.2` | Documentation | Python + Node.js | 1 ref, 3 scripts, 1 asset, 6 examples | Render A4 PDFs from Markdown with Bionic reading, semantic callouts, and KaTeX math. |
| [`rti-filer`](https://souvik-skills.vercel.app/skills/rti-filer/) | `0.1.0` | Legal & Compliance | Python `3.12+` | 3 refs, 4 scripts, 1 asset | Draft Initial RTIs (Section 6(1), Section 7(1)) and First Appeals across Section 2(h) authorities. |
| [`rti-second-appeal`](https://souvik-skills.vercel.app/skills/rti-second-appeal/) | `0.1.0` | Legal & Compliance | Python `3.12+` | 3 refs, 4 scripts, 3 assets | Draft and assemble Second Appeals and Section 18 Complaints for CIC and SIC portals. |
| [`score2md`](https://souvik-skills.vercel.app/skills/score2md/) | `0.20.1` | Music Conversion | Python `3.12+` | 2 refs, 12 scripts, 1 asset | Convert MusicXML, MXL, ABC, MIDI, score PDFs, audio, and video into playable Markdown ABC. |
| [`skill-ship`](https://souvik-skills.vercel.app/skills/skill-ship/) | `0.20.2` | Release Readiness | Node.js | 1 ref, 2 scripts | Audit, adopt, scaffold, and ship new skills into `imsovikde/souvik-skills`. |
| [`universal-video-downloader`](https://souvik-skills.vercel.app/skills/universal-video-downloader/) | `0.20.1` | Agent Workflow | Python `3.12+` | 3 refs, 4 scripts | Probe and download public YouTube, Vimeo, Twitch, HLS, and DASH streams with 18+ checks. |
| [`wpcraft`](https://souvik-skills.vercel.app/skills/wpcraft/) | `0.20.2` | Interface Motion | Node.js | 4 refs, 1 script, 4 assets | Customize WordPress FSE block themes using `theme.json`, canvas motion, and REST/WP-CLI. |

## What boundaries apply to legal, exam, CMS, and media skills?

Skills that perform external requests or mutate local or remote systems include explicit safety gates rather than bypassing protections. Review [`SECURITY.md`](https://github.com/imsovikde/souvik-skills/blob/main/SECURITY.md) for full details:
- `universal-video-downloader` requires explicit confirmation for age-restricted streams and prohibits circumventing DRM, authentication, or anti-bot protections.
- `delink-github` strips inherited git history and metadata only on copied repositories you own or manage, preserving upstream copyright notices where required.
- `wpcraft` runs authenticated WordPress REST API and WP-CLI operations strictly on sites you administer.
- `exam-predictor` and `cbse-exam-predictor` rank candidate study questions from past papers and blueprints as study aids without guaranteeing exam topics.
- Indian RTI and legal skills produce structured draft documents for review before submission and do not act as formal legal advice.
