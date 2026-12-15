"""圖 6：3 種版本 × 3 個相同起始位置的合爪前手腕畫面。先跑 scripts/capture_green_angle.py。"""
import json, os
EN = os.environ.get('FIG_LANG') == 'en'
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager as fm
D = 'outputs/green_angle_same_pos'
r = json.load(open(f'{D}/result.json'))
cjk = [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'CJK', 'wqy'))][0]
F, H = ImageFont.truetype(cjk, 24), ImageFont.truetype(cjk, 34)
W, Hh, L, T = 640, 480, 220, 60
out = Image.new('RGB', (L + 3 * W, T + 3 * Hh), 'white'); d = ImageDraw.Draw(out)
for i, (x, y) in enumerate(r['22']['start_xy']):
    d.text((L + i * W + W / 2, T / 2), (f'Position {i + 1} (x {x:.2f}, y {y:.2f})' if EN else f'位置 {i + 1}（x {x:.2f}, y {y:.2f}）'), fill='black', font=H, anchor='mm')
for j, (v, name) in enumerate((('22', 'Original 22°' if EN else '原版 22°'), ('90', '90°'), ('185', '18.5°'))):
    d.text((L / 2, T + j * Hh + Hh / 2), name, fill='black', font=H, anchor='mm')
    for i in range(3):
        x0, y0 = L + i * W, T + j * Hh
        out.paste(Image.open(f'{D}/{v}_p{i}.png').convert('RGB'), (x0, y0))
        for y in range(y0 + 50, y0 + Hh, 30): d.line([(x0 + 321, y), (x0 + 321, y + 18)], fill=(255, 0, 0), width=2)
        ok = r[v]['lifted'][i]
        t = (f"Pushed {r[v]['push_cm'][i]:.1f} cm, {'lifted' if ok else 'not lifted'}" if EN else f"合爪推動 {r[v]['push_cm'][i]:.1f} cm，{'夾起' if ok else '沒夾起'}")
        d.rectangle([x0 + 8, y0 + 8, x0 + 20 + d.textlength(t, font=F), y0 + 44], fill=(43, 138, 62) if ok and r[v]['push_cm'][i] < 1 else (192, 57, 43))
        d.text((x0 + 14, y0 + 13), t, fill='white', font=F)
for k in (1, 2):
    d.line([(L + k * W, T), (L + k * W, T + 3 * Hh)], fill='white', width=6); d.line([(0, T + k * Hh), (L + 3 * W, T + k * Hh)], fill='white', width=6)
out.save('report_en/figures/green_angle_3.png') if EN else (out.save('report_zh/figures/green_angle_3.png'), out.save('outputs/report_figs/green_angle_3.png'))
