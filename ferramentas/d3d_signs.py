"""Dadish 3D: placas de ajuda (texturas 244x116 em resources.assets). MOVE/LOOK -> ANDAR/OLHAR (fonte negra 5 linhas, unidade 2x2 px),
SPACE -> ESPAÇO (fonte cinza das teclas, mesma grade)."""
import re, numpy as np
from PIL import Image
U = 2
def grid(rows): return np.array([[c == '#' for c in r] for r in rows], bool)
# fonte negra (MOVE / LOOK originais + A N D R H desenhadas no mesmo estilo)
BOLD = {
 'M': grid(['###...###', '####.####', '#########', '###.#.###', '###...###']),
 'O': grid(['.#####.', '###.###', '###.###', '###.###', '.#####.']),
 'V': grid(['###.###', '###.###', '.#####.', '..###..', '...#...']),
 'E': grid(['#######', '###....', '######.', '###....', '#######']),
 'L': grid(['###....', '###....', '###....', '###....', '#######']),
 'K': grid(['###.###', '###.##.', '#####..', '###.##.', '###.###']),
 'A': grid(['.#####.', '###.###', '#######', '###.###', '###.###']),
 'N': grid(['###...###', '####..###', '###.#.###', '###..####', '###...###']),
 'D': grid(['######.', '###.###', '###.###', '###.###', '######.']),
 'R': grid(['######.', '###.###', '######.', '###.##.', '###.###']),
 'H': grid(['###.###', '###.###', '#######', '###.###', '###.###']),
}
# fonte cinza pequena (SPACE original; O e Ç desenhados)
SMALL = {
 'S': grid(['.#####', '###...', '.####.', '...###', '#####.']),
 'P': grid(['#####.', '##..##', '#####.', '##....', '##....']),
 'A': grid(['.####.', '##..##', '######', '##..##', '##..##']),
 'C': grid(['.####.', '##..##', '##....', '##..##', '.####.']),
 'E': grid(['#####', '##...', '#####', '##...', '#####']),
 'O': grid(['.####.', '##..##', '##..##', '##..##', '.####.']),
}
SMALL['Ç'] = np.vstack([SMALL['C'], grid(['..##..'])]); SMALL['Ç'] = SMALL['Ç']
def blit(a, g, x, y, col):
    for r in range(g.shape[0]):
        for c in range(g.shape[1]):
            if g[r, c]: a[y + r * U:y + r * U + U, x + c * U:x + c * U + U, :3] = col
def width(txt, font, gap):
    return sum(font[ch].shape[1] for ch in txt) + gap * (len(txt) - 1)
def draw(a, txt, font, cx, y, col, gap=1):
    w = width(txt, font, gap) * U; x = int(round(cx - w / 2)); x -= (x % 2)
    for ch in txt:
        blit(a, font[ch], x, y, col); x += (font[ch].shape[1] + gap) * U
def patch(name, img):
    """devolve nova imagem PIL ou None"""
    a = np.array(img.convert('RGB')).copy(); changed = False
    if re.search(r'help_sign1_\d+$', name):
        blk = (a == 0).all(2); blk[:93] = False
        if blk.any():
            for lo, hi, txt in ((0, 122, 'ANDAR'), (122, 244, 'OLHAR')):
                m = blk.copy(); m[:, :lo] = False; m[:, hi:] = False
                ys, xs = np.nonzero(m)
                if len(xs) == 0: continue
                bg = a[ys.min() - 1, xs.min() - 3].copy()
                a[m] = bg; draw(a, txt, BOLD, (xs.min() + xs.max() + 1) / 2, int(ys.min()), (0, 0, 0)); changed = True
    elif name.startswith('keyboard_') and re.search(r'help_sign[23]_\d+$', name):
        flat = a.reshape(-1, 3); cols, cnt = np.unique(flat, axis=0, return_counts=True)
        cand = [tuple(c) for c, n in zip(cols, cnt) if n == 384 and abs(int(c[0]) - int(c[1])) < 4 and 90 < c[0] < 140]
        if cand:
            tc = cand[0]; m = (a == tc).all(2); ys, xs = np.nonzero(m)
            bg = a[ys.min() + 2, xs.min() - 3].copy(); a[m] = bg
            w = width('ESPAÇO', SMALL, 2) * U; gap = 2 if w <= 88 else 1
            draw(a, 'ESPAÇO', SMALL, (xs.min() + xs.max() + 1) / 2, int(ys.min()), tc, gap); changed = True
    return Image.fromarray(a) if changed else None


# ---- menu de pausa (sharedassets2.assets): spr_paused -> PAUSA, spr_settings_button(_down) -> AJUSTES ----
def _components(w):
    h, ww = w.shape; seen = np.zeros_like(w); out = []
    for y in range(h):
        for x in range(ww):
            if w[y, x] and not seen[y, x]:
                st = [(y, x)]; seen[y, x] = True; pts = []
                while st:
                    cy, cx = st.pop(); pts.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < ww and w[ny, nx] and not seen[ny, nx]: seen[ny, nx] = True; st.append((ny, nx))
                ys = [p[0] for p in pts]; xs = [p[1] for p in pts]; m = np.zeros_like(w)
                for p in pts: m[p] = True
                out.append((min(xs), max(xs), m))
    return sorted(out, key=lambda c: c[0])
def _shadow(a, w, dx=2, dy=2):
    sh = np.zeros_like(w); sh[dy:, dx:] = w[:-dy, :-dx]; sh &= ~w
    a[...] = 0; a[w] = (255, 255, 255, 255); a[sh] = (0, 0, 0, 255)
def paused_pt(img, text='PAUSA'):
    a = np.array(img.convert('RGBA')); w = (a[:, :, :3] == 255).all(2) & (a[:, :, 3] > 0)
    comps = _components(w); assert len(comps) == 6, len(comps)
    let = {'P': comps[0], 'A': comps[1], 'U': comps[2], 'S': comps[3], 'E': comps[4], 'D': comps[5]}
    gap = comps[1][0] - comps[0][1] - 1
    new = np.zeros_like(w); parts = []
    for ch in text:
        x0, x1, m = let[ch]; parts.append((m[:, x0:x1 + 1], x1 - x0 + 1))
    tot = sum(p[1] for p in parts) + gap * (len(parts) - 1); ox = (comps[0][0] + comps[-1][1] + 1 - tot) // 2
    ox -= ox % 2; x = ox
    for g, wd in parts: new[:, x:x + wd] |= g; x += wd + gap
    out = np.zeros_like(a); _shadow(out, new); return Image.fromarray(out), (np.array_equal(_regen_check(w), np.array(img.convert('RGBA'))))
def _regen_check(w):
    o = np.zeros(w.shape + (4,), np.uint8); _shadow(o, w); return o
SET = {  # fonte branca 5 linhas do botão SETTINGS (A J U desenhadas)
 'A': grid(['.#####.', '###.###', '#######', '###.###', '###.###']),
 'J': grid(['....###', '....###', '....###', '###.###', '.#####.']),
 'U': grid(['###.###', '###.###', '###.###', '###.###', '.#####.']),
}
def settings_pt(img, text='AJUSTES'):
    a = np.array(img.convert('RGBA')).copy(); w = (a[:, :, :3] == 255).all(2) & (a[:, :, 3] > 0); w[:, :40] = False
    u = w[16:26:2, 44:164:2]
    SET.update({'S': u[:, 0:6], 'E': u[:, 7:14], 'T': u[:, 15:22]})
    face = a[20, 170].copy(); a[w] = face
    wd = sum(SET[c].shape[1] for c in text) + (len(text) - 1); x = int(round(101.5 - wd)); x -= x % 2
    for c in text:
        g = SET[c]
        for r in range(5):
            for cc in range(g.shape[1]):
                if g[r, cc]: a[16 + 2 * r:18 + 2 * r, x + 2 * cc:x + 2 * cc + 2] = (255, 255, 255, 255)
        x += (g.shape[1] + 1) * 2
    return Image.fromarray(a)
