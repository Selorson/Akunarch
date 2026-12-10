# python sheet.py <sid> <out.jpg> — bảng chấm 1 cảnh: hàng = phương án (MCP rồi agy), cột = 0/33/66/100 %, kèm số đo.
import json, sys, os
from PIL import Image, ImageDraw, ImageFont

sid, out = sys.argv[1:3]
W, H, LH = 360, 203, 26
rows = []
for route in ("mcp", "agy"):
    if not os.path.exists(f"{route}_results.json"):
        continue
    r = json.load(open(f"{route}_results.json", encoding="utf-8")).get(sid)
    if not r:
        continue
    for i, o in enumerate(r["options"]):
        p = f"shots/{sid}_{route}_pa{i + 1}"
        if o.get("error") or not os.path.exists(p + "_0.jpg"):
            continue
        rep = o.get("report") or {}
        lab = f"{route.upper()} PA{i + 1} · {o['recipe']} · cứng {rep.get('hard_violations')} · mềm {rep.get('soft_violations')} · lia max {rep.get('max_screen_speed_degps')}°/s"
        rows.append((p, lab))
img = Image.new("RGB", (W * 4, (H + LH) * len(rows)), (18, 18, 18))
d = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
except OSError:
    font = ImageFont.load_default()
for r, (p, lab) in enumerate(rows):
    y = r * (H + LH)
    d.text((6, y + 3), lab, fill=(255, 220, 120), font=font)
    for k in range(4):
        img.paste(Image.open(f"{p}_{k}.jpg").resize((W, H)), (k * W, y + LH))
img.save(out, quality=80)
print(out, len(rows))
