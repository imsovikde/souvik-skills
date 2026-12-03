# GitHub surface capability matrix

GitHub splits automation between personal user repositories, organization repositories, REST/GraphQL endpoints, and Web UI-only controls. Always verify account type and token scopes before running API mutations or telling a maintainer that a surface is active.

## Account type boundaries (Personal vs Organization)

| Surface | Personal user repo | Organization repo | Verification or fallback |
| --- | --- | --- | --- |
| Custom properties (`PATCH /repos/{owner}/{repo}/properties/values`) | Unavailable (404 / not offered in Settings) | Available once an org owner defines the property schema | Check `gh api repos/{owner}/{repo} --jq .owner.type`; state clearly when `owner.type == "User"`. |
| Code quality tab (`PATCH /repos/{owner}/{repo}/code-quality/setup`) | Unavailable at personal account level | Available via REST or org UI | Treat personal repos as CodeQL + Dependency Graph + Secret Scanning under Security. |
| Dependabot Alerts & Security Advisories | Available via UI or REST | Available | Probe via `gh api repos/{owner}/{repo}/vulnerability-alerts`. |
| Social preview PNG (`1280x640`) | Web UI upload only | Web UI upload only | Export PNG locally and list Settings -> General -> Social preview in Manual Actions. |

## GitHub API, CLI, and Gollum gotchas

1. Empty `.wiki.git` returns `exit 128`: GitHub lazily initializes `<repo>.wiki.git` only after a signed-in maintainer creates the first page in the Web UI. Run `git ls-remote https://github.com/{owner}/{repo}.wiki.git` before attempting any wiki push. Maintain `docs/wiki/` in the repository so content exists either way, and emit the UI click step when `ls-remote` exits `128`.
2. Discussion pinning and polls lack GraphQL mutations: `createDiscussion` works once `has_discussions` is enabled (`gh repo edit --enable-discussions`), while GitHub GraphQL exposes no `pinDiscussion` or `createDiscussionPoll` mutation. Seed standard Discussions by API and record pinning or poll creation as manual UI actions.
3. Missing `project` token scope blocks Projects v2: `gh project create` fails with insufficient scopes if `gh auth status` lists only `repo`, `workflow`, `read:org`, and `gist`. Run `gh auth refresh -s project,read:project` or document the missing scope without pretending a project board exists.
4. CodeQL Default Setup conflicts with workflow files: Pushing `.github/workflows/codeql.yml` while Default Setup is enabled creates conflicting configurations. Probe `gh api repos/{owner}/{repo}/code-scanning/default-setup` and disable Default Setup (`-X PATCH -f state=not-configured`) before adding custom CodeQL workflows.
5. `LICENSE` tampering breaks `licensee`: Never add custom banners, project notes, or author headers above or inside `LICENSE`. Keep verbatim OSI or FSF text so GitHub parses the SPDX identifier cleanly instead of reporting `NOASSERTION`.
6. Repository Topics format limits: GitHub allows up to 20 topics per repository (`<= 50` chars each, lowercase ASCII letters, numbers, and single hyphens matching `^[a-z0-9][a-z0-9-]{0,49}$`). Put valid lowercase topics first when pruning; exceeding limits causes HTTP `422`.
7. About description length: Keep the repository description at or below `350` characters so `gh repo edit --description` succeeds without server-side rejection.
