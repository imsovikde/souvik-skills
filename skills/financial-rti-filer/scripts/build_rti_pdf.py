#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline local execution; zero outbound network calls.
"""Build, sign, merge, verify, and compress under-1-MB RTI and First Appeal PDFs."""

import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import pypdfium2 as pdfium
except ImportError:
    pdfium = None

try:
    import weasyprint
except ImportError:
    weasyprint = None

FLOWING_PAGE_THRESHOLD = 0.85
FINAL_PAGE_THRESHOLD = 0.25
WHITE_TOL = 245
MARGIN_BUFFER_MM = 25.0
PAGE_HEIGHT_MM = 297.0
A4_W_PT = 595.28
A4_H_PT = 841.89


def sha256_prefix(file_path: Path, length: int = 12) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:length]


def flatten_signature_to_data_uri(sig_path: Path) -> str:
    """Strip off-white paper background so handwritten ink embeds cleanly on white pages."""
    if not sig_path.exists():
        raise FileNotFoundError(f"Signature file not found: {sig_path}")

    if Image is None:
        raw = sig_path.read_bytes()
        ext = sig_path.suffix.lower().lstrip(".") or "png"
        if ext == "jpg":
            ext = "jpeg"
        return f"data:image/{ext};base64,{base64.b64encode(raw).decode('ascii')}"

    img = Image.open(sig_path).convert("RGBA")
    pixels = img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata()
    cleaned = []
    for r, g, b, a in pixels:
        if a == 0:
            cleaned.append((255, 255, 255, 0))
            continue
        lum = (r * 299 + g * 587 + b * 114) / 1000.0
        spread = max(r, g, b) - min(r, g, b)
        if lum >= 218 and spread < 30:
            cleaned.append((r, g, b, 0))
        elif lum >= 175 and spread < 26:
            alpha = max(0, min(255, int((218 - lum) * (255.0 / 43.0))))
            dark_r = max(0, int(r * 0.75))
            dark_g = max(0, int(g * 0.75))
            dark_b = max(0, int(b * 0.75))
            cleaned.append((dark_r, dark_g, dark_b, alpha))
        else:
            cleaned.append((r, g, b, a))

    img.putdata(cleaned)
    bbox = img.getbbox()
    if bbox:
        pad = 6
        crop_box = (
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(img.width, bbox[2] + pad),
            min(img.height, bbox[3] + pad),
        )
        img = img.crop(crop_box)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def inject_signature_html(html_text: str, sig_data_uri: str | None) -> str:
    tag = (
        f'<img class="sig-img" src="{sig_data_uri}" alt="Applicant Signature" />'
        if sig_data_uri
        else '<div style="height: 34px; border-bottom: 1px solid #9CA3AF; width: 180px; margin: 6px 0;"></div>'
    )
    if "{{SIGNATURE_IMG_TAG}}" in html_text:
        return html_text.replace("{{SIGNATURE_IMG_TAG}}", tag)
    return html_text


def find_browser_executable() -> str | None:
    candidates = [
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("chrome"),
        shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for cand in candidates:
        if cand and os.path.exists(cand):
            return cand
    return None


def compile_html_to_pdf(html_path: Path, out_pdf: Path) -> str:
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    if weasyprint is not None:
        weasyprint.HTML(filename=str(html_path)).write_pdf(str(out_pdf))
        return "weasyprint"

    browser = find_browser_executable()
    if browser:
        user_data_dir = tempfile.mkdtemp(prefix="rti_chrome_")
        try:
            cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--allow-file-access-from-files",
                "--no-pdf-header-footer",
                f"--user-data-dir={user_data_dir}",
                f"--print-to-pdf={str(out_pdf.resolve())}",
                html_path.resolve().as_uri(),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if proc.returncode == 0 and out_pdf.exists() and out_pdf.stat().st_size > 0:
                return f"headless-browser:{Path(browser).name}"
            raise RuntimeError(f"Browser PDF print failed (rc={proc.returncode}): {proc.stderr[:300]}")
        finally:
            shutil.rmtree(user_data_dir, ignore_errors=True)

    raise RuntimeError(
        "No HTML-to-PDF backend found (install weasyprint or ensure Chrome/Chromium/Edge is installed)."
    )


def image_to_a4_pdf(image_path: Path, out_pdf: Path, max_px: int = 1650, quality: int = 82) -> None:
    if Image is None:
        raise RuntimeError(f"Pillow is required to convert image exhibit {image_path.name} to PDF.")
    img = Image.open(image_path).convert("RGB")
    if max(img.size) > max_px:
        img.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)

    # Fit inside A4 portrait canvas at 150 DPI equivalent (1240 x 1754)
    canvas_w, canvas_h = 1240, 1754
    margin = 48
    img_copy = img.copy()
    img_copy.thumbnail((canvas_w - 2 * margin, canvas_h - 2 * margin), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    x = (canvas_w - img_copy.width) // 2
    y = margin
    canvas.paste(img_copy, (x, y))
    canvas.save(out_pdf, format="PDF", resolution=150.0, quality=quality)


def deduplicate_exhibits(exhibit_paths: list[Path], work_dir: Path) -> tuple[list[dict], list[dict]]:
    seen_hashes: dict[str, str] = {}
    included: list[dict] = []
    skipped: list[dict] = []

    for idx, src in enumerate(exhibit_paths, 1):
        if not src.exists():
            skipped.append({"file": str(src), "reason": "file_not_found"})
            continue
        digest = sha256_prefix(src, 12)
        if digest in seen_hashes:
            skipped.append({"file": src.name, "sha256": digest, "reason": f"duplicate_of:{seen_hashes[digest]}"})
            continue
        seen_hashes[digest] = src.name

        ext = src.suffix.lower()
        if ext == ".pdf":
            pdf_path = src
        elif ext in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
            pdf_path = work_dir / f"ex_img_{idx:02d}_{src.stem[:20]}.pdf"
            image_to_a4_pdf(src, pdf_path)
        else:
            skipped.append({"file": src.name, "sha256": digest, "reason": f"unsupported_extension:{ext}"})
            continue

        page_count = 0
        if pypdf is not None:
            try:
                reader = pypdf.PdfReader(str(pdf_path))
                page_count = len(reader.pages)
            except Exception as exc:
                skipped.append({"file": src.name, "sha256": digest, "reason": f"unreadable_pdf:{exc}"})
                continue
        if page_count == 0 and pypdf is not None:
            skipped.append({"file": src.name, "sha256": digest, "reason": "zero_pages"})
            continue

        included.append({
            "source": str(src),
            "name": src.name,
            "pdf_path": str(pdf_path),
            "sha256": digest,
            "pages": page_count,
        })
    return included, skipped


def _compress_identical_objects(writer) -> None:
    """Deduplicate identical PDF objects; re-raise API errors so size-budget compression cannot fail silently."""
    if not hasattr(writer, "compress_identical_objects"):
        return
    try:
        writer.compress_identical_objects()
    except Exception as exc:
        if isinstance(exc, TypeError) or exc.__class__.__name__ == "DeprecationError":
            raise
        print(f"Warning: compress_identical_objects skipped: {exc}", file=sys.stderr)


def merge_and_fit_budget(
    front_pdf: Path,
    exhibit_items: list[dict],
    out_pdf: Path,
    max_bytes: int = 950000,
) -> dict:
    if pypdf is None:
        if not exhibit_items:
            shutil.copy2(front_pdf, out_pdf)
            return {"bytes": out_pdf.stat().st_size, "pages": None, "method": "copy_front_only"}
        raise RuntimeError("pypdf is required to merge exhibit PDFs.")

    writer = pypdf.PdfWriter()
    front_reader = pypdf.PdfReader(str(front_pdf))
    front_pages = len(front_reader.pages)
    for pg in front_reader.pages:
        writer.add_page(pg)

    page_cursor = front_pages + 1
    manifest = []
    for item in exhibit_items:
        ex_reader = pypdf.PdfReader(item["pdf_path"])
        start_pg = page_cursor
        for pg in ex_reader.pages:
            writer.add_page(pg)
            page_cursor += 1
        end_pg = page_cursor - 1
        manifest.append({
            "name": item["name"],
            "sha256": item["sha256"],
            "start_page": start_pg,
            "end_page": end_pg,
            "page_count": end_pg - start_pg + 1,
        })

    for pg in writer.pages:
        try:
            pg.compress_content_streams()
        except Exception:
            pass
    _compress_identical_objects(writer)

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with open(out_pdf, "wb") as fp:
        writer.write(fp)

    size_bytes = out_pdf.stat().st_size

    # If still over max_bytes, re-compress ONLY large embedded raster images on exhibit pages (never front matter)
    if size_bytes > max_bytes and Image is not None:
        for max_dim, quality in [(1400, 75), (1200, 65), (1000, 55)]:
            re_reader = pypdf.PdfReader(str(out_pdf))
            re_writer = pypdf.PdfWriter()
            for idx, pg in enumerate(re_reader.pages):
                if idx >= front_pages:
                    for img_obj in getattr(pg, "images", []):
                        try:
                            pil_img = Image.open(io.BytesIO(img_obj.data)).convert("RGB")
                            if max(pil_img.size) > max_dim:
                                pil_img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                            buf = io.BytesIO()
                            pil_img.save(buf, format="JPEG", quality=quality, optimize=True)
                            if len(buf.getvalue()) < len(img_obj.data):
                                img_obj.replace(Image.open(buf))
                        except Exception:
                            pass
                re_writer.add_page(pg)
            _compress_identical_objects(re_writer)
            with open(out_pdf, "wb") as fp:
                re_writer.write(fp)
            size_bytes = out_pdf.stat().st_size
            if size_bytes <= max_bytes:
                break

    qpdf_bin = shutil.which("qpdf")
    if qpdf_bin:
        tmp_qpdf = out_pdf.with_suffix(".qpdf.pdf")
        proc = subprocess.run(
            [qpdf_bin, "--object-streams=disable", "--force-version=1.4", str(out_pdf), str(tmp_qpdf)],
            capture_output=True,
        )
        if proc.returncode in (0, 3) and tmp_qpdf.exists():
            if tmp_qpdf.stat().st_size <= max_bytes or size_bytes > max_bytes:
                shutil.move(str(tmp_qpdf), str(out_pdf))
                size_bytes = out_pdf.stat().st_size
            else:
                tmp_qpdf.unlink(missing_ok=True)

    return {
        "bytes": size_bytes,
        "front_pages": front_pages,
        "total_pages": page_cursor - 1,
        "within_budget": size_bytes <= max_bytes,
        "exhibits": manifest,
    }


def measure_fill(img_path: Path, is_final: bool, is_single: bool) -> dict:
    if Image is None:
        return {"fill_pct": None, "threshold_pct": None, "ok": True}
    img = Image.open(img_path).convert("RGB")
    w, h = img.size
    px = img.load()
    scan_top = int(h * (MARGIN_BUFFER_MM / PAGE_HEIGHT_MM))
    scan_bottom = int(h * ((PAGE_HEIGHT_MM - MARGIN_BUFFER_MM) / PAGE_HEIGHT_MM))
    printable_h = max(1, scan_bottom - scan_top)
    threshold = FLOWING_PAGE_THRESHOLD if (is_single or not is_final) else FINAL_PAGE_THRESHOLD
    content_bottom = scan_top
    for y in range(scan_bottom, scan_top, -1):
        for x in range(int(w * 0.1), int(w * 0.9), 4):
            r, g, b = px[x, y]
            if r < WHITE_TOL or g < WHITE_TOL or b < WHITE_TOL:
                content_bottom = y
                break
        if content_bottom > scan_top:
            break
    fill_pct = max(0.0, (content_bottom - scan_top) / printable_h)
    return {
        "fill_pct": round(fill_pct * 100, 1),
        "threshold_pct": int(threshold * 100),
        "ok": fill_pct >= threshold,
    }


def render_previews(pdf_path: Path, preview_dir: Path, max_pages: int = 5) -> list[dict]:
    if pdfium is None or Image is None:
        return []
    preview_dir.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(str(pdf_path))
    total = len(doc)
    limit = min(total, max_pages)
    results = []
    for i in range(limit):
        out_img = preview_dir / f"{pdf_path.stem}_page_{i+1}.png"
        doc[i].render(scale=2).to_pil().save(out_img)
        fill = measure_fill(out_img, is_final=(i + 1 == total), is_single=(total == 1))
        results.append({"page": i + 1, "preview": str(out_img), **fill})
    doc.close()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile, sign, merge, and compress RTI/First Appeal PDF.")
    parser.add_argument("--html", required=True, help="Front-matter HTML file")
    parser.add_argument("--out", "-o", required=True, help="Final output PDF path (<=12 uppercase stem recommended)")
    parser.add_argument("--signature", help="Optional path to handwritten signature image (.jpg/.png)")
    parser.add_argument("--exhibits", nargs="*", default=[], help="Ordered list of exhibit PDFs/images")
    parser.add_argument("--max-bytes", type=int, default=950000, help="Hard byte limit (default 950000)")
    parser.add_argument("--preview-dir", help="Directory to save 2x PNG previews of front matter")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    html_src = Path(args.html)
    out_pdf = Path(args.out)
    if not html_src.exists():
        print(f"HTML file not found: {html_src}", file=sys.stderr)
        sys.exit(2)

    with tempfile.TemporaryDirectory(prefix="rti_build_") as tmp:
        work = Path(tmp)
        html_text = html_src.read_text(encoding="utf-8")
        sig_uri = flatten_signature_to_data_uri(Path(args.signature)) if args.signature else None
        rendered_html = inject_signature_html(html_text, sig_uri)
        staged_html = work / "front.html"
        staged_html.write_text(rendered_html, encoding="utf-8")

        front_pdf = work / "front.pdf"
        backend = compile_html_to_pdf(staged_html, front_pdf)

        ex_paths = [Path(p) for p in args.exhibits]
        included, skipped = deduplicate_exhibits(ex_paths, work)
        merge_info = merge_and_fit_budget(front_pdf, included, out_pdf, max_bytes=args.max_bytes)

        previews = []
        if args.preview_dir:
            front_count = merge_info.get("front_pages") or 5
            previews = render_previews(out_pdf, Path(args.preview_dir), max_pages=front_count)

    report = {
        "status": "PASS" if merge_info.get("within_budget", True) else "OVER_BUDGET",
        "backend": backend,
        "output_pdf": str(out_pdf.resolve()),
        "bytes": merge_info["bytes"],
        "max_bytes": args.max_bytes,
        "front_pages": merge_info.get("front_pages"),
        "total_pages": merge_info.get("total_pages"),
        "included_exhibits": merge_info.get("exhibits", []),
        "skipped_exhibits": skipped,
        "front_previews": previews,
    }
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"PDF: {report['output_pdf']} ({report['bytes']} bytes / {report['total_pages']} pages) [{report['status']}]")
        for sk in skipped:
            print(f"  Skipped exhibit: {sk['file']} ({sk['reason']})")
        for pv in previews:
            print(f"  Preview p.{pv['page']}: fill={pv['fill_pct']}% ok={pv['ok']} -> {pv['preview']}")

    sys.exit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
