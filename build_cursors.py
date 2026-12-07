"""Build Tuxedo Gentleman Cursors from the project's transparent PNG masters."""

import argparse
import csv
import json
import shutil
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
MASTER_DIR = ROOT / "cursor_assets" / "masters"
SIZES = (32, 48, 64, 128, 256)
PROJECT_ID = "tuxedo-gentleman-cursors"
PROJECT_NAME = "礼服小绅士鼠标光标"
PROJECT_NAME_EN = "Tuxedo Gentleman Cursors"
SCHEME = "TuxedoGentlemanCursors"

# Coordinates refer to the unchanged, full 1024px PNG canvas, not its alpha bounds.
# filename, Chinese label, Windows role, registry key, hotspot, design, hotspot reason
STATES = [
    ("normal_select", "普通选择", "Normal select", "Arrow", (69, 96), "礼服绅士抱象牙白箭头", "箭头左上尖端"),
    ("help_select", "帮助选择", "Help select", "Help", (59, 86), "箭头与香槟金问号", "箭头左上尖端"),
    ("working_in_background", "后台运行", "Working in background", "AppStarting", (60, 91), "箭头与香槟金等待环", "箭头左上尖端"),
    ("busy", "忙碌", "Busy", "Wait", (317, 735), "礼服绅士与香槟金等待环", "等待环中心"),
    ("precision_select", "精确选择", "Precision select", "Crosshair", (388, 403), "象牙白十字与迷你礼服绅士", "十字交点"),
    ("text_select", "文本选择", "Text select", "IBeam", (311, 527), "礼服绅士扶 I 形光标", "I 形竖线中心"),
    ("handwriting", "手写", "Pen", "NWPen", (79, 138), "礼服绅士抱香槟金钢笔", "钢笔左上笔尖"),
    ("unavailable", "不可用", "Unavailable", "No", (281, 558), "礼服绅士举手与红色禁止符", "禁止符中心"),
    ("vertical_resize", "垂直调整", "Vertical resize", "SizeNS", (295, 525), "上下双向箭头", "上下双向箭头中心"),
    ("horizontal_resize", "水平调整", "Horizontal resize", "SizeWE", (506, 773), "左右双向箭头", "左右双向箭头中心"),
    ("diagonal_resize_nwse", "斜向调整 ↖↘", "Diagonal resize 1", "SizeNWSE", (412, 585), "左上至右下双向箭头", "双向箭头中点"),
    ("diagonal_resize_nesw", "斜向调整 ↗↙", "Diagonal resize 2", "SizeNESW", (355, 458), "右上至左下双向箭头", "双向箭头中点"),
    ("move", "移动", "Move", "SizeAll", (336, 642), "四向移动箭头", "四向箭头交点"),
    ("alternate_select", "候选选择", "Alternative select", "UpArrow", (282, 76), "礼服绅士指向上箭头", "向上箭头顶端"),
    ("link_select", "链接选择", "Link select", "Hand", (89, 215), "礼服绅士伸出戴白手套的食指", "食指左上指尖"),
    ("location_select", "位置选择", "Location select", "Pin", (277, 910), "礼服绅士与定位针", "定位针下端针尖"),
    ("person_select", "个人选择", "Person select", "Person", (255, 472), "礼服绅士托起人物标识", "人物标识中心"),
]


def scaled_hotspot(point, size, master_size=1024):
    return tuple(min(size - 1, max(0, round(p * size / master_size))) for p in point)


def encode_cur(master, point):
    """CUR directory plus bottom-up, straight-alpha BGRA DIBs and DWORD-padded AND masks."""
    entries, frames = [], []
    offset = 6 + 16 * len(SIZES)
    for size in SIZES:
        frame = master.resize((size, size), Image.Resampling.LANCZOS)
        bgra = frame.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA")
        alpha = frame.getchannel("A").tobytes()
        stride = ((size + 31) // 32) * 4
        mask = bytearray(stride * size)
        for y in range(size):
            for x in range(size):
                if alpha[y * size + x] == 0:
                    mask[(size - 1 - y) * stride + x // 8] |= 0x80 >> (x % 8)
        header = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0,
                             len(bgra) + len(mask), 0, 0, 0, 0)
        payload = header + bgra + mask
        hx, hy = scaled_hotspot(point, size)
        dimension = size if size < 256 else 0
        entries.append(struct.pack("<BBBBHHII", dimension, dimension, 0, 0,
                                   hx, hy, len(payload), offset))
        frames.append(payload)
        offset += len(payload)
    return struct.pack("<HHH", 0, 2, len(SIZES)) + b"".join(entries) + b"".join(frames)


def font(size, bold=False):
    for candidate in (Path("C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"),
                      Path("C:/Windows/Fonts/simhei.ttf")):
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default(size=size)


def preview(states, hotspots=False):
    width, cell_w, cell_h, top = 1500, 300, 320, 140
    board = Image.new("RGB", (width, top + 4 * cell_h + 22), "#f2f0eb")
    draw = ImageDraw.Draw(board)
    title = "礼服小绅士 · 点击热点" if hotspots else "礼服小绅士 · 17 状态鼠标指针"
    draw.text((26, 20), title, font=font(38, True), fill="#302c29")
    subtitle = "红色十字为实际点击位置；原始透明母版保持不变" if hotspots else "Windows 静态光标 · 17 种状态 · 炭黑 / 象牙白 / 香槟金"
    draw.text((28, 78), subtitle, font=font(20), fill="#6d665f")
    for n, state in enumerate(states):
        x, y = (n % 5) * cell_w, top + (n // 5) * cell_h
        draw.text((x + 14, y), f"{n + 1:02d}  {state['name_zh']}", font=font(22, True), fill="#302c29")
        draw.rectangle((x + 14, y + 40, x + 285, y + 311), fill="white")
        master = Image.open(MASTER_DIR / state["master"]).convert("RGBA")
        thumb = master.resize((270, 270), Image.Resampling.LANCZOS)
        board.paste(thumb, (x + 15, y + 41), thumb)
        if hotspots:
            hx, hy = scaled_hotspot(state["hotspot_1024"], 270)
            px, py = x + 15 + hx, y + 41 + hy
            draw.ellipse((px - 4, py - 4, px + 4, py + 4), outline="white", width=2)
            draw.line((px - 10, py, px + 10, py), fill="#e72e40", width=2)
            draw.line((px, py - 10, px, py + 10), fill="#e72e40", width=2)
    board.save(ROOT / ("热点总览.png" if hotspots else "总览.png"))


def write_inf(states):
    # Scheme order must match Windows: Arrow, Help, AppStarting, ..., Pin, Person.
    paths = [f"%10%\\%CUR_DIR%\\%{s['registry_key']}%" for s in states]
    lines = [
        "[Version]", 'signature="$CHICAGO$"', "", "[DefaultInstall]",
        "CopyFiles = Scheme.Cur", "AddReg = Scheme.Reg", "", "[DestinationDirs]",
        'Scheme.Cur = 10,"%CUR_DIR%"', "", "[Scheme.Reg]",
        'HKCU,"Control Panel\\Cursors\\Schemes","%SCHEME_NAME%",,"' + ",".join(paths) + '"',
        "", "[Scheme.Cur]", *[f'"{s["file"]}"' for s in states], "", "[Strings]",
        f'CUR_DIR = "Cursors\\{SCHEME}"', f'SCHEME_NAME = "{SCHEME}"',
        *[f'{s["registry_key"]} = "{s["file"]}"' for s in states], "",
    ]
    # ASCII contents allow the INF to work with Windows' legacy INF text parser.
    (ROOT / "右键安装.inf").write_bytes("\r\n".join(lines).encode("ascii"))


def build(source=None):
    if source:
        # Preflight all sources before replacing any installed asset.
        source = Path(source).resolve()
        for name, *_ in STATES:
            with Image.open(source / f"{name}.png") as master:
                if master.size != (1024, 1024) or master.mode != "RGBA":
                    raise ValueError(f"Expected a 1024px RGBA PNG: {name}")
        MASTER_DIR.mkdir(parents=True, exist_ok=True)
        for name, *_ in STATES:
            shutil.copyfile(source / f"{name}.png", MASTER_DIR / f"{name}.png")
    manifest_path = ROOT / "manifest.json"
    # Once generated, manifest.json is the editable source of truth for hotspots.
    existing = {} if source else {s["file"]: s for s in json.loads(manifest_path.read_text(encoding="utf-8"))["states"]}
    states = []
    for n, (name, label, role, key, point, design, reason) in enumerate(STATES, 1):
        point = tuple(existing.get(f"{name}.cur", {}).get("hotspot_1024", point))
        if len(point) != 2 or any(type(p) is not int or not 0 <= p < 1024 for p in point):
            raise ValueError(f"Invalid hotspot: {name}: {point}")
        with Image.open(MASTER_DIR / f"{name}.png") as master:
            if master.size != (1024, 1024) or master.mode != "RGBA":
                raise ValueError(f"Expected a 1024px RGBA master: {name}")
            data = encode_cur(master, point)
        (ROOT / f"{name}.cur").write_bytes(data)
        states.append({"id": n, "file": f"{name}.cur", "master": f"{name}.png",
                       "name_zh": label, "windows_role": role, "registry_key": key,
                       "design": design, "hotspot_1024": list(point),
                       "hotspot_256": list(scaled_hotspot(point, 256)),
                       "hotspot_note": reason, "animated": False})
    manifest = {"project_name": PROJECT_ID, "display_name": PROJECT_NAME,
                "theme": f"{PROJECT_NAME} / {PROJECT_NAME_EN}",
                "scheme_name": SCHEME, "platform": "Windows 10 / 11",
                "asset_type": ".cur 静态光标（可安装）", "source": "礼服小绅士 17 状态透明 PNG 设计母版",
                "master_resolution": "1024x1024", "static_cur_sizes": list(SIZES),
                "encoding": "32bpp BGRA BMP + AND mask；热点按 1024px 母版等比缩放并四舍五入",
                "state_count": len(states), "states": states}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (ROOT / "状态映射表.csv").open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["序号", "文件名", "中文状态", "Windows角色", "注册表键", "图案动作", "热点(1024基准)", "热点(256基准)", "热点依据", ".cur大小"])
        for s in states:
            writer.writerow([s["id"], s["file"], s["name_zh"], s["windows_role"], s["registry_key"], s["design"],
                             ",".join(map(str, s["hotspot_1024"])), ",".join(map(str, s["hotspot_256"])),
                             s["hotspot_note"], (ROOT / s["file"]).stat().st_size])
    write_inf(states)
    preview(states)
    preview(states, hotspots=True)
    print(f"Built {len(states)} cursors x {len(SIZES)} sizes for {SCHEME}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Import the 17 PNGs from this folder before building")
    args = parser.parse_args()
    build(args.source)
