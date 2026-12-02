#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline local execution; zero network calls.
"""
Build, split-sign, self-attest, compress, and package Sec_Appl.pdf (%PDF-1.4, <4.5 MB)
and Quicksand-Montserrat standalone External Proof PDFs for dss.cic.gov.in and State Information Commissions.
"""

import argparse
import base64
import hashlib
import html
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vector_engine  # noqa: E402

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None
    ImageOps = None

try:
    import pypdf
    from pypdf import Transformation
except ImportError:
    pypdf = None
    Transformation = None

try:
    import pypdfium2 as pdfium
except ImportError:
    pdfium = None

try:
    import weasyprint
except ImportError:
    weasyprint = None

A4_W_PT = 595.28
A4_H_PT = 841.89
DEFAULT_MAX_BYTES = 4500000
PLACEHOLDER_NAMES = {
    "appellant name", "applicant name", "your name", "full name",
    "<applicant_name>", "<applicant name>", "<applicant full name>", "<appellant_name>",
}


def sha256_prefix(file_path: Path, length: int = 12) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:length]


def flatten_signature_to_data_uri(sig_path: Path, max_px: int = 720) -> str:
    """Convert light paper pixels around ink into transparent alpha PNG data URI."""
    if not sig_path.exists():
        raise FileNotFoundError(f"Signature file not found: {sig_path}")

    if Image is None:
        raw = sig_path.read_bytes()
        ext = sig_path.suffix.lower().lstrip(".") or "png"
        if ext == "jpg":
            ext = "jpeg"
        return f"data:image/{ext};base64,{base64.b64encode(raw).decode('ascii')}"

    opened = Image.open(sig_path)
    if ImageOps is not None:
        opened = ImageOps.exif_transpose(opened)
    img = opened.convert("RGBA")
    if max(img.size) > max_px:
        img.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)

    pixels = list(img.get_flattened_data()) if hasattr(img, "get_flattened_data") else list(img.getdata())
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
            cleaned.append((max(0, int(r * 0.75)), max(0, int(g * 0.75)), max(0, int(b * 0.75)), alpha))
        else:
            cleaned.append((r, g, b, a))

    img.putdata(cleaned)
    bbox = img.getbbox()
    if bbox:
        pad = 6
        img = img.crop((
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(img.width, bbox[2] + pad),
            min(img.height, bbox[3] + pad),
        ))

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}"


def inject_signature_html(html_text: str, sig_data_uri: str | None) -> str:
    tag = (
        f'<img class="sig-img" src="{sig_data_uri}" alt="Appellant Signature" />'
        if sig_data_uri
        else '<div style="height: 34px; border-bottom: 1px solid #111111; width: 170px; margin: 6px 0 2px auto;"></div>'
    )
    out = html_text
    if "{{SIGNATURE_IMG_TAG}}" in out:
        out = out.replace("{{SIGNATURE_IMG_TAG}}", tag)
    optional_defaults = {
        "{{APPELLANT_PARENT_CLAUSE}}": ", Citizen of India",
        "{{APPELLANT_ADDRESS_PUBLIC}}": "Residential / Service Address on Record",
        "{{APPELLANT_CITY}}": "Place on Record",
        "{{BSA_TIMESTAMP_IST}}": "24-Hr IST at execution",
        "{{BSA_DEVICE_INFO}}": "Personal Workstation / Mobile Device owned, maintained, and operated by appellant | Hash Algorithm: SHA-256 (checksums listed in Schedule)",
        "{{SCHEDULE_ROWS}}": "",
    }
    for key, val in optional_defaults.items():
        if key in out:
            out = out.replace(key, val)
    return out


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
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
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
        user_data_dir = tempfile.mkdtemp(prefix="sa_chrome_")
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

    raise RuntimeError("No HTML-to-PDF backend found (install weasyprint or Chrome/Chromium/Edge).")


def image_to_a4_pdf(image_path: Path, out_pdf: Path, max_px: int = 1650, quality: int = 84) -> None:
    if Image is None:
        raise RuntimeError(f"Pillow is required to convert image exhibit {image_path.name} to PDF.")
    opened = Image.open(image_path)
    if ImageOps is not None:
        opened = ImageOps.exif_transpose(opened)
    img = opened.convert("RGB")
    if max(img.size) > max_px:
        img.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)

    canvas_w, canvas_h = 1240, 1754
    margin = 48
    img_copy = img.copy()
    img_copy.thumbnail((canvas_w - 2 * margin, canvas_h - 210), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    canvas.paste(img_copy, ((canvas_w - img_copy.width) // 2, 32))
    canvas.save(out_pdf, format="PDF", resolution=150.0, quality=quality)


def build_self_attest_stamp_pdf(
    work_dir: Path,
    sig_data_uri: str | None,
    signer_name: str,
    filing_date: str,
    exhibit_label: str = "",
) -> Path:
    """Create a bottom-margin opaque-strip A4 Portrait overlay stamping Self-Attested + Signature + Name + Date."""
    sig_tag = (
        f'<img src="{sig_data_uri}" style="max-height:24pt; max-width:120pt; object-fit:contain; display:block; margin-left:auto; margin-bottom:2pt;" />'
        if sig_data_uri
        else '<div style="height:20pt; width:110pt; border-bottom:0.8pt solid #111; margin-left:auto; margin-bottom:2pt;"></div>'
    )
    safe_name = html.escape(signer_name)
    safe_date = html.escape(filing_date)
    safe_label = html.escape(exhibit_label)
    stamp_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  html, body {{
    margin: 0; padding: 0; width: 210mm; height: 297mm;
    background: transparent !important;
    font-family: 'Times New Roman', 'Liberation Serif', Georgia, serif;
    color: #000000;
  }}
  .footer-band {{
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    height: 74pt;
    padding: 6pt 16mm 5.5mm 16mm;
    box-sizing: border-box;
    background: #FFFFFF;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    font-size: 8.5pt;
    line-height: 1.25;
  }}
  .footer-inner {{
    width: 100%;
    border-top: 0.75pt solid #4B5563;
    padding-top: 4pt;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
  }}
  .left-meta {{ text-align: left; color: #374151; }}
  .right-stamp {{ text-align: right; }}
</style>
</head>
<body>
  <div class="footer-band">
    <div class="footer-inner">
      <div class="left-meta">{safe_label}</div>
      <div class="right-stamp">
        <div style="font-weight:700; text-transform:uppercase; letter-spacing:0.3px;">Self-Attested</div>
        {sig_tag}
        <div><strong>{safe_name}</strong> | Date: {safe_date}</div>
      </div>
    </div>
  </div>
</body>
</html>"""
    token = abs(hash((exhibit_label, signer_name, filing_date))) % 99999
    html_file = work_dir / f"stamp_{token}.html"
    pdf_file = work_dir / f"stamp_{token}.pdf"
    html_file.write_text(stamp_html, encoding="utf-8")
    compile_html_to_pdf(html_file, pdf_file)
    return pdf_file


def scale_and_stamp_part2_page(src_page, stamp_page) -> object:
    """Normalize any external proof page to upright A4 Portrait and stamp opaque footer ON TOP."""
    dest = pypdf.PageObject.create_blank_page(width=A4_W_PT, height=A4_H_PT)

    box = src_page.cropbox if src_page.cropbox else src_page.mediabox
    src_left = float(box.left)
    src_bottom = float(box.bottom)
    src_w = float(box.width)
    src_h = float(box.height)
    rot = (int(src_page.get("/Rotate", 0)) or 0) % 360

    side_margin = 16.0
    top_margin = 14.0
    bottom_reserved = 80.0
    avail_w = A4_W_PT - 2.0 * side_margin
    avail_h = A4_H_PT - top_margin - bottom_reserved

    eff_w, eff_h = (src_h, src_w) if rot in (90, 270) else (src_w, src_h)
    scale = min(avail_w / max(eff_w, 1.0), avail_h / max(eff_h, 1.0), 0.90)
    scaled_w = eff_w * scale
    scaled_h = eff_h * scale
    tx = (A4_W_PT - scaled_w) / 2.0
    ty = A4_H_PT - top_margin - scaled_h

    tr = Transformation().translate(-src_left, -src_bottom)
    if rot == 90:
        tr = tr.rotate(-90).translate(0, src_w)
    elif rot == 180:
        tr = tr.rotate(180).translate(src_w, src_h)
    elif rot == 270:
        tr = tr.rotate(90).translate(src_h, 0)
    tr = tr.scale(scale, scale).translate(tx, ty)

    dest.merge_transformed_page(src_page, tr, over=True)
    dest.merge_page(stamp_page, over=True)
    return dest


def write_strict_pdf14(writer, out_pdf: Path) -> int:
    """Write clean %PDF-1.4 output with zero /ObjStm, zero /XRef, and zero encryption."""
    writer.pdf_header = "%PDF-1.4"
    for pg in writer.pages:
        try:
            pg.compress_content_streams()
        except Exception:
            pass
    if hasattr(writer, "compress_identical_objects"):
        try:
            writer.compress_identical_objects()
        except Exception as exc:
            if isinstance(exc, TypeError) or exc.__class__.__name__ == "DeprecationError":
                raise
            print(f"Warning: compress_identical_objects skipped: {exc}", file=sys.stderr)

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with open(out_pdf, "wb") as fp:
        writer.write(fp)

    raw = out_pdf.read_bytes()
    if not raw.startswith(b"%PDF-1.4"):
        first_nl = raw.find(b"\n")
        if first_nl != -1 and raw.startswith(b"%PDF-"):
            raw = b"%PDF-1.4" + raw[first_nl:]
            out_pdf.write_bytes(raw)
    return len(raw)


def deduplicate_proofs(
    proof_paths: list[Path],
    work_dir: Path,
    allow_missing: bool = False,
) -> tuple[list[dict], list[dict]]:
    seen_hashes: dict[str, str] = {}
    included: list[dict] = []
    skipped: list[dict] = []

    for idx, src in enumerate(proof_paths, 1):
        if not src.exists():
            if not allow_missing:
                raise FileNotFoundError(f"Explicit external proof file not found: {src}")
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
            pdf_path = work_dir / f"proof_img_{idx:02d}_{src.stem[:20]}.pdf"
            image_to_a4_pdf(src, pdf_path)
        else:
            skipped.append({"file": src.name, "sha256": digest, "reason": f"unsupported_extension:{ext}"})
            continue

        page_count = 0
        if pypdf is not None:
            try:
                page_count = len(pypdf.PdfReader(str(pdf_path)).pages)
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


def render_previews(pdf_path: Path, preview_dir: Path, max_pages: int = 8) -> list[str]:
    if pdfium is None:
        return ["WARNING: pypdfium2 not installed; PNG preview generation skipped"]
    preview_dir.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(str(pdf_path))
    written = []
    for i in range(min(len(doc), max_pages)):
        pil_img = doc[i].render(scale=2.0).to_pil()
        out_png = preview_dir / f"{pdf_path.stem}_page_{i + 1}.png"
        pil_img.save(out_png)
        written.append(str(out_png))
    doc.close()
    return written


def check_pdf14_integrity(pdf_path: Path, part1_pages: int) -> dict:
    raw = pdf_path.read_bytes()
    header_line = raw.splitlines()[0].decode("latin-1", errors="ignore") if raw else ""
    info = {
        "bytes": len(raw),
        "header": header_line,
        "is_pdf_1_4": raw.startswith(b"%PDF-1.4"),
        "has_objstm": b"/ObjStm" in raw,
        "has_xref_stream": b"/XRef" in raw,
        "is_encrypted": b"/Encrypt" in raw,
        "total_pages": 0,
        "part1_pages": part1_pages,
        "part2_pages": 0,
        "portrait_violations": [],
        "part1_self_attest_violations": [],
        "part2_missing_self_attest": [],
    }
    if pypdf is None:
        return info

    reader = pypdf.PdfReader(str(pdf_path))
    info["total_pages"] = len(reader.pages)
    info["part2_pages"] = max(0, len(reader.pages) - part1_pages)
    for idx, pg in enumerate(reader.pages, 1):
        w = float(pg.mediabox.width)
        h = float(pg.mediabox.height)
        rot = int(pg.get("/Rotate", 0)) or 0
        if w > h or rot != 0:
            info["portrait_violations"].append({"page": idx, "width": w, "height": h, "rotate": rot})
        txt = pg.extract_text() or ""
        if idx <= part1_pages:
            if "self-attested" in txt.lower() or "self attested" in txt.lower():
                info["part1_self_attest_violations"].append(idx)
        else:
            if "self-attested" not in txt.lower():
                info["part2_missing_self_attest"].append(idx)
    return info


def main() -> int:
    parser = argparse.ArgumentParser(description="Build CIC/SIC Second Appeal Sec_Appl.pdf (%PDF-1.4) or standalone proof PDF.")
    parser.add_argument("--mode", choices=["assemble", "build-proof"], default="assemble")
    parser.add_argument("--part1-html", help="HTML file for Part 1 main petition (or proof HTML for build-proof).")
    parser.add_argument("--html", help="Alias for --part1-html.")
    parser.add_argument("--signature", help="Path to user handwritten signature image.")
    parser.add_argument("--signer-name", default="", help="Appellant legal name stamped on Part 2 self-attestations.")
    parser.add_argument("--filing-date", default="", help="Filing date DD/MM/YYYY stamped on Part 2 self-attestations.")
    parser.add_argument(
        "--stamp-rule-label",
        default="Part 2 - External Supporting Proof | Rule 8, RTI Rules, 2012",
        help="Left footer label stamped on Part 2 pages (use State RTI Rules label for SIC filings).",
    )
    parser.add_argument("--external-proofs", nargs="*", default=[], help="Ordered list of external Part 2 proof PDFs/images.")
    parser.add_argument("--allow-missing-proofs", action="store_true", help="Skip nonexistent proof files instead of failing.")
    parser.add_argument("--out", required=True, help="Output PDF path (Sec_Appl.pdf recommended).")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES, help="Max PDF size in bytes (default 4500000).")
    parser.add_argument("--preview-dir", help="Optional folder for 2x page PNG previews.")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary to stdout.")
    args = parser.parse_args()

    html_src = args.part1_html or args.html
    if not html_src:
        print("Error: --part1-html (or --html) is required.", file=sys.stderr)
        return 2

    html_path = Path(html_src)
    if not html_path.exists():
        print(f"Error: HTML file not found: {html_path}", file=sys.stderr)
        return 2

    if args.signature and not Path(args.signature).exists():
        print(f"Error: Signature file not found: {args.signature}", file=sys.stderr)
        return 2

    if args.mode == "assemble" and args.external_proofs:
        s_name = args.signer_name.strip()
        f_date = args.filing_date.strip()
        if not s_name or s_name.lower() in PLACEHOLDER_NAMES or not f_date or "DD/MM" in f_date.upper():
            print("Error: --signer-name and --filing-date (DD/MM/YYYY) must be concrete values when Part 2 external proofs are attached.", file=sys.stderr)
            return 2

    if pypdf is None:
        print("Error: pypdf is required to enforce strict %PDF-1.4 structure and split-signature assembly.", file=sys.stderr)
        return 2

    out_pdf = Path(args.out)
    sig_uri = flatten_signature_to_data_uri(Path(args.signature)) if args.signature else None

    with tempfile.TemporaryDirectory(prefix="sa_build_") as tmp:
        work_dir = Path(tmp)
        prepared_html = work_dir / html_path.name
        prepared_html.write_text(
            inject_signature_html(html_path.read_text(encoding="utf-8"), sig_uri),
            encoding="utf-8",
        )
        part1_pdf = work_dir / "part1_front.pdf"
        engine = compile_html_to_pdf(prepared_html, part1_pdf)

        if args.mode == "build-proof":
            reader = pypdf.PdfReader(str(part1_pdf))
            writer = pypdf.PdfWriter()
            for pg in reader.pages:
                writer.add_page(pg)
            write_strict_pdf14(writer, out_pdf)
            page_count = len(reader.pages)
            vector_engine.compress_to_budget(out_pdf, max_bytes=args.max_bytes, force_pdf14=True, front_pages=page_count)
            bytes_written = out_pdf.stat().st_size
            integrity = check_pdf14_integrity(out_pdf, part1_pages=page_count)
            previews = render_previews(out_pdf, Path(args.preview_dir)) if args.preview_dir else []
            valid_14 = integrity["is_pdf_1_4"] and not integrity["has_objstm"] and not integrity["has_xref_stream"] and not integrity["is_encrypted"]
            within_limit = bytes_written <= args.max_bytes
            report = {
                "mode": "build-proof",
                "output_pdf": str(out_pdf),
                "bytes": bytes_written,
                "max_bytes": args.max_bytes,
                "within_size_limit": within_limit,
                "pages": page_count,
                "engine": engine,
                "sha256_prefix": sha256_prefix(out_pdf, 12),
                "integrity": integrity,
                "previews": previews,
            }
            print(json.dumps(report, indent=2) if args.json else f"Proof PDF built: {out_pdf} ({bytes_written} bytes | {integrity['header']})")
            return 0 if (valid_14 and within_limit) else 1

        part1_reader = pypdf.PdfReader(str(part1_pdf))
        part1_pages = len(part1_reader.pages)
        proof_paths = [Path(p) for p in args.external_proofs]
        try:
            included, skipped = deduplicate_proofs(proof_paths, work_dir, allow_missing=args.allow_missing_proofs)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 2

        writer = pypdf.PdfWriter()
        for pg in part1_reader.pages:
            writer.add_page(pg)

        manifest = []
        if included:
            stamp_pdf = build_self_attest_stamp_pdf(
                work_dir,
                sig_uri,
                args.signer_name.strip(),
                args.filing_date.strip(),
                args.stamp_rule_label,
            )
            stamp_page = pypdf.PdfReader(str(stamp_pdf)).pages[0]
            page_cursor = part1_pages + 1
            for ex_idx, item in enumerate(included, 1):
                ex_reader = pypdf.PdfReader(item["pdf_path"])
                ex_total = len(ex_reader.pages)
                start_pg = page_cursor
                for src_pg in ex_reader.pages:
                    writer.add_page(scale_and_stamp_part2_page(src_pg, stamp_page))
                    page_cursor += 1
                manifest.append({
                    "exhibit_id": f"P-{ex_idx:02d}",
                    "name": item["name"],
                    "sha256": item["sha256"],
                    "start_page": start_pg,
                    "end_page": page_cursor - 1,
                    "page_count": ex_total,
                })

        size_bytes = write_strict_pdf14(writer, out_pdf)
        vector_engine.compress_to_budget(out_pdf, max_bytes=args.max_bytes, force_pdf14=True, front_pages=part1_pages)
        size_bytes = out_pdf.stat().st_size

        if size_bytes > args.max_bytes and Image is not None and included:
            for max_dim, quality in [(1400, 76), (1200, 68), (1000, 58)]:
                r_in = pypdf.PdfReader(str(out_pdf))
                w_out = pypdf.PdfWriter()
                for idx, pg in enumerate(r_in.pages):
                    if idx >= part1_pages:
                        for img_obj in getattr(pg, "images", []):
                            try:
                                if len(img_obj.data) < 32768:
                                    continue
                                raw_img = Image.open(io.BytesIO(img_obj.data))
                                if raw_img.mode in ("RGBA", "LA", "PA") or (raw_img.mode == "P" and "transparency" in raw_img.info):
                                    continue
                                pil_img = raw_img.convert("RGB")
                                if max(pil_img.size) > max_dim:
                                    pil_img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                                buf = io.BytesIO()
                                pil_img.save(buf, format="JPEG", quality=quality, optimize=True)
                                if len(buf.getvalue()) < len(img_obj.data):
                                    img_obj.replace(Image.open(buf))
                            except Exception:
                                pass
                    w_out.add_page(pg)
                size_bytes = write_strict_pdf14(w_out, out_pdf)
                vector_engine.compress_to_budget(out_pdf, max_bytes=args.max_bytes, force_pdf14=True, front_pages=part1_pages)
                size_bytes = out_pdf.stat().st_size
                if size_bytes <= args.max_bytes:
                    break

        integrity = check_pdf14_integrity(out_pdf, part1_pages)
        previews = render_previews(out_pdf, Path(args.preview_dir)) if args.preview_dir else []
        report = {
            "mode": "assemble",
            "output_pdf": str(out_pdf),
            "bytes": size_bytes,
            "max_bytes": args.max_bytes,
            "within_size_limit": size_bytes <= args.max_bytes,
            "engine": engine,
            "sha256_prefix": sha256_prefix(out_pdf, 12),
            "part1_pages": part1_pages,
            "part2_manifest": manifest,
            "included_proofs": included,
            "skipped_proofs": skipped,
            "integrity": integrity,
            "previews": previews,
        }
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(
                f"Sec_Appl.pdf built: {out_pdf} | {size_bytes} bytes "
                f"| header={integrity['header']} | Part 1 pages=1..{part1_pages} | Part 2 pages={integrity['part2_pages']}"
            )

        if (
            not integrity["is_pdf_1_4"]
            or integrity["has_objstm"]
            or integrity["has_xref_stream"]
            or integrity["is_encrypted"]
            or size_bytes > args.max_bytes
        ):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
