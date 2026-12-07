"""Validate CUR frames and load/render all sizes with Windows without applying the theme."""

import ctypes
from ctypes import wintypes as wt
import json
import os
from pathlib import Path
import re
import struct
import tempfile

from PIL import Image, ImageDraw

from build_cursors import ROOT, MASTER_DIR, font


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wt.BOOL), ("xHotspot", wt.DWORD), ("yHotspot", wt.DWORD),
                ("hbmMask", wt.HANDLE), ("hbmColor", wt.HANDLE)]


class BITMAP(ctypes.Structure):
    _fields_ = [("bmType", wt.LONG), ("bmWidth", wt.LONG), ("bmHeight", wt.LONG),
                ("bmWidthBytes", wt.LONG), ("bmPlanes", wt.WORD), ("bmBitsPixel", wt.WORD),
                ("bmBits", ctypes.c_void_p)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


def windows_api():
    user = ctypes.WinDLL("user32", use_last_error=True)
    gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    signatures = [
        (user.LoadImageW, [wt.HANDLE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT], wt.HANDLE),
        (user.GetIconInfo, [wt.HANDLE, ctypes.POINTER(ICONINFO)], wt.BOOL),
        (user.DestroyCursor, [wt.HANDLE], wt.BOOL),
        (user.DrawIconEx, [wt.HDC, ctypes.c_int, ctypes.c_int, wt.HANDLE, ctypes.c_int, ctypes.c_int,
                           wt.UINT, wt.HBRUSH, wt.UINT], wt.BOOL),
        (gdi.GetObjectW, [wt.HANDLE, ctypes.c_int, ctypes.c_void_p], ctypes.c_int),
        (gdi.DeleteObject, [wt.HANDLE], wt.BOOL),
        (gdi.CreateCompatibleDC, [wt.HDC], wt.HDC),
        (gdi.DeleteDC, [wt.HDC], wt.BOOL),
        (gdi.CreateDIBSection, [wt.HDC, ctypes.POINTER(BITMAPINFOHEADER), wt.UINT,
                               ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD], wt.HANDLE),
        (gdi.SelectObject, [wt.HDC, wt.HANDLE], wt.HANDLE),
        (gdi.GdiFlush, [], wt.BOOL),
    ]
    for fn, args, result in signatures:
        fn.argtypes, fn.restype = args, result
    return user, gdi


def render(user, gdi, cursor, size, background):
    dc = gdi.CreateCompatibleDC(None)
    info = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), size, -size, 1, 32, 0, size * size * 4, 0, 0, 0, 0)
    bits = ctypes.c_void_p()
    bitmap = gdi.CreateDIBSection(dc, ctypes.byref(info), 0, ctypes.byref(bits), None, 0)
    if not dc or not bitmap or not bits.value:
        if bitmap:
            gdi.DeleteObject(bitmap)
        if dc:
            gdi.DeleteDC(dc)
        raise ctypes.WinError(ctypes.get_last_error())
    old = gdi.SelectObject(dc, bitmap)
    try:
        r, g, b = background
        ctypes.memmove(bits, bytes((b, g, r, 255)) * (size * size), size * size * 4)
        if not user.DrawIconEx(dc, 0, 0, cursor, size, size, 0, None, 3):
            raise ctypes.WinError(ctypes.get_last_error())
        gdi.GdiFlush()
        return Image.frombytes("RGBA", (size, size), ctypes.string_at(bits, size * size * 4), "raw", "BGRA").convert("RGB")
    finally:
        gdi.SelectObject(dc, old)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(dc)


def verify_frame_hotspot(user, gdi, payload, size, hx, hy):
    """Check the exact encoded hotspot without Windows selecting another CUR frame."""
    dimension = size if size < 256 else 0
    single = (struct.pack("<HHH", 0, 2, 1)
              + struct.pack("<BBBBHHII", dimension, dimension, 0, 0, hx, hy, len(payload), 22)
              + payload)
    # Use the project directory so restricted execution does not depend on TEMP access.
    with tempfile.NamedTemporaryFile(prefix=".verify-", suffix=".cur", dir=ROOT / "cursor_assets", delete=False) as output:
        path = Path(output.name)
        output.write(single)
    try:
        cursor = user.LoadImageW(None, str(path), 2, size, size, 0x10)
        if not cursor:
            raise ctypes.WinError(ctypes.get_last_error())
        info = ICONINFO()
        try:
            if not user.GetIconInfo(cursor, ctypes.byref(info)):
                raise ctypes.WinError(ctypes.get_last_error())
            assert not info.fIcon and (info.xHotspot, info.yHotspot) == (hx, hy), (size, hx, hy, info.xHotspot, info.yHotspot)
        finally:
            if info.hbmColor:
                gdi.DeleteObject(info.hbmColor)
            if info.hbmMask:
                gdi.DeleteObject(info.hbmMask)
            user.DestroyCursor(cursor)
    finally:
        path.unlink()


def verify():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    states, sizes = manifest["states"], manifest["static_cur_sizes"]
    assert len(states) == manifest["state_count"] == 17
    expected_keys = "Arrow Help AppStarting Wait Crosshair IBeam NWPen No SizeNS SizeWE SizeNWSE SizeNESW SizeAll UpArrow Hand Pin Person".split()
    assert [s["registry_key"] for s in states] == expected_keys
    assert set(p.name for p in ROOT.glob("*.cur")) == set(s["file"] for s in states)
    inf = (ROOT / "右键安装.inf").read_text(encoding="ascii")
    strings = inf.split("[Strings]", 1)[1]
    declared = set(re.findall(r"^(\w+)\s*=", strings, re.M))
    tokens = set(re.findall(r"%([^%]+)%", inf)) - {"10"}
    assert tokens <= declared, f"Unresolved INF strings: {tokens - declared}"
    assert inf.split("[Scheme.Cur]", 1)[1].split("[Strings]", 1)[0].count(".cur") == 17
    ps = (ROOT / "install-cursors.ps1").read_text(encoding="utf-8-sig")
    assert manifest["scheme_name"] in ps and manifest["scheme_name"] in inf
    pairs = re.findall(r'"(\w+)"\s*=\s*"([\w]+\.cur)"', ps)
    assert pairs == [(s["registry_key"], s["file"]) for s in states]
    user, gdi = windows_api() if os.name == "nt" else (None, None)
    board = Image.new("RGB", (1500, 1180), "#f2f0eb")
    draw = ImageDraw.Draw(board)
    draw.text((24, 20), "礼服小绅士 · Windows 实际渲染效果", font=font(38, True), fill="#302c29")
    draw.text((26, 78), "每组从左到右为 64 / 48 / 32 px · 浅色与深色背景 · 静态光标", font=font(20), fill="#6d665f")
    records, load_count = [], 0
    for n, state in enumerate(states):
        data = (ROOT / state["file"]).read_bytes()
        assert struct.unpack_from("<HHH", data) == (0, 2, len(sizes))
        expected_offset = 6 + len(sizes) * 16
        with Image.open(MASTER_DIR / state["master"]) as source:
            assert source.size == (1024, 1024) and source.mode == "RGBA"
            master = source.copy()
        checks = []
        x, y = (n % 5) * 300, 140 + (n // 5) * 250
        draw.text((x + 10, y), f"{n+1:02d}  {state['name_zh']}", font=font(22, True), fill="#302c29")
        for row, background in enumerate(((255, 255, 255), (38, 40, 45))):
            draw.rectangle((x + 8, y + 40 + row * 85, x + 291, y + 120 + row * 85), fill=background)
        for i, size in enumerate(sizes):
            w, h, palette, reserved, hx, hy, length, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
            assert (w or 256, h or 256, palette, reserved) == (size, size, 0, 0)
            assert offset == expected_offset and offset + length <= len(data)
            expected_offset += length
            assert (hx, hy) == tuple(round(p * size / 1024) for p in state["hotspot_1024"])
            assert 0 <= hx < size and 0 <= hy < size
            header = struct.unpack_from("<IiiHHIIiiII", data, offset)
            assert header[:6] == (40, size, size * 2, 1, 32, 0)
            stride = ((size + 31) // 32) * 4
            assert length == 40 + size * size * 4 + stride * size
            frame = Image.frombytes("RGBA", (size, size), data[offset + 40:offset + 40 + size * size * 4], "raw", "BGRA", 0, -1)
            assert frame.tobytes() == master.resize((size, size), Image.Resampling.LANCZOS).tobytes()
            mask = data[offset + 40 + size * size * 4:offset + length]
            alpha = frame.getchannel("A").tobytes()
            assert all(bool(mask[(size - 1 - yy) * stride + xx // 8] & (0x80 >> (xx % 8))) == (alpha[yy * size + xx] == 0)
                       for yy in range(size) for xx in range(size))
            if user:
                verify_frame_hotspot(user, gdi, data[offset:offset + length], size, hx, hy)
                cursor = user.LoadImageW(None, str(ROOT / state["file"]), 2, size, size, 0x10)
                if not cursor:
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    info = ICONINFO()
                    if not user.GetIconInfo(cursor, ctypes.byref(info)):
                        raise ctypes.WinError(ctypes.get_last_error())
                    try:
                        # Windows may rescale a different source frame in a multi-size CUR.
                        # The exact frame hotspot was checked above; native resampling may
                        # round either coordinate by one output pixel.
                        windows_hotspot = (info.xHotspot, info.yHotspot)
                        assert not info.fIcon and max(abs(a - b) for a, b in zip(windows_hotspot, (hx, hy))) <= 1, (state["file"], size, (hx, hy), windows_hotspot)
                        bitmap = BITMAP()
                        assert gdi.GetObjectW(info.hbmColor, ctypes.sizeof(bitmap), ctypes.byref(bitmap))
                        assert (bitmap.bmWidth, bitmap.bmHeight, bitmap.bmBitsPixel) == (size, size, 32)
                    finally:
                        if info.hbmColor:
                            gdi.DeleteObject(info.hbmColor)
                        if info.hbmMask:
                            gdi.DeleteObject(info.hbmMask)
                    load_count += 1
                    if size in (32, 48, 64):
                        for row, bg in enumerate(((255, 255, 255), (38, 40, 45))):
                            shot = render(user, gdi, cursor, size, bg)
                            left = x + {64: 24, 48: 119, 32: 219}[size]
                            board.paste(shot, (left, y + 40 + row * 85 + (80 - size) // 2))
                finally:
                    user.DestroyCursor(cursor)
            checks.append({"size": size, "hotspot": [hx, hy], "windows_loaded": bool(user),
                           "exact_frame_hotspot_verified": bool(user),
                           "windows_hotspot": list(windows_hotspot) if user else None})
        assert expected_offset == len(data)
        records.append({"file": state["file"], "frames": checks})
    if user:
        board.save(ROOT / "小尺寸预览.png")
    result = {"status": "passed", "cursor_count": len(states), "frame_count": len(states) * len(sizes),
              "windows_load_count": load_count, "windows_exact_frame_load_count": load_count,
              "installer_mapping": "passed", "states": records}
    (ROOT / "cursor_assets" / "validation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: {len(states)} cursors, {len(states)*len(sizes)} frames, {load_count} Windows loads; installer mappings checked.")


if __name__ == "__main__":
    verify()
