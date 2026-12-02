#!/usr/bin/env python3
# GEMINI_OFFLINE_ADAPTER: Pure offline local execution; zero network calls.
"""
Bundled Vector PDF Engine for Universal RTI Skills.
Combines token-safe sub-pixel Bezier quantization (r2dec/r025/r05), optional FontTools
hinting table stripping, stream object deduplication, and qpdf version/stream normalization
to fit strict statutory portal ceilings without rasterizing substantive text.
"""

import io
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

try:
    import pypdf
    from pypdf.generic import DecodedStreamObject, NameObject
except ImportError:
    pypdf = None
    DecodedStreamObject = None
    NameObject = None

try:
    import pikepdf
except ImportError:
    pikepdf = None

try:
    from fontTools.ttLib import TTFont
except ImportError:
    TTFont = None


PATH_SEGMENT_RE = re.compile(
    rb"(?:(?:-?\d+(?:\.\d+)?\s+)+(?:m|l|c|v|y|re|h|f|F|f\*|b|B|b\*|B\*))\b"
)
FLOAT_TOKEN_RE = re.compile(rb"^-?\d+\.\d+$")


def quantize_token_bytes(token: bytes, mode: str = "r025") -> bytes:
    """Quantize floating-point path coordinate to sub-pixel grid without rounding to integers."""
    try:
        val = float(token)
    except ValueError:
        return token

    if mode == "r2dec":
        rounded = round(val, 2)
        if rounded == int(rounded):
            return str(int(rounded)).encode("ascii")
        return f"{rounded:.2f}".rstrip("0").rstrip(".").encode("ascii")
    if mode == "r025":
        rounded = round(val * 4.0) / 4.0
        if rounded == int(rounded):
            return str(int(rounded)).encode("ascii")
        return f"{rounded:.2f}".rstrip("0").rstrip(".").encode("ascii")
    if mode == "r05":
        rounded = round(val * 2.0) / 2.0
        if rounded == int(rounded):
            return str(int(rounded)).encode("ascii")
        return f"{rounded:.1f}".rstrip("0").rstrip(".").encode("ascii")
    return token


def _quantize_unquoted_chunk(chunk: bytes, mode: str) -> bytes:
    def repl(match: re.Match[bytes]) -> bytes:
        tokens = re.split(rb"(\s+)", match.group(0))
        out = []
        for tok in tokens:
            if FLOAT_TOKEN_RE.match(tok):
                out.append(quantize_token_bytes(tok, mode))
            else:
                out.append(tok)
        return b"".join(out)

    return PATH_SEGMENT_RE.sub(repl, chunk)


def quantize_content_stream(stream_bytes: bytes, mode: str = "r025") -> bytes:
    """Quantize path operator coordinates while skipping PDF literal/hex strings and inline images."""
    n = len(stream_bytes)
    out: list[bytes] = []
    plain_start = 0
    i = 0

    while i < n:
        ch = stream_bytes[i : i + 1]
        if ch == b"(":
            if i > plain_start:
                out.append(_quantize_unquoted_chunk(stream_bytes[plain_start:i], mode))
            depth = 1
            j = i + 1
            while j < n and depth > 0:
                c = stream_bytes[j : j + 1]
                if c == b"\\" and j + 1 < n:
                    j += 2
                    continue
                if c == b"(":
                    depth += 1
                elif c == b")":
                    depth -= 1
                j += 1
            out.append(stream_bytes[i:j])
            i = j
            plain_start = i
        elif ch == b"<" and stream_bytes[i : i + 2] != b"<<":
            if i > plain_start:
                out.append(_quantize_unquoted_chunk(stream_bytes[plain_start:i], mode))
            end = stream_bytes.find(b">", i + 1)
            j = (end + 1) if end != -1 else n
            out.append(stream_bytes[i:j])
            i = j
            plain_start = i
        elif (
            stream_bytes[i : i + 2] == b"BI"
            and (i == 0 or stream_bytes[i - 1 : i] in b" \t\r\n")
            and (i + 2 < n and stream_bytes[i + 2 : i + 3] in b" \t\r\n")
        ):
            if i > plain_start:
                out.append(_quantize_unquoted_chunk(stream_bytes[plain_start:i], mode))
            end_ei = re.search(rb"[\s\r\n]EI(?:\s|$)", stream_bytes[i + 2 :])
            j = (i + 2 + end_ei.end()) if end_ei else n
            out.append(stream_bytes[i:j])
            i = j
            plain_start = i
        else:
            i += 1

    if plain_start < n:
        out.append(_quantize_unquoted_chunk(stream_bytes[plain_start:], mode))
    return b"".join(out)


def strip_truetype_hinting_pikepdf(pdf_path: Path) -> int:
    """Strip redundant TrueType hinting tables from embedded /FontFile2 streams."""
    if pikepdf is None or TTFont is None:
        return 0

    stripped = 0
    drop_tables = ("cvt ", "fpgm", "prep", "hdmx", "VDMX", "LTSH", "PCLT")
    with pikepdf.open(str(pdf_path), allow_overwriting_input=True) as pdf:
        seen_objs = set()
        for page in pdf.pages:
            res = page.get("/Resources")
            if not res or "/Font" not in res:
                continue
            for font_ref in res["/Font"].values():
                font = font_ref.get_object() if hasattr(font_ref, "get_object") else font_ref
                fd = font.get("/FontDescriptor")
                if not fd:
                    continue
                ff2 = fd.get("/FontFile2")
                if not ff2:
                    continue
                objgen = getattr(ff2, "objgen", None)
                if objgen and objgen in seen_objs:
                    continue
                if objgen:
                    seen_objs.add(objgen)
                try:
                    raw = bytes(ff2.read_bytes())
                    tt = TTFont(io.BytesIO(raw))
                    changed = False
                    for tag in drop_tables:
                        if tag in tt:
                            del tt[tag]
                            changed = True
                    if changed:
                        out_buf = io.BytesIO()
                        tt.save(out_buf)
                        new_bytes = out_buf.getvalue()
                        if len(new_bytes) < len(raw):
                            ff2.write(new_bytes)
                            ff2["/Length1"] = len(new_bytes)
                            stripped += 1
                except Exception:
                    continue
        if stripped > 0:
            pdf.save(str(pdf_path))
    return stripped


def run_pdftocairo_subset(src_pdf: Path, dst_pdf: Path) -> bool:
    """Run Poppler pdftocairo -pdf to subset embedded fonts while keeping vector graphics."""
    bin_path = shutil.which("pdftocairo")
    if not bin_path:
        return False
    proc = subprocess.run([bin_path, "-pdf", str(src_pdf), str(dst_pdf)], capture_output=True)
    return proc.returncode == 0 and dst_pdf.exists() and dst_pdf.stat().st_size > 0


def run_qpdf_normalize(
    src_pdf: Path,
    dst_pdf: Path,
    force_pdf14: bool = False,
) -> bool:
    """Normalize streams/xrefs using qpdf (object streams off for strict %PDF-1.4)."""
    qpdf_bin = shutil.which("qpdf")
    if not qpdf_bin:
        return False
    cmd = [qpdf_bin]
    if force_pdf14:
        cmd.extend(["--object-streams=disable", "--force-version=1.4"])
    else:
        cmd.extend(["--object-streams=generate", "--compress-streams=y", "--recompress-flate", "--compression-level=9"])
    cmd.extend([str(src_pdf), str(dst_pdf)])
    proc = subprocess.run(cmd, capture_output=True)
    return proc.returncode in (0, 3) and dst_pdf.exists() and dst_pdf.stat().st_size > 0


def quantize_pdf_streams_pypdf(pdf_path: Path, skip_first_pages: int = 1, mode: str = "r025") -> bool:
    """Apply sub-pixel vector quantization to PDF pages via pikepdf or pypdf fallback."""
    if pikepdf is not None:
        with pikepdf.open(str(pdf_path), allow_overwriting_input=True) as pdf:
            changed = False
            for idx, page in enumerate(pdf.pages):
                page_mode = "r2dec" if idx < skip_first_pages else mode
                contents = page.get("/Contents")
                if not contents:
                    continue
                streams = contents if isinstance(contents, pikepdf.Array) else [contents]
                for st in streams:
                    try:
                        raw = bytes(st.read_bytes())
                        opt = quantize_content_stream(raw, page_mode)
                        if len(opt) < len(raw):
                            st.write(opt)
                            changed = True
                    except Exception:
                        continue
            if changed:
                pdf.save(str(pdf_path))
            return changed

    if pypdf is not None and DecodedStreamObject is not None:
        reader = pypdf.PdfReader(str(pdf_path))
        writer = pypdf.PdfWriter()
        changed = False
        for idx, page in enumerate(reader.pages):
            page_mode = "r2dec" if idx < skip_first_pages else mode
            try:
                content = page.get_contents()
                if content is not None:
                    raw = content.get_data()
                    opt = quantize_content_stream(raw, page_mode)
                    if len(opt) < len(raw):
                        new_stream = DecodedStreamObject()
                        new_stream.set_data(opt)
                        enc_stream = new_stream.flate_encode() if hasattr(new_stream, "flate_encode") else new_stream
                        page[NameObject("/Contents")] = enc_stream
                        changed = True
            except Exception:
                pass
            writer.add_page(page)
        if changed:
            if hasattr(writer, "compress_identical_objects"):
                try:
                    writer.compress_identical_objects()
                except Exception:
                    pass
            with open(pdf_path, "wb") as fp:
                writer.write(fp)
        return changed
    return False


def compress_to_budget(
    pdf_path: Path,
    max_bytes: int,
    force_pdf14: bool = False,
    front_pages: int = 1,
) -> dict:
    """Compress PDF cleanly while preserving vector typography and target version."""
    initial_size = pdf_path.stat().st_size
    methods: list[str] = []

    with tempfile.TemporaryDirectory(prefix="rti_vec_") as tmp:
        work = Path(tmp)
        candidate = work / "work.pdf"
        shutil.copy2(pdf_path, candidate)

        if initial_size > max_bytes:
            cairo_out = work / "cairo.pdf"
            if run_pdftocairo_subset(candidate, cairo_out) and cairo_out.stat().st_size < candidate.stat().st_size:
                shutil.copy2(cairo_out, candidate)
                methods.append("pdftocairo-subset")

        if candidate.stat().st_size > max_bytes:
            if strip_truetype_hinting_pikepdf(candidate) > 0:
                methods.append("fonttools-hint-strip")

        if candidate.stat().st_size > max_bytes:
            if quantize_pdf_streams_pypdf(candidate, skip_first_pages=front_pages, mode="r025"):
                methods.append("subpixel-quantize-r025")

        if candidate.stat().st_size > max_bytes:
            if quantize_pdf_streams_pypdf(candidate, skip_first_pages=front_pages, mode="r05"):
                methods.append("subpixel-quantize-r05")

        qpdf_out = work / "qpdf.pdf"
        if run_qpdf_normalize(candidate, qpdf_out, force_pdf14=force_pdf14):
            if force_pdf14 or qpdf_out.stat().st_size < candidate.stat().st_size:
                shutil.copy2(qpdf_out, candidate)
                methods.append("qpdf-pdf14" if force_pdf14 else "qpdf-object-streams")

        if force_pdf14 or candidate.stat().st_size <= initial_size:
            shutil.copy2(candidate, pdf_path)

    final_size = pdf_path.stat().st_size
    return {
        "initial_bytes": initial_size,
        "final_bytes": final_size,
        "within_budget": final_size <= max_bytes,
        "methods": methods,
    }
