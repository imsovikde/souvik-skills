#!/usr/bin/env python3
"""Generate token-locked dual-theme hero banners and 1280x640 Social Preview HTML/SVG/PNG assets."""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from audit_visual_tokens import extract_project_tokens, read_png_dimensions


SVG_XMLNS = "http:" + "//www.w3.org/2000/svg"


def find_chromium_binary() -> str | None:
    for candidate in ("chrome", "google-chrome", "chromium", "chromium-browser", "msedge"):
        found = shutil.which(candidate)
        if found:
            return found

    win_candidates = (
        Path(os.environ.get("PROGRAMFILES", "")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("PROGRAMFILES", "")) / "Microsoft/Edge/Application/msedge.exe",
    )
    for path in win_candidates:
        if path.is_file():
            return str(path)
    return None


def render_hero_svg(title: str, tagline: str, palette: dict[str, str], label: str) -> str:
    safe_title = html.escape(title)
    safe_tagline = html.escape(tagline[:96])
    safe_label = html.escape(label.upper())
    return f"""<svg xmlns="{SVG_XMLNS}" viewBox="0 0 960 280" width="960" height="280" role="img" aria-label="{safe_title}">
  <rect x="0.5" y="0.5" width="959" height="279" rx="14" fill="{palette['surface']}" stroke="{palette['border']}" />
  <rect x="40" y="44" width="6" height="192" rx="3" fill="{palette['accent']}" />
  <text x="68" y="76" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="13" letter-spacing="1.6" fill="{palette['muted']}">{safe_label}</text>
  <text x="68" y="142" font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif" font-size="52" font-weight="700" letter-spacing="-1" fill="{palette['ink']}">{safe_title}</text>
  <text x="68" y="190" font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif" font-size="22" font-weight="400" fill="{palette['muted']}">{safe_tagline}</text>
  <line x1="68" y1="224" x2="904" y2="224" stroke="{palette['border']}" stroke-width="1" />
</svg>
"""


def render_social_preview_html(
    title: str,
    tagline: str,
    command: str,
    badge: str,
    palette: dict[str, str],
) -> str:
    safe_title = html.escape(title)
    safe_tagline = html.escape(tagline)
    safe_command = html.escape(command)
    safe_badge = html.escape(badge)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{safe_title}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px;
    height: 640px;
    overflow: hidden;
    background: {palette['bg']};
    color: {palette['ink']};
    font-family: system-ui, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif;
  }}
  .frame {{
    width: 1280px;
    height: 640px;
    padding: 56px 64px;
    display: grid;
    grid-template-columns: 1.18fr 1fr;
    gap: 40px;
    align-items: center;
    background:
      linear-gradient(to right, {palette['border']} 1px, transparent 1px),
      linear-gradient(to bottom, {palette['border']} 1px, transparent 1px),
      {palette['bg']};
    background-size: 64px 64px;
  }}
  .left {{
    background: {palette['surface']};
    border: 1px solid {palette['border']};
    border-radius: 16px;
    padding: 44px;
    display: flex;
    flex-direction: column;
    gap: 22px;
    height: 100%;
    justify-content: center;
  }}
  .pill {{
    align-self: flex-start;
    padding: 8px 14px;
    border-radius: 999px;
    border: 1px solid {palette['border']};
    color: {palette['accent']};
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.04em;
  }}
  h1 {{
    font-size: 56px;
    line-height: 1.06;
    letter-spacing: -0.025em;
    font-weight: 700;
    color: {palette['ink']};
  }}
  p.tagline {{
    font-size: 23px;
    line-height: 1.42;
    color: {palette['muted']};
    max-width: 520px;
  }}
  .right {{
    background: {palette['surface']};
    border: 1px solid {palette['border']};
    border-radius: 16px;
    padding: 36px;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .accent-bar {{
    width: 48px;
    height: 4px;
    border-radius: 2px;
    background: {palette['accent']};
    margin-bottom: 20px;
  }}
  .spec-title {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 13px;
    letter-spacing: 0.06em;
    color: {palette['muted']};
    margin-bottom: 12px;
  }}
  .cmd-box {{
    background: {palette['bg']};
    border: 1px solid {palette['border']};
    border-radius: 10px;
    padding: 16px 18px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 15px;
    line-height: 1.5;
    color: {palette['ink']};
    overflow-wrap: break-word;
    word-break: normal;
  }}
  .spec-list {{
    display: flex;
    flex-direction: column;
    gap: 12px;
    border-top: 1px solid {palette['border']};
    padding-top: 20px;
    font-size: 15px;
    color: {palette['muted']};
  }}
  .spec-row {{
    display: flex;
    justify-content: space-between;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 14px;
  }}
  .spec-row span:last-child {{
    color: {palette['ink']};
    font-weight: 600;
  }}
</style>
</head>
<body>
  <div class="frame">
    <section class="left">
      <div class="pill">{safe_badge}</div>
      <h1>{safe_title}</h1>
      <p class="tagline">{safe_tagline}</p>
    </section>
    <aside class="right">
      <div>
        <div class="accent-bar"></div>
        <div class="spec-title">QUICKSTART</div>
        <div class="cmd-box">{safe_command}</div>
      </div>
      <div class="spec-list">
        <div class="spec-row"><span>AEO FEED</span><span>llms.txt</span></div>
        <div class="spec-row"><span>CITATION</span><span>CITATION.cff</span></div>
        <div class="spec-row"><span>CANVAS</span><span>1280x640</span></div>
      </div>
    </aside>
  </div>
</body>
</html>
"""


def build_previews(
    repo_root: Path,
    out_dir: Path,
    title: str,
    tagline: str,
    command: str,
    badge: str,
    theme: str = "dark",
    render_png: bool = False,
) -> dict:
    tokens = extract_project_tokens(repo_root)
    out_dir.mkdir(parents=True, exist_ok=True)

    hero_light_svg = out_dir / "hero-light.svg"
    hero_dark_svg = out_dir / "hero-dark.svg"
    social_html = out_dir / "social-preview.html"
    social_png = out_dir / "social-preview.png"

    hero_light_svg.write_text(render_hero_svg(title, tagline, tokens["light"], badge), encoding="utf-8")
    hero_dark_svg.write_text(render_hero_svg(title, tagline, tokens["dark"], badge), encoding="utf-8")

    selected_palette = tokens["dark"] if theme == "dark" else tokens["light"]
    social_html.write_text(render_social_preview_html(title, tagline, command, badge, selected_palette), encoding="utf-8")

    png_status: dict = {"requested": render_png, "rendered": False, "path": str(social_png)}
    if render_png:
        browser = find_chromium_binary()
        if not browser:
            png_status["reason"] = "No local chrome, chromium, or msedge binary found"
        else:
            cmd = [
                browser,
                "--headless",
                "--disable-gpu",
                "--hide-scrollbars",
                "--window-size=1280,640",
                f"--screenshot={social_png}",
                social_html.resolve().as_uri(),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            info = read_png_dimensions(social_png) if proc.returncode == 0 and social_png.is_file() else None
            if info:
                w, h, size_bytes = info
                png_status.update({
                    "rendered": True,
                    "browser": browser,
                    "width": w,
                    "height": h,
                    "bytes": size_bytes,
                })
            else:
                png_status["reason"] = proc.stderr.strip() or f"Headless render exited {proc.returncode}"

    return {
        "token_tier": tokens["tier"],
        "token_source": tokens["source"],
        "outputs": [str(hero_light_svg), str(hero_dark_svg), str(social_html)],
        "png": png_status,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build token-locked GitHub hero SVGs and 1280x640 social preview HTML.")
    parser.add_argument("--repo", default=".", help="Repository root for token extraction.")
    parser.add_argument("--out-dir", required=True, help="Directory to write preview assets.")
    parser.add_argument("--title", required=True, help="Repository or product title.")
    parser.add_argument("--tagline", required=True, help="One-line factual description.")
    parser.add_argument("--command", default="git clone <repo>", help="Copyable quickstart command.")
    parser.add_argument("--badge", default="OPEN SOURCE", help="Short category label.")
    parser.add_argument("--theme", choices=("dark", "light"), default="dark", help="Social preview palette variant.")
    parser.add_argument("--render-png", action="store_true", help="Render social-preview.png via local headless Chrome/Edge.")
    args = parser.parse_args(argv)

    result = build_previews(
        repo_root=Path(args.repo).resolve(),
        out_dir=Path(args.out_dir).resolve(),
        title=args.title,
        tagline=args.tagline,
        command=args.command,
        badge=args.badge,
        theme=args.theme,
        render_png=args.render_png,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
