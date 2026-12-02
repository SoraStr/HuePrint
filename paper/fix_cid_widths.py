#!/usr/bin/env python3
"""Expand implicit /DW widths in CIDFontType2 fonts into explicit /W arrays.

Why this exists:
`xdvipdfmx` (inside Tectonic) compresses CIDFont `/W` arrays by setting `/DW` to
the modal glyph width (e.g., `/DW 244` for Arabic `Arial.ttf`, where initial and
medial contextual glyphs `بـ`, `تـ`, `ثـ`, `نـ`, `يـ` have width 244) and omitting
every glyph whose width equals `/DW`. Downstream PDF stampers such as Aspose.PDF
(used by IEEE Research Exchange / Atypon ReX) attempt to back-fill omitted CIDs
via Unicode `cmap`; for unmapped OpenType GSUB positional glyphs, Aspose falls
back to `1000` instead of `/DW`, stretching Arabic letters 4x and causing line
overflows and overlaps.

Writing explicit `[0 [w_0 ... w_{N-1}]]` widths from `hmtx` and setting
`/DW 1000` preserves exact glyph metrics in all viewers while preventing Aspose
from substituting `1000` for omitted CIDs.
"""
from __future__ import annotations

import re
import struct
import sys
import zlib
from pathlib import Path


def _parse_w_array(w_bytes: bytes) -> dict[int, int]:
    out: dict[int, int] = {}
    body = w_bytes.strip()
    if body.startswith(b"[") and body.endswith(b"]"):
        body = body[1:-1]
    tokens = re.findall(r"\[|\]|-?\d+(?:\.\d+)?", body.decode("ascii"))
    i = 0
    while i < len(tokens):
        start_cid = int(tokens[i])
        i += 1
        if tokens[i] == "[":
            i += 1
            cid = start_cid
            while tokens[i] != "]":
                out[cid] = round(float(tokens[i]))
                cid += 1
                i += 1
            i += 1
        else:
            end_cid = int(tokens[i])
            w = round(float(tokens[i + 1]))
            i += 2
            for cid in range(start_cid, end_cid + 1):
                out[cid] = w
    return out


def _ttf_hmtx_widths(ttf: bytes) -> tuple[int, list[int]]:
    num_tables = struct.unpack(">H", ttf[4:6])[0]
    tables: dict[str, bytes] = {}
    for i in range(num_tables):
        tag, _, off, length = struct.unpack(">4sIII", ttf[12 + 16 * i : 28 + 16 * i])
        tables[tag.decode("latin1")] = ttf[off : off + length]
    upm = struct.unpack(">H", tables["head"][18:20])[0]
    nhm = struct.unpack(">H", tables["hhea"][34:36])[0]
    nglyphs = struct.unpack(">H", tables["maxp"][4:6])[0]
    hmtx = tables["hmtx"]
    widths = []
    for gid in range(nglyphs):
        idx = min(gid, nhm - 1)
        adv = struct.unpack(">H", hmtx[4 * idx : 4 * idx + 2])[0]
        widths.append(int(adv * 1000 / upm + 0.5))
    return nglyphs, widths


def expand_cidfont_type2_widths(pdf_path: Path) -> int:
    raw = pdf_path.read_bytes()
    m_sx = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", raw)
    if not m_sx:
        raise ValueError(f"Missing startxref in {pdf_path}")
    xref_off = int(m_sx.group(1))
    m_xh = re.match(
        rb"(\d+)\s+0\s+obj\s*<<(.*?)>>\s*stream\r?\n(.*?)\r?\nendstream",
        raw[xref_off:],
        re.S,
    )
    if not m_xh:
        # Already unpacked into classic xref table; check if any /DW != 1000 remains
        if not re.search(rb"/Subtype\s*/CIDFontType2(?s:.*?)>>", raw):
            return 0
        return 0

    xref_dict = m_xh.group(2)
    xref_data = zlib.decompress(m_xh.group(3))
    size = int(re.search(rb"/Size\s+(\d+)", xref_dict).group(1))
    w_spec = [int(x) for x in re.search(rb"/W\s*\[(\d+)\s+(\d+)\s+(\d+)\]", xref_dict).groups()]
    f1_len, f2_len, f3_len = w_spec
    stride = f1_len + f2_len + f3_len
    if len(xref_data) != size * stride:
        raise ValueError(f"Unexpected XRef stream size in {pdf_path}")

    entries: dict[int, tuple[int, int, int]] = {}
    for oid in range(size):
        base = oid * stride
        t = int.from_bytes(xref_data[base : base + f1_len], "big") if f1_len else 1
        f2 = int.from_bytes(xref_data[base + f1_len : base + f1_len + f2_len], "big")
        f3 = int.from_bytes(xref_data[base + f1_len + f2_len : base + stride], "big")
        entries[oid] = (t, f2, f3)

    def read_top_obj(oid: int) -> bytes:
        _, off, _ = entries[oid]
        m = re.match(rf"{oid}\s+0\s+obj\s*(.*?)\s*endobj".encode(), raw[off:], re.S)
        if not m:
            raise ValueError(f"Cannot parse object {oid} at offset {off}")
        return m.group(1)

    objstm_cache: dict[int, dict[int, bytes]] = {}

    def read_obj(oid: int) -> bytes:
        t, f2, _ = entries[oid]
        if t == 1:
            return read_top_obj(oid)
        if t == 2:
            if f2 not in objstm_cache:
                stm_raw = read_top_obj(f2)
                mh = re.match(rb"<<(.*?)>>\s*stream\r?\n(.*?)\r?\nendstream", stm_raw, re.S)
                if not mh:
                    raise ValueError(f"Invalid ObjStm {f2}")
                n = int(re.search(rb"/N\s+(\d+)", mh.group(1)).group(1))
                first = int(re.search(rb"/First\s+(\d+)", mh.group(1)).group(1))
                dec = zlib.decompress(mh.group(2))
                toks = dec[:first].split()
                pairs = [(int(toks[2 * i]), int(toks[2 * i + 1])) for i in range(n)]
                unpacked: dict[int, bytes] = {}
                for idx_p, (o_num, rel_off) in enumerate(pairs):
                    end = pairs[idx_p + 1][1] if idx_p + 1 < n else len(dec) - first
                    unpacked[o_num] = dec[first + rel_off : first + end].strip()
                objstm_cache[f2] = unpacked
            return objstm_cache[f2][oid]
        return b""

    live_objects: dict[int, bytes] = {}
    for oid in range(1, size):
        t, _, _ = entries[oid]
        if t == 0:
            continue
        ob = read_obj(oid)
        if t == 1 and re.match(rb"<<[^>]*?/Type\s*/(?:ObjStm|XRef)\b", ob):
            continue
        live_objects[oid] = ob

    patched_fonts = 0
    for oid, ob in list(live_objects.items()):
        if b"/Subtype/CIDFontType2" not in ob and b"/Subtype /CIDFontType2" not in ob:
            continue
        m_dw = re.search(rb"/DW\s+(\d+)", ob)
        m_w = re.search(rb"/W\s+(\d+)\s+0\s+R", ob)
        m_fd = re.search(rb"/FontDescriptor\s+(\d+)\s+0\s+R", ob)
        if not (m_dw and m_w and m_fd):
            continue
        dw = int(m_dw.group(1))
        if dw == 1000:
            continue
        w_id = int(m_w.group(1))
        fd_id = int(m_fd.group(1))
        fd_bytes = live_objects[fd_id]
        ff2_id = int(re.search(rb"/FontFile2\s+(\d+)\s+0\s+R", fd_bytes).group(1))
        ff2_obj = live_objects[ff2_id]
        m_ff2 = re.match(rb"<<(.*?)>>\s*stream\r?\n(.*?)\r?\nendstream", ff2_obj, re.S)
        ttf = zlib.decompress(m_ff2.group(2))
        nglyphs, hmtx_w = _ttf_hmtx_widths(ttf)
        existing_w = _parse_w_array(live_objects[w_id])
        full_widths = [str(existing_w.get(cid, hmtx_w[cid])) for cid in range(nglyphs)]
        live_objects[w_id] = f"[0 [{' '.join(full_widths)}]]".encode("ascii")
        live_objects[oid] = re.sub(rb"/DW\s+\d+", b"/DW 1000", ob, count=1)
        patched_fonts += 1

    if patched_fonts == 0:
        return 0

    root_ref = re.search(rb"/Root\s+(\d+\s+\d+\s+R)", xref_dict).group(1)
    info_m = re.search(rb"/Info\s+(\d+\s+\d+\s+R)", xref_dict)
    id_m = re.search(rb"/ID\s*(\[[^\]]+\])", xref_dict)

    max_oid = max(live_objects)
    new_size = max_oid + 1
    header_m = re.match(rb"%PDF-\d+\.\d+\r?\n(?:%[^\r\n]+\r?\n)?", raw)
    out_parts = [header_m.group(0) if header_m else b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n"]
    pos = len(out_parts[0])
    offsets: dict[int, int] = {}

    for oid in sorted(live_objects):
        offsets[oid] = pos
        chunk = f"{oid} 0 obj\n".encode("ascii") + live_objects[oid] + b"\nendobj\n"
        out_parts.append(chunk)
        pos += len(chunk)

    xref_pos = pos
    xref_lines = [f"xref\n0 {new_size}\n".encode("ascii"), b"0000000000 65535 f \n"]
    for oid in range(1, new_size):
        if oid in offsets:
            xref_lines.append(f"{offsets[oid]:010d} 00000 n \n".encode("ascii"))
        else:
            xref_lines.append(b"0000000000 65535 f \n")

    trailer_items = [f"/Size {new_size}".encode("ascii"), b"/Root " + root_ref]
    if info_m:
        trailer_items.append(b"/Info " + info_m.group(1))
    if id_m:
        trailer_items.append(b"/ID " + id_m.group(1))
    trailer = (
        b"trailer\n<<"
        + b" ".join(trailer_items)
        + f">>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    pdf_path.write_bytes(b"".join(out_parts + xref_lines + [trailer]))
    return patched_fonts


def main() -> None:
    targets = [Path(p) for p in sys.argv[1:]] or [
        Path(__file__).resolve().parent / "supplement" / "main.pdf"
    ]
    for path in targets:
        n = expand_cidfont_type2_widths(path)
        print(f"Expanded explicit CID /W widths in {n} CIDFontType2 font(s): {path}")


if __name__ == "__main__":
    main()
