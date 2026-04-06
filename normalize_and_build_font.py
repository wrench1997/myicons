import os
import re
import json
import sys
import subprocess
from xml.etree import ElementTree as ET

START_CODEPOINT = 0xE001
RENAME_FILES = True
FONT_NAME = "CustomIcons"

MATERIAL_SUFFIX_RE = re.compile(
    r"_24dp_[0-9A-Fa-f]+_FILL\d+_wght\d+_GRAD-?\d+_opsz\d+$",
    re.IGNORECASE
)
LIGHT_SUFFIX_RE = re.compile(r"-light$", re.IGNORECASE)


def normalize_base_name(filename: str) -> str:
    base, _ = os.path.splitext(filename)
    base = MATERIAL_SUFFIX_RE.sub("", base)
    base = LIGHT_SUFFIX_RE.sub("", base)
    base = base.replace("_", "-")
    base = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", base)
    base = re.sub(r"[^a-zA-Z0-9-]+", "-", base)
    base = re.sub(r"-+", "-", base).strip("-")
    return base.lower()


def unique_name(name: str, used_names: set) -> str:
    if name not in used_names:
        used_names.add(name)
        return name
    i = 2
    while f"{name}-{i}" in used_names:
        i += 1
    final_name = f"{name}-{i}"
    used_names.add(final_name)
    return final_name


def extract_svg_info(svg_path: str):
    try:
        tree = ET.parse(svg_path)
        root = tree.getroot()
    except ET.ParseError:
        return [], 16

    paths = []
    for elem in root.iter():
        if elem.tag.endswith("path"):
            d = elem.attrib.get("d")
            if d:
                paths.append(d)

    prev_size = 16
    viewbox = root.attrib.get("viewBox")
    if viewbox:
        parts = viewbox.strip().replace(",", " ").split()
        if len(parts) == 4:
            try:
                width = float(parts[2])
                height = float(parts[3])
                prev_size = int(max(width, height))
            except ValueError:
                pass

    return paths, prev_size


def build_selection_entry(idx: int, name: str, code: int, paths: list, prev_size: int):
    attrs = [{} for _ in paths]
    return {
        "icon": {
            "paths": paths,
            "grid": 0,
            "attrs": attrs,
            "isMulticolor": False,
            "isMulticolor2": False,
            "tags": [name]
        },
        "attrs": attrs,
        "properties": {
            "id": idx,
            "order": idx + 1,
            "name": name,
            "code": code,
            "ligatures": name,
            "prevSize": prev_size
        },
        "setIdx": 0,
        "setId": 0,
        "iconIdx": idx
    }


def main():
    icon_dir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    out_dir = os.path.join(icon_dir, "build")
    os.makedirs(out_dir, exist_ok=True)

    files = [f for f in os.listdir(icon_dir) if f.lower().endswith(".svg")]
    if not files:
        print("未找到 SVG 文件")
        return

    used_names = set()
    rename_map = []
    normalized_files = []

    for file in files:
        old_path = os.path.join(icon_dir, file)
        raw_name = normalize_base_name(file)
        final_base = unique_name(raw_name, used_names)
        new_file = f"{final_base}.svg"
        new_path = os.path.join(icon_dir, new_file)

        rename_map.append({
            "old_file": file,
            "new_file": new_file,
            "old_path": old_path,
            "new_path": new_path,
            "name": final_base
        })

    print("重命名预览:")
    for item in rename_map:
        if item["old_file"] == item["new_file"]:
            print(f"  = {item['old_file']}")
        else:
            print(f"  {item['old_file']} -> {item['new_file']}")

    if RENAME_FILES:
        for item in rename_map:
            if item["old_file"] != item["new_file"]:
                if os.path.exists(item["new_path"]):
                    print(f"目标已存在，跳过: {item['new_file']}")
                else:
                    os.rename(item["old_path"], item["new_path"])
            normalized_files.append({
                "file": item["new_file"],
                "name": item["name"]
            })
    else:
        for item in rename_map:
            normalized_files.append({
                "file": item["old_file"],
                "name": item["name"]
            })

    normalized_files.sort(key=lambda x: x["name"])

    icons = []
    glyphmap = []
    codepoint = START_CODEPOINT

    for idx, item in enumerate(normalized_files):
        file_path = os.path.join(icon_dir, item["file"])
        if not os.path.exists(file_path):
            continue

        paths, prev_size = extract_svg_info(file_path)
        if not paths:
            print(f"未提取到 path，跳过: {item['file']}")
            continue

        icons.append(
            build_selection_entry(
                idx=idx,
                name=item["name"],
                code=codepoint,
                paths=paths,
                prev_size=prev_size
            )
        )

        glyphmap.append({
            "name": item["name"],
            "codepoint": codepoint,
            "codepoint_hex": f"{codepoint:04X}",
            "svg": os.path.abspath(file_path)
        })
        codepoint += 1

    selection = {
        "IcoMoonType": "selection",
        "icons": icons,
        "height": 1024,
        "metadata": {
            "name": FONT_NAME
        },
        "preferences": {
            "fontPref": {
                "prefix": "icon-",
                "metadata": {
                    "fontFamily": FONT_NAME,
                    "majorVersion": 1,
                    "minorVersion": 0
                },
                "metrics": {
                    "emSize": 1024,
                    "baseline": 6.25,
                    "whitespace": 50
                },
                "resetPoint": START_CODEPOINT
            }
        }
    }

    selection_path = os.path.join(out_dir, "selection.json")
    glyphmap_path = os.path.join(out_dir, "glyphmap.json")
    rename_map_path = os.path.join(out_dir, "rename_map.json")

    with open(selection_path, "w", encoding="utf-8") as f:
        json.dump(selection, f, ensure_ascii=False, indent=2)

    with open(glyphmap_path, "w", encoding="utf-8") as f:
        json.dump(glyphmap, f, ensure_ascii=False, indent=2)

    with open(rename_map_path, "w", encoding="utf-8") as f:
        json.dump(rename_map, f, ensure_ascii=False, indent=2)

    print(f"\n已生成:")
    print(f"  {selection_path}")
    print(f"  {glyphmap_path}")
    print(f"  {rename_map_path}")

    # 调用 FontForge
    ff_script = os.path.join(os.path.dirname(__file__), "build_font.py")
    if os.path.exists(ff_script):
        try:
            subprocess.run(
                ["fontforge", "-script", ff_script, glyphmap_path, out_dir, FONT_NAME],
                check=True
            )
            print("\n字体生成完成")
        except Exception as e:
            print("\n调用 FontForge 失败，请确认已安装 fontforge 并加入 PATH")
            print(e)
    else:
        print("\n未找到 build_font.py，跳过字体生成")


if __name__ == "__main__":
    main()