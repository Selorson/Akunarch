# python snap_route.py <mcp|agy> [sid...] — chụp + ghép lưới cho đường bay đã lưu gd5-<sid>-<route>-pa1..3
import json, subprocess, sys
route, *only = sys.argv[1:]
scenes = json.load(open('scenes.json', encoding='utf-8'))
res = json.load(open(f'{route}_results.json', encoding='utf-8'))
for sc in scenes:
    sid = sc['sid']
    if (only and sid not in only) or sid not in res: continue
    r = res[sid]
    ids = [f'gd5-{sid}-{route}-pa{i+1}' for i in range(len(r['options'])) if not r['options'][i].get('error')]
    if not ids: continue
    clip = sc.get('clip', '-')
    p = subprocess.run(['node', 'snap.mjs', sc['scope'], f'shots/{sid}_{route}', clip, *ids], capture_output=True, text=True, encoding='utf-8')
    if p.returncode: print(sid, 'LỖI', p.stderr[-400:]); continue
    labels = [o['recipe'] for o in r['options'] if not o.get('error')]
    subprocess.run(['python', 'grid.py', f'shots/{sid}_{route}', f'grids/{sid}_{route}.jpg', *labels])
