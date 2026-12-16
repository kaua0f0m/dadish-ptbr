"""Acrescenta glifos acentuados às fontes bitmap (BMFont XML + png) do Stencyl (Dadish 1/2). Pixel do jogo = unit px (2)."""
import re, numpy as np
from PIL import Image
ACC_ABOVE = {'acute': ["..##", ".##."], 'grave': ["##..", ".##."], 'circ': [".##.", "#..#"], 'tilde': [".##.#", "#.##."], 'diaer': ["#.#"]}
CEDIL = [".#", "#."]
KIND = {'Á': 'acute', 'À': 'grave', 'Â': 'circ', 'Ã': 'tilde', 'É': 'acute', 'Ê': 'circ', 'Í': 'acute', 'Ó': 'acute', 'Ô': 'circ',
        'Õ': 'tilde', 'Ú': 'acute', 'Ü': 'diaer', 'Ç': 'cedil'}
BASE = {'Á': 'A', 'À': 'A', 'Â': 'A', 'Ã': 'A', 'É': 'E', 'Ê': 'E', 'Í': 'I', 'Ó': 'O', 'Ô': 'O', 'Õ': 'O', 'Ú': 'U', 'Ü': 'U', 'Ç': 'C'}
for k, v in list(KIND.items()): KIND[k.lower()] = v
for k, v in list(BASE.items()): BASE[k.lower()] = v.lower()
CHARS = 'ÁÀÂÃÇÉÊÍÓÔÕÚÜ' + 'áàâãçéêíóôõúü'
PAT = r'<char (?:character="[^"]*" )?id="(\d+)" x="(-?\d+)" y="(-?\d+)" width="(\d+)" height="(\d+)" xoffset="(-?\d+)" yoffset="(-?\d+)" (?:padding="\d+" )?xadvance="(\d+)"'

def patch(fnt_path, png_path, out_fnt, out_png, unit=2, chars=CHARS):
    x = open(fnt_path, encoding='utf-8').read()
    img = np.array(Image.open(png_path).convert('RGBA')); H, W = img.shape[:2]
    gl = {int(m.group(1)): [int(v) for v in m.groups()[1:]] for m in re.finditer(PAT, x)}
    occ = img[:, :, 3] > 0
    for _, (gx, gy, gw, gh, *_r) in gl.items(): occ[gy:gy+gh, gx:gx+gw] = True
    cur_x, cur_y, rowh = 2, int(np.nonzero(occ.any(1))[0].max()) + 3, 0
    new = []
    for ch in chars:
        b = ord(BASE[ch]); gx, gy, gw, gh, xo, yo, xa = gl[b]
        base = img[gy:gy+gh, gx:gx+gw].copy()
        col = tuple(int(v) for v in img[gy:gy+gh, gx:gx+gw][base[:, :, 3] == base[:, :, 3].max()][0])
        kind = KIND[ch]
        if kind == 'cedil':
            ah = 2 * unit; g = np.zeros((gh + ah, gw, 4), dtype=np.uint8); g[:gh] = base
            bm = CEDIL; ax = (gw - len(bm[0]) * unit) // 2 + unit; ay = gh - unit
            nyo = yo
        else:
            bm = ACC_ABOVE[kind]
            if gw < 12 and kind == 'tilde': bm = [".##.#", "#.##."]
            ah = len(bm) * unit
            g = np.zeros((gh + ah, gw, 4), dtype=np.uint8); g[ah:] = base
            ax = (gw - len(bm[0]) * unit) // 2; ay = 0
            if ch in 'ií':   # tira o pingo do i (primeiras linhas até o primeiro intervalo)
                rows = (g[ah:, :, 3] > 0).any(1); k = 0
                while k < len(rows) and not rows[k]: k += 1
                while k < len(rows) and rows[k]: g[ah + k] = 0; k += 1
            nyo = yo - ah
        ax = max(0, ax)
        for j, r in enumerate(bm):
            for i, c in enumerate(r):
                if c == '#':
                    y0, x0 = ay + j * unit, ax + i * unit
                    g[y0:y0 + unit, x0:x0 + unit] = col
        gh2 = g.shape[0]
        if cur_x + gw + 2 > W: cur_x = 2; cur_y += rowh + 2; rowh = 0
        if cur_y + gh2 > H:   # atlas pequeno (ex.: fontes de créditos 1024x32): cresce para baixo
            nh = cur_y + gh2 + 2; img = np.vstack([img, np.zeros((nh - H, W, 4), dtype=np.uint8)]); H = nh
            x = re.sub(r'scaleH="\d+"', 'scaleH="%d"' % H, x, count=1)
        img[cur_y:cur_y + gh2, cur_x:cur_x + gw] = g
        new.append((ord(ch), cur_x, cur_y, gw, gh2, xo, nyo, xa))
        cur_x += gw + 2; rowh = max(rowh, gh2)
    add = ''.join('<char id="%d" x="%d" y="%d" width="%d" height="%d" xoffset="%d" yoffset="%d" xadvance="%d" page="0" chnl="0" />\n' % n for n in new)
    cnt = int(re.search(r'<chars count="(\d+)"', x).group(1))
    x = x.replace('<chars count="%d">' % cnt, '<chars count="%d">' % (cnt + len(new)), 1)
    x = x.replace('</chars>', add + '</chars>', 1)
    open(out_fnt, 'w', encoding='utf-8', newline='').write(x)
    Image.fromarray(img).save(out_png)
    return len(new)
