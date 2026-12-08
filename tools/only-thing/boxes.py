import numpy as np, json, sys
from PIL import Image, ImageDraw
D = '/home/claude/otiw/out/score/'
EXPECT = [[4, 4], [3, 4], [3, 4]]   # bars per system, per page (score: pickup = bar 0)
allboxes = []
for pg in (1, 2, 3):
    im = np.array(Image.open(f'{D}page-{pg}.png').convert('L')) < 128
    H, W = im.shape
    rows = np.where(im.mean(1) > 0.45)[0]
    # merge adjacent rows into lines
    lines = []
    for r in rows:
        if lines and r - lines[-1][-1] <= 2: lines[-1].append(r)
        else: lines.append([r])
    ys = [np.mean(l) for l in lines]
    staves = []; i = 0
    while i + 4 < len(ys) + 0:
        g = ys[i:i + 5]; d = np.diff(g)
        if len(g) == 5 and d.max() - d.min() < 3 and 8 < d.mean() < 30:
            staves.append((g[0], g[4])); i += 5
        else: i += 1
    systems = [staves[k:k + 4] for k in range(0, len(staves), 4)]
    print('page', pg, 'staves', len(staves))
    for si, sy in enumerate(systems):
        cols = []
        for x in range(W):
            ok = all(im[int(a):int(b) + 1, x].mean() > 0.97 for a, b in sy)
            cols.append(ok)
        cols = np.array(cols)
        xs = np.where(cols)[0]
        runs = []
        for x in xs:
            if runs and x - runs[-1][-1] <= 1: runs[-1].append(x)
            else: runs.append([x])
        runs = [r for r in runs if len(r) <= 12]
        bx = []
        for r in runs:
            c = np.mean(r)
            if bx and c - bx[-1] < 25: bx[-1] = c
            else: bx.append(c)
        print(' system', si, 'barlines', [int(b) for b in bx])
        # staff extent
        row = im[int(sy[0][0]) + 2]
        dark = np.where(row)[0]; left, right = dark.min(), dark.max()
        edges = [b for b in bx if b - left > 40]
        if not edges or right - edges[-1] > 25: edges.append(right)
        # first bar starts after clef/key/time column: use system left edge
        edges = [left] + edges if edges[0] - left > 40 else edges
        n = len(edges) - 1
        print('  bars found', n, 'expected', EXPECT[pg - 1][si])
        y0 = (sy[0][0] - 45) / H; y1 = (sy[3][1] + 70) / H
        for k in range(n):
            allboxes.append([pg, round(edges[k] / W, 4), round(y0, 4), round(edges[k + 1] / W, 4), round(y1, 4)])
print(len(allboxes))
json.dump(allboxes, open('/home/claude/otiw/out/boxes.json', 'w'))
for pg in (1, 2, 3):
    img = Image.open(f'{D}page-{pg}.png').convert('RGB'); dr = ImageDraw.Draw(img); W, H = img.size
    for i, b in enumerate(allboxes):
        if b[0] != pg: continue
        dr.rectangle([b[1] * W, b[2] * H, b[3] * W, b[4] * H], outline=(255, 0, 0), width=4)
        dr.text((b[1] * W + 6, b[2] * H + 4), str(i), fill=(255, 0, 0))
    img.save(f'/home/claude/otiw/check-{pg}.png')
