# Changelog (delink-github)

All notable changes to `delink-github` are tracked independently here.

## 0.20.4 (2026-12-03)

- Parse `package.json` `homepage` hostnames with `urllib.parse.urlparse` so only `github.com` and `*.github.com` hosts rewrite to the canonical repository URL.
- Add regression tests verifying GitHub hostname rewriting and external query-string URL preservation.

## 0.20.2 (2026-12-02)

- Initial tracked release of `delink-github` at v0.20.2.
