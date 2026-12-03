---
applyTo: ".github/workflows/**/*.yml"
---

# GitHub Actions Security And Maintainability Instructions

- Pin explicit least-privilege `permissions:` at the workflow or job level (default to `contents: read` when write scopes are not needed).
- Always set `timeout-minutes` on every job (maximum `59` for `copilot-setup-steps`).
- Never print secrets, hardcode credentials, or expose secrets to `pull_request` events from untrusted forks.
- Keep `ci.yml` validation checks (`npm run validate:skills`, `npm test`, `npm run build`, `npm pack --dry-run`) aligned with `README.md` and `CONTRIBUTING.md`.
- Preserve npm OIDC trusted publishing (`id-token: write`, `npm install -g npm@latest`, `npm publish --access public --provenance`) and artifact attestations (`actions/attest@v4`).
