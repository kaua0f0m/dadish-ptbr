"""Troca de texto em sprites PNG do Dadish 2 (Stencyl). Reusa sprite_text (unidades de 2x2 px)."""
import os, re, glob, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sprite_text as T
from gm_sprites import Sprites
def bm(rows): return np.array([[c == '#' for c in r] for r in rows], dtype=bool)

HAND9 = {
 'A': [".####.", "##..##", "##..##", "##..##", "######", "##..##", "##..##", "##..##", "##..##"],
 'R': ["#####.", "##..##", "##..##", "##..##", "#####.", "##.##.", "##..##", "##..##", "##..##"],
 'V': ["##..##", "##..##", "##..##", "##..##", "##..##", "##..##", "##..##", ".####.", "..##.."],
}
HAND12 = {
 'I': ["###"] * 12,
 'R': ["########.", "#########", "###...###", "###...###", "###...###", "#########", "########.", "###.###..", "###..###.", "###...###", "###...###", "###...###"],
}
# letras de END (24 unidades de altura) — feitas a partir de E/N/D
def end_letters(E):
    F = E.copy(); F[18:] = False; F[18:, :6] = True; F[17, :] = E[17]
    I = np.zeros((24, 12), dtype=bool)
    I[0, 1:11] = True; I[1:5, :] = True; I[5:19, 3:9] = True; I[19:23, :] = True; I[23, 1:11] = True
    M = np.zeros((24, 18), dtype=bool)
    M[:, 0:5] = True; M[:, 13:18] = True
    for r in range(13):
        k = (r * 4) // 12
        M[r, 4 + k:4 + k + 4] = True          # diagonal esquerda
        M[r, 14 - k - 4:14 - k] = True        # diagonal direita
    M[0, 0] = M[0, 17] = False; M[23, 0] = M[23, 17] = False
    return {'F': F, 'I': I, 'M': M}

def make_fonts(G3):
    """G3 = caminho do data.win do Dadish 3 (fonte de 7 unidades). Devolve {7:..., 9:..., 12:...}"""
    S3 = Sprites(G3); G7 = T.load_glyphs(S3, 7)
    return G7

GFX = 'assets/graphics/1x/'
def frames_of(game, i):
    return sorted(glob.glob(os.path.join(game, GFX, 'sprite-%d-*.png' % i)), key=lambda f: int(re.search(r'-(\d+)\.png', f).group(1)))

RUMBLE_ID = 1160   # Dadish 1: 727
def load_fonts(game, d3win):
    G7 = T.load_glyphs(Sprites(d3win) if isinstance(d3win, str) else d3win, 7)
    def white(i, k=0):
        a = np.array(Image.open(frames_of(game, i)[k]).convert('RGBA')); return a, (a[:, :, :3] == 255).all(2) & (a[:, :, 3] == 255)
    a, w = white(RUMBLE_ID); lo = T.lines_of(w)
    for c, v in T.segment(T.units(w[lo[0][0]:lo[0][1]]), 'RUMBLE').items(): G7.setdefault(c, v)
    G9 = {}
    a, w = white(686); lo = T.lines_of(w); G9.update(T.segment(T.units(w[lo[0][0]:lo[0][1]]), 'CONTINUE'))
    for c, r in HAND9.items(): G9.setdefault(c, bm(r))
    G12 = {}
    a, w = white(534); lo = T.lines_of(w); G12.update(T.segment(T.units(w[lo[0][0]:lo[0][1]]), 'GO'))
    for c, r in HAND12.items(): G12.setdefault(c, bm(r))
    return {7: G7, 9: G9, 12: G12}

# (sprite id, quadros, linhas, altura da fonte, alinhamento)
SPECS = [
    (587, [0, 1], ['SEM ANÚNCIOS'], 7, 'left'), (570, [0, 1], ['SEM ANÚNCIOS'], 7, 'left'),
    (572, [0, 1], ['RESTAURAR COMPRAS'], 7, 'center'),
    (686, [0, 1], ['CONTINUAR'], 9, 'center'),
    (534, [0, 1], ['IR'], 12, 'center'),
    (1160, [0, 1, 2], ['VIBRAR'], 7, 'center'),
]

def patch_all(game, out, fonts, specs=SPECS, verbose=True):
    """grava PNGs alterados em out/assets/graphics/1x/. devolve {rel: tamanho}"""
    sizes = {}
    for sid, frs, lines, H, align in specs:
        files = frames_of(game, sid)
        for k in frs:
            a = np.array(Image.open(files[k]).convert('RGBA'))
            b = T.wipe_and_draw(a.copy(), lines, fonts[H], H, align, 0)
            rel = GFX + os.path.basename(files[k]); p = os.path.join(out, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True); Image.fromarray(b).save(p); sizes[rel] = os.path.getsize(p)
        if verbose: print('sprite', sid, ':', len(frs), 'quadros')
    return sizes

def patch_end(game, out, verbose=True):
    """END (sprite 520, 3 quadros de uma letra cada: E, N, D) -> FIM (F, I, M)"""
    files = frames_of(game, 520); sizes = {}
    imgs = [np.array(Image.open(f).convert('RGBA')) for f in files]
    boxes = []
    for a in imgs:
        ys, xs = np.nonzero(a[:, :, 3] > 0); boxes.append((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    E = (imgs[0][boxes[0][1]:boxes[0][3]:2, boxes[0][0]:boxes[0][2]:2, 3] > 0)
    L = end_letters(E); col = tuple(int(v) for v in imgs[0][imgs[0][:, :, 3] > 0][0][:3])
    for k, ch in enumerate('FIM'):
        a = imgs[k].copy(); x0, y0, x1, y1 = boxes[k]; a[:] = 0
        g = L[ch]; wpx = g.shape[1] * 2; xo = x0 + max(0, ((x1 - x0) - wpx) // 2 // 2 * 2)
        for j in range(g.shape[0]):
            for i in range(g.shape[1]):
                if g[j, i]: a[y0 + j * 2:y0 + j * 2 + 2, xo + i * 2:xo + i * 2 + 2] = col + (255,)
        rel = GFX + os.path.basename(files[k]); p = os.path.join(out, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True); Image.fromarray(a).save(p); sizes[rel] = os.path.getsize(p)
    if verbose: print('END -> FIM')
    return sizes
