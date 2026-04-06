import json
import argparse
from pathlib import Path


def load_selection(selection_path):
    with open(selection_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    icons = data.get("icons", [])
    result = []

    for icon in icons:
        props = icon.get("properties", {})
        result.append({
            "id": props.get("id"),
            "order": props.get("order"),
            "name": props.get("name"),
            "code": props.get("code"),
            "code_hex": f"U+{props.get('code', 0):04X}" if props.get("code") is not None else None
        })

    # 用 codepoint 排序最稳
    result.sort(key=lambda x: (x["code"] if x["code"] is not None else 0))
    return result


def load_mtsdf(mtsdf_path):
    with open(mtsdf_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    glyphs = data.get("glyphs", [])
    result = []

    for g in glyphs:
        result.append({
            "index": g.get("index"),
            "advance": g.get("advance"),
            "planeBounds": g.get("planeBounds"),
            "atlasBounds": g.get("atlasBounds"),
        })

    result.sort(key=lambda x: (x["index"] if x["index"] is not None else -1))
    return result


def build_mapping(selection_icons, mtsdf_glyphs, offset=0, skip_empty=False):
    """
    offset:
      selection_icons[0] -> mtsdf glyph with index == offset

    skip_empty:
      如果为 True，会跳过 advance=0 且没有 atlasBounds 的 glyph
    """
    glyph_by_index = {g["index"]: g for g in mtsdf_glyphs if g["index"] is not None}

    mapping = []
    for i, icon in enumerate(selection_icons):
        glyph_index = i + offset
        glyph = glyph_by_index.get(glyph_index)

        if skip_empty:
            while glyph and glyph.get("advance") == 0 and not glyph.get("atlasBounds"):
                glyph_index += 1
                glyph = glyph_by_index.get(glyph_index)

        mapping.append({
            "name": icon["name"],
            "selection_id": icon["id"],
            "selection_order": icon["order"],
            "codepoint": icon["code"],
            "codepoint_hex": icon["code_hex"],
            "mtsdf_index": glyph_index if glyph else None,
            "glyph_advance": glyph.get("advance") if glyph else None,
            "has_atlas": bool(glyph and glyph.get("atlasBounds")),
            "atlasBounds": glyph.get("atlasBounds") if glyph else None,
            "planeBounds": glyph.get("planeBounds") if glyph else None,
        })

    return mapping


def print_mapping(mapping):
    print(f"{'name':32} {'codepoint':12} {'mtsdf_index':12} {'advance':8} {'atlas':6}")
    print("-" * 80)
    for item in mapping:
        print(
            f"{(item['name'] or ''):32} "
            f"{(item['codepoint_hex'] or ''):12} "
            f"{str(item['mtsdf_index']):12} "
            f"{str(item['glyph_advance']):8} "
            f"{str(item['has_atlas']):6}"
        )


def main():
    parser = argparse.ArgumentParser(description="Map selection.json icons to CustomIcons-mtsdf.json glyph indices")
    parser.add_argument("selection", help="Path to selection.json")
    parser.add_argument("mtsdf", help="Path to CustomIcons-mtsdf.json")
    parser.add_argument("-o", "--offset", type=int, default=0, help="Glyph index offset, default=0")
    parser.add_argument("--skip-empty", action="store_true", help="Skip empty glyphs when mapping")
    parser.add_argument("--out", help="Output JSON file path")
    args = parser.parse_args()

    selection_icons = load_selection(args.selection)
    mtsdf_glyphs = load_mtsdf(args.mtsdf)

    mapping = build_mapping(
        selection_icons=selection_icons,
        mtsdf_glyphs=mtsdf_glyphs,
        offset=args.offset,
        skip_empty=args.skip_empty
    )

    print_mapping(mapping)

    if args.out:
        out_path = Path(args.out)
        out_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n已写出: {out_path}")


if __name__ == "__main__":
    main()