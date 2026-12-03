# AEO-first and SEO discovery standards

Modern discovery spans GitHub search, web search engines, and AI coding or answer engines. Structure repository text so both human maintainers and LLM crawlers extract installation commands, architecture boundaries, and citation facts directly from page leads.

## Answer Engine Optimization (AEO) layout

- Lead `README.md` with `<picture>` theme-aware hero artwork, centered `<h1>`, up to six real verification badges (such as CI status, release tag, license, runtime version), and an answer-first summary blockquote of 35 to 65 words stating what the project does, who uses it, what runtime it requires, and under which license it ships.
- Write major H2 headings as direct questions (`## How does <Project> work?`, `## How do I install <Project>?`, `## What limits apply?`) followed immediately by a concise one-sentence answer before deeper tables or fenced code examples.
- Include copyable commands with real flags and output locations instead of abstract placeholders where concrete values already exist in package or project manifests.
- Maintain a clear table of contents only when `README.md` exceeds roughly 180 lines; keep navigation tight rather than listing every file on disk.

## `llms.txt` and `llms-full.txt` conventions

Follow `llmstxt.org` structure at the repository root (and mirror cleanly inside `public/` if deploying a static docs or catalog app):

- `# <Project Name>` H1 followed by a concise `> <one-line summary>` blockquote and key facts (`Canonical repository`, live docs URL, package registry coordinates).
- Curated Markdown links (`- [Title](raw_or_docs_url): crisp summary`) grouped under `## Core Documentation`, domain catalog headers, and `## Optional`.
- Put extended single-file specifications in `llms-full.txt` (`<Project>: Full Documentation`) with zero stale version counts or copy-pasted AI boilerplate.

## JSON-LD structured data boundaries

GitHub Markdown sanitizers strip `<script>` blocks inside `README.md` and Wiki pages. Place Schema.org JSON-LD (`SoftwareApplication` or `SoftwareSourceCode`) inside the HTML `<head>` of companion Docs websites, GitHub Pages layouts, or Next.js/Astro static sites rather than pasting HTML script tags inside GitHub README files.

## Citations (`CITATION.cff`) and Funding (`.github/FUNDING.yml`)

- Use `cff-version: 1.2.0` in `CITATION.cff` with accurate `title`, `authors`, `repository-code`, `url`, `license`, `version`, and `keywords`. Only include fields verified from git config, manifests, or maintainer input; never invent ORCID IDs or DOIs.
- Populate `.github/FUNDING.yml` only with handles approved by the maintainer (`github`, `open_collective`, `ko_fi`, `patreon`, `custom`). Omit empty placeholder keys unless intentionally commented out cleanly.

## Companion Gists without Trust and Safety risks

Two practical public Gists help developers try and cite a project without cluttering the main README:

1. A Quickstart install or verification snippet Gist matching working CLI commands in the repo.
2. A minimal starter config or template Gist for new adopters.

Always include an attribution header inside the Gist linking back to the canonical repository URL. Never publish auto-generated keyword-stuffed Gist farms, fake star badges, hidden HTML comments containing search terms, `display:none` blocks, or cloaked affiliate links, as automated GitHub Trust and Safety classifiers flag deceptive metadata repos aggressively.
