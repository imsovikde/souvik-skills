# Souvik Skills

Marketplace-ready agent skills by Souvik Dey.

[![CI](https://github.com/imsovikde/souvik-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/imsovikde/souvik-skills/actions/workflows/ci.yml)
[![CodeQL](https://github.com/imsovikde/souvik-skills/actions/workflows/codeql.yml/badge.svg)](https://github.com/imsovikde/souvik-skills/actions/workflows/codeql.yml)
[![npm version](https://img.shields.io/npm/v/%40imsovikde%2Fskills)](https://www.npmjs.com/package/@imsovikde/skills)
[![npm downloads](https://img.shields.io/npm/dm/%40imsovikde%2Fskills)](https://www.npmjs.com/package/@imsovikde/skills)
[![GitHub stars](https://img.shields.io/github/stars/imsovikde/souvik-skills?style=social)](https://github.com/imsovikde/souvik-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Souvik Skills is the public skill directory for reusable developer and research workflows created by [Souvik Dey](https://github.com/imsovikde). The repository is designed to work like a professional skill catalog: every skill is a self-contained folder with a `SKILL.md`, optional resources, agent UI metadata, and an NPM-ready installer path.

[Website](https://souvik-skills.vercel.app) · [Skills](https://souvik-skills.vercel.app/skills) · [Install](#cross-agent-install) · [Docs](https://souvik-skills.vercel.app/docs) · [Releases](https://github.com/imsovikde/souvik-skills/releases) · [NPM](https://www.npmjs.com/package/@imsovikde/skills)

## Marketplace Site

The repository includes a Vercel-ready and Cloudflare Pages-ready static Next.js marketplace:

- Vercel: [souvik-skills.vercel.app](https://souvik-skills.vercel.app)
- Cloudflare Pages: [souvik-skills.pages.dev](https://souvik-skills.pages.dev)
- `/` - product homepage
- `/skills` - searchable skill marketplace
- `/skills/<skill-name>` - independent page for every skill folder
- `/install` - cross-agent install matrix
- `/docs` - repository and skill standards
- `/motion` - motion-system examples

Run it locally:

```bash
npm run dev
```

Build the static export:

```bash
npm run build
```

## Skills

| Skill | Purpose |
| --- | --- |
| `agy-skill-installer` | Install any agent skill into Anti-Gravity IDE with 100% fidelity, automated YAML frontmatter validation, dual-root provisioning, security scanning, and slash command integration. |
| `ars` | Universal Renaissance and master artist cognitive operating system that equips AI with Da Vinci-level visual thinking, sacred geometry, chiaroscuro value staging, dynamic equilibrium, and subtractive elegance across all creative and interactive disciplines. |
| `claude-md-init` | Scaffold or update a project's `CLAUDE.md` with a repo snapshot and hard rules for owner-only commit attribution and verified commits. |
| `delink-github` | Safely isolate copied repositories by removing Git history, GitHub workflow metadata, inherited license metadata, stale names, outside links, and author contacts before starting clean local history. |
| `gh-ready` | Make repositories SEO-friendly, package-ready, release-ready, badge-ready, secure, and professional for GitHub publication. |
| `magento-team-lead` | Lead Magento Open Source and Adobe Commerce architecture, reviews, debugging, delivery planning, and releases. |
| `motioncraft` | Design, audit, and implement project-specific premium motion systems with psychology, archetype playbooks, tokens, reduced motion, and browser verification. |
| `pdf-vector-engine` | Ultimate zero-distortion PDF engine for vector-preserving stream compression into exact target byte windows, lossless merging, page transformations, and high-fidelity rendering. |
| `score2md` | Convert MusicXML, MXL, ABC, MIDI, score PDFs/images, audio, video, and YouTube sources into playable Markdown ABC with verification reports and guarded media preflight. |
| `skill-ship` | Audit, scaffold, adopt, and publish agent skills to this marketplace with verified owner-only commits, telemetry stripping for third-party skills, and the full npm release chain. |
| `presscraft` | Transform Markdown, HTML, and code into pristine publication-grade PDFs with AST-driven macOS code windows, zero shrinkage, and verbatim fidelity. |
| `browser-triage` | Diagnose and surgically remediate Chromium and Brave UI freezes, event hijacking, and storage corruption without user data loss. |
| `wpcraft` | Flawlessly transform any WordPress site into an agency-grade, motion-engineered web experience using Full Site Editing block themes while preserving 100% visual CMS editability in the WordPress Site Editor. |
| `apex-bug-hunter` | Autonomous 8-pass differential code review, deep bug hunting, AST blast-radius audit, tight-loop bug diagnosis, and zero-regression surgical remediation engine. |
| `merge-gate` | Pre-flight production merge gatekeeper for pull requests and branches with full-project diff comparison, AST blast-radius auditing, UI/taste gates, backend security, and humanized review comments. |
| `local-systematic-verification-ocr` | Precision-first document transcription and mathematical OCR for non-OCR PDFs and images with 12-level systematic verification, multi-engine cross-checking, and zero-hallucination guarantees. |
| `gemini-skill-packager` | Transpile, sanitize, validate, and package any agent skill into a zero-rejection lossless ZIP bundle for gemini.google.com. |
| `indian-legal-verification` | Master Indian legal writer, advisor, and verification engine for drafting fully validated emails, notices, and complaints. |
| `universal-video-downloader` | Multi-quality public media and stream downloader for YouTube, Vimeo, Twitch, and direct HLS/DASH streams with REA evidence probing and lossless merging. |
| `brand-naming` | Strategic brand naming — generate names from a brief or evaluate existing candidates using SMILE & SCRATCH, phonosemantics, Naming Matrix, Neumeier, and Catchword frameworks. |
| `readable-pdf` | Turn any Markdown document into a beautiful, easy-to-read A4 PDF with balanced Bionic reading and semantic background highlighting of equations, definitions, key results and cautions. |
| `logocraft` | Design, build, optimize, and verify minimalist SVG logos, brand marks, monograms, favicons, and optional app-icon tiles from briefs, sketches, or raster sources. |
| `financial-rti-filer` | Draft, verify, and compile filing-ready Initial RTI applications (Section 6(1)) and First Appeals (Section 19(1)) on `rtionline.gov.in` against RBI and PSU banks with Second Brain tracking, Gmail `view=pt` print links, signature flattening, and signed under-1-MB vector PDFs. |
| `cic-second-appeal` | Draft, verify, and package CIC Second Appeals (Section 19(3)) and concurrent Complaints (Section 18(1)) under Rule 8 on `dss.cic.gov.in` with auto-fetch portal copy, strict PDF 1.4 `Sec_Appl.pdf` signature split, and advance-service emails. |
| `rti-filer` | Draft, verify, and compile universal Initial Right to Information (RTI Act, 2005) applications (Section 6(1), including Section 7(1) 48-hour Life and Liberty provisos) and First Appeals (Section 19(1)) for `rtionline.gov.in`, all 28 State and 8 Union Territory portals, and postal public authorities under Section 2(h) with zero-document research and under-1-MB vector PDFs. |
| `rti-second-appeal` | Draft, verify, and assemble universal Second Appeals (Section 19(3)) and Complaints (Section 18(1)) under Rule 8 of the RTI Rules, 2012 and Regulation 10 of the CIC Management Regulations, 2007 for `dss.cic.gov.in` and State Information Commissions with First Appeal auto-fetch, 460-to-490-word National Informatics Centre (NIC) ASCII copy, PDF 1.4 `Sec_Appl.pdf`, and advance-service emails. |
| `exam-predictor` | Predict ranked exam questions from previous year papers, the textbook, and the blueprint using the SETTER scoring mechanism (NCERT-first signals, freshness, and bank anchors), and compile a readable questions-only PDF. |
| `cbse-exam-predictor` | Predict ranked CBSE Class 11 and 12 exam questions from previous year papers, NCERT textbooks, and the blueprint using the SETTER scoring mechanism (NCERT-first signals, freshness, and bank anchors), and compile a readable questions-only PDF. |

## Cross-Agent Install

Use the `skills` CLI when installing directly from this GitHub repository into an agent. Replace `<agent>` with the agent slug you use, such as `codex`, `claude-code`, `cursor`, or `gemini-cli`. Replace `<agent-cli>` with the command that starts the agent when trying a skill once.

### Project Only

```bash
npx -y skills add imsovikde/souvik-skills --skill agy-skill-installer --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill ars --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill claude-md-init --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill delink-github --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill gh-ready --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill magento-team-lead --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill motioncraft --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill pdf-vector-engine --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill score2md --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill skill-ship --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill presscraft --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill browser-triage --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill wpcraft --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill apex-bug-hunter --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill merge-gate --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill local-systematic-verification-ocr --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill gemini-skill-packager --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill indian-legal-verification --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill universal-video-downloader --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill brand-naming --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill readable-pdf --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill logocraft --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill financial-rti-filer --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill cic-second-appeal --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill rti-filer --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill rti-second-appeal --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill exam-predictor --agent <agent>
npx -y skills add imsovikde/souvik-skills --skill cbse-exam-predictor --agent <agent>
```

### Global

```bash
npx -y skills add imsovikde/souvik-skills --skill agy-skill-installer --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill ars --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill claude-md-init --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill delink-github --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill gh-ready --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill magento-team-lead --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill motioncraft --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill pdf-vector-engine --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill score2md --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill skill-ship --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill presscraft --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill browser-triage --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill wpcraft --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill apex-bug-hunter --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill merge-gate --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill local-systematic-verification-ocr --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill gemini-skill-packager --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill indian-legal-verification --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill universal-video-downloader --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill brand-naming --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill readable-pdf --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill logocraft --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill financial-rti-filer --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill cic-second-appeal --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill rti-filer --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill rti-second-appeal --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill exam-predictor --agent <agent> -g
npx -y skills add imsovikde/souvik-skills --skill cbse-exam-predictor --agent <agent> -g
```

### Try Once

```bash
npx -y skills use imsovikde/souvik-skills@agy-skill-installer | <agent-cli>
npx -y skills use imsovikde/souvik-skills@ars | <agent-cli>
npx -y skills use imsovikde/souvik-skills@claude-md-init | <agent-cli>
npx -y skills use imsovikde/souvik-skills@delink-github | <agent-cli>
npx -y skills use imsovikde/souvik-skills@gh-ready | <agent-cli>
npx -y skills use imsovikde/souvik-skills@magento-team-lead | <agent-cli>
npx -y skills use imsovikde/souvik-skills@motioncraft | <agent-cli>
npx -y skills use imsovikde/souvik-skills@pdf-vector-engine | <agent-cli>
npx -y skills use imsovikde/souvik-skills@score2md | <agent-cli>
npx -y skills use imsovikde/souvik-skills@skill-ship | <agent-cli>
npx -y skills use imsovikde/souvik-skills@presscraft | <agent-cli>
npx -y skills use imsovikde/souvik-skills@browser-triage | <agent-cli>
npx -y skills use imsovikde/souvik-skills@wpcraft | <agent-cli>
npx -y skills use imsovikde/souvik-skills@apex-bug-hunter | <agent-cli>
npx -y skills use imsovikde/souvik-skills@merge-gate | <agent-cli>
npx -y skills use imsovikde/souvik-skills@local-systematic-verification-ocr | <agent-cli>
npx -y skills use imsovikde/souvik-skills@gemini-skill-packager | <agent-cli>
npx -y skills use imsovikde/souvik-skills@indian-legal-verification | <agent-cli>
npx -y skills use imsovikde/souvik-skills@universal-video-downloader | <agent-cli>
npx -y skills use imsovikde/souvik-skills@brand-naming | <agent-cli>
npx -y skills use imsovikde/souvik-skills@readable-pdf | <agent-cli>
npx -y skills use imsovikde/souvik-skills@logocraft | <agent-cli>
npx -y skills use imsovikde/souvik-skills@financial-rti-filer | <agent-cli>
npx -y skills use imsovikde/souvik-skills@cic-second-appeal | <agent-cli>
npx -y skills use imsovikde/souvik-skills@rti-filer | <agent-cli>
npx -y skills use imsovikde/souvik-skills@rti-second-appeal | <agent-cli>
npx -y skills use imsovikde/souvik-skills@exam-predictor | <agent-cli>
npx -y skills use imsovikde/souvik-skills@cbse-exam-predictor | <agent-cli>
```

## Claude Code Marketplace

Install these skills directly inside Claude Code or Claude Cowork as a plugin marketplace. Add the
marketplace once:

```text
/plugin marketplace add imsovikde/souvik-skills
```

Then install any skill you want:

```text
/plugin install agy-skill-installer@souvik-skills
/plugin install ars@souvik-skills
/plugin install claude-md-init@souvik-skills
/plugin install delink-github@souvik-skills
/plugin install gh-ready@souvik-skills
/plugin install magento-team-lead@souvik-skills
/plugin install motioncraft@souvik-skills
/plugin install pdf-vector-engine@souvik-skills
/plugin install score2md@souvik-skills
/plugin install skill-ship@souvik-skills
/plugin install presscraft@souvik-skills
/plugin install browser-triage@souvik-skills
/plugin install wpcraft@souvik-skills
/plugin install apex-bug-hunter@souvik-skills
/plugin install merge-gate@souvik-skills
/plugin install local-systematic-verification-ocr@souvik-skills
/plugin install gemini-skill-packager@souvik-skills
/plugin install indian-legal-verification@souvik-skills
/plugin install universal-video-downloader@souvik-skills
/plugin install brand-naming@souvik-skills
/plugin install readable-pdf@souvik-skills
/plugin install logocraft@souvik-skills
/plugin install financial-rti-filer@souvik-skills
/plugin install cic-second-appeal@souvik-skills
/plugin install rti-filer@souvik-skills
/plugin install rti-second-appeal@souvik-skills
/plugin install exam-predictor@souvik-skills
/plugin install cbse-exam-predictor@souvik-skills
```

Refresh to the latest catalog after new skills ship:

```text
/plugin marketplace update souvik-skills
```

The marketplace catalog is defined in `.claude-plugin/marketplace.json`. Each entry sources its own
`skills/<skill-name>` folder, and every one of those folders carries its own
`.claude-plugin/plugin.json` so it is a self-describing plugin. The OpenAI Codex discovery manifest
is `codex-plugin.json`.

## Antigravity

Antigravity uses the same `SKILL.md` standard as Claude Code, Codex, and Cursor, so every skill here
works in Antigravity with no rewrite. Install one into the current workspace:

```bash
npx -y skills add imsovikde/souvik-skills --skill <skill-name> --agent antigravity
```

Antigravity discovers workspace skills in `.agents/skills/<skill-name>/` and global skills in
`~/.gemini/antigravity/skills/<skill-name>/`, so copying a skill folder to either location also
works. Because each skill folder ships its own `.claude-plugin/plugin.json` next to a `SKILL.md`,
the same folder satisfies Antigravity's plugin layout as well.

## Codex Package Install

Install one skill into Codex from the NPM package:

```bash
npx @imsovikde/skills install agy-skill-installer
npx @imsovikde/skills install ars
npx @imsovikde/skills install claude-md-init
npx @imsovikde/skills install delink-github
npx @imsovikde/skills install gh-ready
npx @imsovikde/skills install magento-team-lead
npx @imsovikde/skills install motioncraft
npx @imsovikde/skills install pdf-vector-engine
npx @imsovikde/skills install score2md
npx @imsovikde/skills install skill-ship
npx @imsovikde/skills install presscraft
npx @imsovikde/skills install browser-triage
npx @imsovikde/skills install wpcraft
npx @imsovikde/skills install apex-bug-hunter
npx @imsovikde/skills install merge-gate
npx @imsovikde/skills install local-systematic-verification-ocr
npx @imsovikde/skills install gemini-skill-packager
npx @imsovikde/skills install indian-legal-verification
npx @imsovikde/skills install universal-video-downloader
npx @imsovikde/skills install brand-naming
npx @imsovikde/skills install readable-pdf
npx @imsovikde/skills install logocraft
npx @imsovikde/skills install financial-rti-filer
npx @imsovikde/skills install cic-second-appeal
npx @imsovikde/skills install rti-filer
npx @imsovikde/skills install rti-second-appeal
npx @imsovikde/skills install exam-predictor
npx @imsovikde/skills install cbse-exam-predictor
```

Install every skill:

```bash
npx @imsovikde/skills install all
```

List available skills:

```bash
npx @imsovikde/skills list
```

By default the installer copies skills into:

```text
%USERPROFILE%\.codex\skills
```

Set `CODEX_HOME` or pass `--dest <path>` to install elsewhere.

## Use

After installation, restart Codex so the new skill metadata is loaded.

Example prompts:

```text
Use $ars to elevate this interface with Renaissance-level visual thinking, sacred harmonic geometry, chiaroscuro value staging, and dynamic equilibrium.
Use $agy-skill-installer to install any skill into Anti-Gravity IDE with 100% fidelity, automated YAML frontmatter validation, and dual-root provisioning.
Use $claude-md-init to create or update this project's CLAUDE.md with a repo snapshot and owner-only, verified-commit rules.
Use $delink-github to safely detach, rename, clean inherited metadata, purge GitHub linkage, and start clean local Git history for this repository.
Use $gh-ready to make this project SEO-friendly, GitHub-ready, package-ready, and release-ready.
Use $magento-team-lead to lead this Adobe Commerce implementation review.
Use $motioncraft to design a project-specific premium motion system for this interface with a motion intent map, tokens, reduced-motion variants, and browser verification.
Use $pdf-vector-engine to compress, merge, or transform this PDF document into the required target size window without degrading vector text quality or glyph sharpness under extreme zoom.
Use $score2md to convert this MusicXML score into a verified playable Markdown ABC file.
Use $score2md to convert this piano YouTube link only if the media preflight approves it, or explain how to override with --skip-preflight.
Use $skill-ship to audit this skill, make it marketplace-compliant, and publish it to imsovikde/souvik-skills with a verified commit.
Use $presscraft to transform this document into a pristine, publication-grade PDF with macOS code windows, custom typography, zero shrinkage, and 100% verbatim fidelity.
Use $browser-triage to diagnose and surgically remediate Chromium and Brave UI freezes, event hijacking, and storage corruption without user data loss.
Use $wpcraft to transform this WordPress site into an agency-grade, motion-engineered experience with FSE block themes, canvas physics, and 100% visual CMS preservation.
Use $apex-bug-hunter to audit this pull request against main, detect latent bugs, verify external protocol schemas, and engineer surgical zero-regression fixes.
Use $merge-gate to evaluate this pull request against main, verify full-stack invariants, and determine the pre-merge verdict.
Use $local-systematic-verification-ocr to transcribe this scanned PDF into verified Markdown with 100% verified-or-flagged coverage, multi-engine deterministic cross-checking, and symbol-by-symbol formula verification.
Use $gemini-skill-packager to transpile, validate, and package this skill into a zero-rejection ZIP archive for gemini.google.com.
Use $indian-legal-verification to conduct multi-level verification and draft legally compliant notices and complaints under Indian law.
Use $universal-video-downloader to inspect, probe, and download this media stream in full high quality.
Use $brand-naming to generate strategic name candidates from a brief or evaluate and score existing names for this brand.
Use $readable-pdf to turn this document into a beautiful, easy-to-read A4 PDF with balanced Bionic reading and semantic background highlighting of the important things.
Use $logocraft to design, optimize, and verify a minimalist SVG logo, transparent favicon bundle, and monochrome variants for this brand.
Use $financial-rti-filer to verify case records across Second Brain, Gmail, and Google Drive, draft a portal-ready Initial RTI or First Appeal within 2,750 to 2,980 characters, and compile a signed under-1-MB selectable vector PDF.
Use $cic-second-appeal with the Disposed First Appeal Registration Number to audit all prior RTI stages, verify 460 to 490 word NIC-safe copy, build compliant Sec_Appl.pdf (PDF 1.4), and draft the Rule 8 advance-service email.
Use $rti-filer to research the competent public authority under Section 2(h), draft a portal-safe Initial RTI (Section 6(1)) or First Appeal (Section 19(1)) within 2,750 to 2,980 characters, and compile a signed under-1-MB selectable vector PDF.
Use $rti-second-appeal with the Disposed First Appeal Registration Number to verify auto-fetch scope on dss.cic.gov.in, draft a 460-to-490-word NIC-safe summary, assemble strict PDF 1.4 Sec_Appl.pdf, and prepare the Regulation 10 advance-service email.
Use $exam-predictor to predict the ranked exam questions for this exam from its previous year papers, textbook, and blueprint, with a questions-only PDF.
Use $cbse-exam-predictor to predict the ranked CBSE Class 11 or 12 exam questions for this subject from its previous year papers, NCERT textbook, and blueprint, with a questions-only PDF.
```

## Repository Standard

This repository follows the Souvik Skills standard:

- `guidance.md` defines the skill directory rules.
- `AGENTS.md` tells future agents how to create and maintain skills here.
- `NAMING.md` explains how skill and repository names are chosen.
- `LICENSE` grants MIT usage rights.
- `package.json` exposes the one-line NPM installer.

Do not create `context.md`. Use `guidance.md` as the durable repository guide.

## Development

Install dependencies, run the marketplace, and verify the repo:

```bash
npm install
npm run dev
npm run validate:skills
npm test
npm run build
```

Smoke-test the installer locally:

```bash
node bin/souvik-skills.cjs list
node bin/souvik-skills.cjs install all --dest ./tmp/codex-skills --force
npm run audit:motioncraft
```

## Deployment

See [`docs/deployment.md`](docs/deployment.md) for Vercel, Cloudflare Pages, and NPM release commands.

## Support And Troubleshooting

- If `npx -y skills add ...` fails, confirm GitHub can access `imsovikde/souvik-skills` and rerun the command.
- If `npx @imsovikde/skills ...` fails, verify the npm package with `npm view @imsovikde/skills version`.
- If Codex does not show a newly installed skill, restart Codex after installation.
- For bugs or feature requests, use the GitHub issue templates.
- For security concerns, follow `SECURITY.md` instead of opening a public issue.

## License

MIT. See `LICENSE`.
