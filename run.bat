

python normalize_and_build_font.py ./icons


msdf-atlas-gen.exe -font icons/build/CustomIcons.ttf -type mtsdf  -size 48  -pxrange 8 -imageout icons/build/CustomIcons-mtsdf.png -json icons/build/CustomIcons-mtsdf.json -allglyphs



python map_mtsdf_indices.py icons\build\selection.json icons\build\CustomIcons-mtsdf.json --offset 3 --skip-empty --out icon_index_map.json
