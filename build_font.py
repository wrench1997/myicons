import fontforge
import json
import os
import sys

glyphmap_path = sys.argv[1]
out_dir = sys.argv[2]
font_name = sys.argv[3]

with open(glyphmap_path, "r", encoding="utf-8") as f:
    glyphs = json.load(f)

font = fontforge.font()
font.fontname = font_name
font.familyname = font_name
font.fullname = font_name
font.encoding = "UnicodeFull"

font.em = 1024
font.ascent = 850
font.descent = 174

for item in glyphs:
    codepoint = item["codepoint"]
    name = item["name"]
    svg_path = item["svg"]

    glyph = font.createChar(codepoint, name)
    glyph.importOutlines(svg_path)
    glyph.width = 1024

    try:
        glyph.removeOverlap()
    except:
        pass

    try:
        glyph.correctDirection()
    except:
        pass

ttf_path = os.path.join(out_dir, f"{font_name}.ttf")
otf_path = os.path.join(out_dir, f"{font_name}.otf")
woff_path = os.path.join(out_dir, f"{font_name}.woff")

font.generate(ttf_path)
font.generate(otf_path)
font.generate(woff_path)

print("Generated:")
print(ttf_path)
print(otf_path)
print(woff_path)