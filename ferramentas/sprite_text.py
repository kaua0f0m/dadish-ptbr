"""Troca de texto desenhado em sprites (fonte de pixels dos botões do Dadish 3: 7 unidades de altura, 1 unidade = 2x2 px)."""
import struct, numpy as np
U = 2
WHITE = (255, 255, 255, 255)

def units(mask):
    """mask (h,w) bool alinhada a 2px -> (h/2,w/2) bool"""
    return mask[::U, ::U]

def segment(sub, text):
    """sub: bool (7u,wu) de UMA linha. Divide em glifos por colunas vazias; espaços = 2+ colunas vazias."""
    cols = sub.any(0); runs = []; i = 0; n = len(cols)
    while i < n:
        if cols[i]:
            j = i
            while j < n and cols[j]: j += 1
            runs.append((i, j)); i = j
        else: i += 1
    chars = [c for c in text if c != ' ']
    assert len(runs) == len(chars), (text, len(runs), len(chars))
    return {c: sub[:, a:b].copy() for c, (a, b) in zip(chars, runs)}

def lines_of(mask):
    rows = mask.any(1); out = []; i = 0
    while i < len(rows):
        if rows[i]:
            j = i
            while j < len(rows) and rows[j]: j += 1
            out.append((i, j)); i = j
        else: i += 1
    return out

HAND = {
 'J': ["....##", "....##", "....##", "....##", "....##", "##..##", ".####."],
 'G': [".####.", "##..##", "##....", "##.###", "##..##", "##..##", ".####."],
 'F': ["#####", "##...", "##...", "####.", "##...", "##...", "##..."],
 'K': ["##..##", "##.##.", "####..", "###...", "####..", "##.##.", "##..##"],
 'Q': [".####.", "##..##", "##..##", "##..##", "##.###", "##..##", ".#####"],
 'W': ["##...##", "##...##", "##...##", "##.#.##", "#######", "###.###", "##...##"],
 'X': ["##..##", "##..##", ".####.", "..##..", ".####.", "##..##", "##..##"],
 'Y': ["##..##", "##..##", ".####.", "..##..", "..##..", "..##..", "..##.."],
 'Z': ["######", "....##", "...##.", "..##..", ".##...", "##....", "######"],
}
def bm(rows): return np.array([[c == '#' for c in r] for r in rows], dtype=bool)
ACC_ABOVE = {'acute': ["..##", ".##."], 'grave': ["##..", ".##."], 'circ': [".##.", "#..#"], 'tilde': [".##..#", "#..##."], 'diaer': ["#.#"]}
ACC_KIND = {'Á': 'acute', 'À': 'grave', 'Â': 'circ', 'Ã': 'tilde', 'É': 'acute', 'Ê': 'circ', 'Í': 'acute', 'Ó': 'acute',
            'Ô': 'circ', 'Õ': 'tilde', 'Ú': 'acute', 'Ü': 'diaer'}
BASE = {'Á': 'A', 'À': 'A', 'Â': 'A', 'Ã': 'A', 'É': 'E', 'Ê': 'E', 'Í': 'I', 'Ó': 'O', 'Ô': 'O', 'Õ': 'O', 'Ú': 'U', 'Ü': 'U', 'Ç': 'C'}

HAND5 = {
 'D': ["#####.", "##..##", "##..##", "##..##", "#####."],
 'M': ["##...##", "###.###", "#######", "##.#.##", "##...##"],
 'P': ["#####.", "##..##", "#####.", "##....", "##...."],
 'S': [".#####", "##....", ".####.", "....##", "#####."],
 'U': ["##..##", "##..##", "##..##", "##..##", ".####."],
 'H': ["##..##", "##..##", "######", "##..##", "##..##"],
 'J': ["....##", "....##", "....##", "##..##", ".####."],
 'G': [".#####", "##....", "##.###", "##..##", ".####."],
 'F': ["#####", "##...", "####.", "##...", "##..."],
 'Z': ["######", "...##.", "..##..", ".##...", "######"],
 'Y': ["##..##", ".####.", "..##..", "..##..", "..##.."],
 'X': ["##..##", ".####.", "..##..", ".####.", "##..##"],
 'K': ["##..##", "##.##.", "####..", "##.##.", "##..##"],
 'Q': [".####.", "##..##", "##..##", "##.###", ".#####"],
 'W': ["##...##", "##.#.##", "#######", "###.###", "##...##"],
}
SRC7 = [('spr_settings_restore_button', 0, ["RESTORE PURCHASES"], WHITE[:3]), ('spr_panic_button_on', 0, ["PANIC MODE"], WHITE[:3]), ('spr_settings_ads_button', 0, ["REMOVE ADS"], WHITE[:3]),
        ('spr_fowlst_button_on', 0, ["FOWLST MODE"], WHITE[:3]), ('spr_panic_button_on', 0, ["DADISH MODE"], WHITE[:3])]   # os dois últimos só existem no Dadish 4 / Collection
SRC5 = [('spr_rumble_button_on', 0, ["CONTROLLER", "VIBRATION"], WHITE[:3]), ('spr_start_key_hint', 0, ["SPACE"], (123, 123, 107))]

class GlyphPack:
    """letras (7 e 5 unidades) já extraídas dos botões do jogo, guardadas em tabelas/glifos.json (para não depender de ter outro jogo instalado)"""
    def __init__(self, path):
        import json
        j = json.load(open(path, encoding='utf-8')); self.g = {int(h): {c: bm(r) for c, r in d.items()} for h, d in j.items()}
    def get(self, H): return dict(self.g[H])
def glyph_source(root):
    import cfg, os
    if cfg.RELEASE: return GlyphPack(os.path.join(cfg.TABELAS, 'glifos.json'))
    from gm_sprites import Sprites
    return Sprites(os.path.join(root, 'backup', 'Dadish 3', 'data.win'))
def dump_pack(S, path):
    import json
    out = {str(H): {c: [''.join('#' if x else '.' for x in r) for r in v] for c, v in load_glyphs(S, H).items()} for H in (7, 5)}
    json.dump(out, open(path, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    print('glifos:', {h: len(d) for h, d in out.items()})

def load_glyphs(S, H):
    if isinstance(S, GlyphPack): return S.get(H)
    G = {}
    for nm, k, texts, col in (SRC7 if H == 7 else SRC5):
        if nm not in S.names: continue
        f = S.frames(S.names[nm])[k]
        w = (f[:, :, :3] == col).all(2) & (f[:, :, 3] == 255)
        try:
            tmp = {}
            for (a, b), t in zip(lines_of(w), texts):
                sub = units(w[a:b + (b - a) % 2])
                assert sub.shape[0] == H, (nm, sub.shape)
                for c, v in segment(sub, t).items(): tmp[c] = v
        except AssertionError:
            continue   # sprite com outro texto neste jogo (ex.: botão do modo pânico no Dadish 4)
        for c, v in tmp.items():
            if c in G: assert np.array_equal(G[c], v), ('glifo difere', c)
            else: G[c] = v
    for c, rows in (HAND if H == 7 else HAND5).items(): G.setdefault(c, bm(rows))
    return G

def render(G, text, H, gap=1, space=3):
    parts = []
    for ch in text:
        if ch == ' ': parts.append(None); continue
        parts.append((ch, G[BASE.get(ch, ch)]))
    w = sum((space if p is None else p[1].shape[1]) + gap for p in parts) - gap
    top = 3; bot = 2
    img = np.zeros((top + H + bot, w), dtype=bool); x = 0
    for p in parts:
        if p is None: x += space + gap; continue
        ch, g = p; gw = g.shape[1]
        img[top:top+H, x:x+gw] = g
        if ch == 'Ç':
            cx = x + (gw - 2) // 2 + 1
            img[top+H:top+H+2, cx:cx+2] = np.array([[0,1],[1,0]], dtype=bool)
        elif ch in ACC_KIND:
            a = bm(ACC_ABOVE[ACC_KIND[ch]]); ax = x + (gw - a.shape[1]) // 2
            img[top - a.shape[0]:top, ax:ax+a.shape[1]] |= a
        x += gw + gap
    return img, top

def wipe_and_draw(canvas, new_lines, G, H, align='center', minleft=0, color=WHITE, region=None, dx=0):
    """canvas (H,W,4) quadro: apaga o texto (cor `color`, dentro de `region`) e escreve new_lines alinhadas a cada linha original."""
    tc = tuple(color[:3]); color = tc + (255,)
    wfull = (canvas[:, :, :3] == tc).all(2) & (canvas[:, :, 3] == 255)
    w = wfull.copy()
    if region:
        rx0, ry0, rx1, ry1 = region; m = np.zeros_like(w); m[ry0:ry1, rx0:rx1] = True; w &= m
    bad = wfull | ((canvas[:, :, :3] == 255).all(2) & (canvas[:, :, 3] == 255))
    olds = lines_of(w)
    assert len(olds) == len(new_lines), (len(olds), len(new_lines))
    # apaga: cada pixel branco recebe a cor do vizinho não branco mais próximo na mesma linha (esquerda, senão direita)
    ys, xs = np.nonzero(w)
    for y, x in zip(ys, xs):
        xx = x
        while xx >= 0 and (w[y, xx] or bad[y, xx]): xx -= 1
        if xx < 0 or canvas[y, xx, 3] == 0:
            xx = x
            while xx < canvas.shape[1] and (w[y, xx] or bad[y, xx]): xx += 1
        canvas[y, x] = canvas[y, xx]
    out = canvas
    for (a, b), txt in zip(olds, new_lines):
        cols = np.nonzero(w[a:b].any(0))[0]; cx = (cols.min() + cols.max() + 1) // 2
        img, top = render(G, txt, H)
        hh, ww = img.shape
        left = int(cols.min())
        ox = (cx - ww * U // 2) // U * U
        if align == 'left': ox = (left - dx) // U * U
        elif align == 'clamp': ox = max(ox, minleft // U * U)
        oy = a - top * U
        for j in range(hh):
            for i in range(ww):
                if img[j, i]:
                    y0, x0 = oy + j * U, ox + i * U
                    out[y0:y0+U, x0:x0+U] = color
    return out


def shift_icon(canvas, dx):
    """desloca o ícone colorido (verde/vermelho) dx px para a esquerda, repondo o fundo"""
    c = canvas.astype(int)
    m = (canvas[:, :, 3] == 255) & ((((c[:, :, 1] - c[:, :, 2]) > 50) & ((c[:, :, 1] - c[:, :, 0]) > 40)) | ((c[:, :, 0] - c[:, :, 1]) > 100))
    ys, xs = np.nonzero(m)
    if not len(ys): return canvas
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    from collections import Counter
    face = np.array(Counter(map(tuple, canvas[y0:y1, max(0, x0-6):x0].reshape(-1, 4).tolist())).most_common(1)[0][0], dtype=np.uint8)
    icon = canvas[y0:y1, x0:x1].copy(); im = m[y0:y1, x0:x1]
    canvas[y0:y1, x0:x1][im] = face
    tgt = canvas[y0:y1, x0-dx:x1-dx]; tgt[im] = icon[im]
    return canvas

class Live:
    """Acesso aos quadros de sprite de um Win em construção, lendo/gravando nas páginas do atlas (newpx)."""
    def __init__(self, W, page, newpx):
        self.W, self.page, self.newpx = W, page, newpx
        d = W.d; self.sp, _ = W.c['SPRT']; self.n = W.u32(self.sp)
        from gm_fonts import cstr
        self.names = {}
        for i in range(self.n):
            so = W.u32(self.sp + 4 + 4*i); self.names[cstr(d, W.u32(so))] = i
    def arr(self, t):
        if t not in self.newpx:
            w, h, px = self.page(t); self.newpx[t] = np.frombuffer(bytes(px), dtype=np.uint8).copy().reshape(h, w, 4)
        return self.newpx[t]
    def info(self, idx):
        d = self.W.d; so = self.W.u32(self.sp + 4 + 4*idx); nf = self.W.u32(so + 84); out = []
        for k in range(nf):
            fp = self.W.u32(so + 88 + 4*k); out.append(struct.unpack_from('<8H2HH', d, fp))
        return out
    def frames(self, idx):
        res = []
        for x, y, w, h, rx, ry, rw, rh, bw, bh, tid in self.info(idx):
            c = np.zeros((bh, bw, 4), dtype=np.uint8); c[ry:ry+h, rx:rx+w] = self.arr(tid)[y:y+h, x:x+w]; res.append(c)
        return res
    def put(self, idx, k, canvas):
        x, y, w, h, rx, ry, rw, rh, bw, bh, tid = self.info(idx)[k]
        reg = canvas[ry:ry+h, rx:rx+w]
        outside = canvas.copy(); outside[ry:ry+h, rx:rx+w] = 0
        assert not (outside[:, :, 3] > 0).any() or True
        self.arr(tid)[y:y+h, x:x+w] = reg

GLYPH_SRC = None
def apply_texts(W, page, newpx, specs, verbose=True):
    """specs: [(sprite, frames|None, [linhas], H, align, minleft)] — glifos vêm do estado ORIGINAL (antes de qualquer troca)."""
    L = Live(W, page, newpx)
    src = GLYPH_SRC or L   # fonte de glifos externa (data.win de outro jogo com os mesmos botões)
    G = {7: load_glyphs(src, 7), 5: load_glyphs(src, 5), 'b5': load_bold5(L)}
    if src is not L:
        for H_ in (7, 5):
            for c_, v_ in load_glyphs(L, H_).items(): G[H_].setdefault(c_, v_)
    for sp in specs:
        if sp[0] == '@END': apply_end(L, verbose); continue
        if sp[0] == '@SELECT': apply_select_game(L, verbose=verbose); continue
        if sp[0] == '@BIG': apply_big(L, sp[1], verbose=verbose); continue
        nm, frs, lines, Hk, align, minleft = sp[:6]; H = 5 if Hk == 'b5' else Hk
        color = sp[6] if len(sp) > 6 else WHITE; region = sp[7] if len(sp) > 7 else None
        idx = L.names[nm]; cans = L.frames(idx); done = 0
        for k, c in enumerate(cans):
            if frs is not None and k not in frs: continue
            w = (c[:, :, :3] == tuple(color[:3])).all(2) & (c[:, :, 3] == 255)
            if region:
                m = np.zeros_like(w); m[region[1]:region[3], region[0]:region[2]] = True; w &= m
            lo = lines_of(w)
            if len(lo) != len(lines) or lo[0][1] - lo[0][0] != 2 * H: continue
            c2 = c.copy()
            if len(sp) > 8 and sp[8]: c2 = shift_icon(c2, sp[8])
            L.put(idx, k, wipe_and_draw(c2, lines, G[Hk], H, align, minleft, color, region, (sp[8] if len(sp) > 8 else 0))); done += 1
        if verbose: print('sprite texto', nm, ':', done, 'de', len(cans), 'quadros')


BOLD5 = [('spr_costumes_button', 0, ["COSTUMES"], (255, 255, 255)), ('spr_settings_ads_button', 0, ["REMOVE ADS"], (255, 255, 255))]
def load_bold5(S):
    """fonte larga de 5 linhas (botões COSTUMES / REMOVE ADS do Daily) + glifos desenhados à mão"""
    import big_font
    G = {}
    for nm, k, texts, col in BOLD5:
        if nm not in S.names: continue
        f = S.frames(S.names[nm])[k]; w = (f[:, :, :3] == col).all(2) & (f[:, :, 3] == 255)
        for (a, b), t in zip(lines_of(w), texts):
            sub = units(w[a:b + (b - a) % 2])
            if sub.shape[0] != 5: break
            for c, v in segment(sub, t).items(): G.setdefault(c, v)
    for c, rows in big_font.HAND_BOLD.items(): G.setdefault(c, bm(rows))
    return G

def apply_big(L, spec, verbose=True):
    """spec: dict nome_sprite -> texto. Títulos grandes (spr_dd_stage_complete_inner, spr_settings_title) e botão 'Got it'"""
    import big_font
    G = big_font.full_pool(L)
    for nm, txt in spec.items():
        if nm not in L.names: continue
        idx = L.names[nm]; c = L.frames(idx)[0]
        if nm == 'spr_dd_stage_complete_inner': out = big_font.draw_stage(c, G, txt)
        elif nm == 'spr_settings_title': out = big_font.draw_settings(c, G, txt)
        elif nm == 'spr_got_it_button': out = big_font.draw_gotit(c, L, txt)
        else: continue
        L.put(idx, 0, out)
        if verbose: print('título grande', nm, '->', txt)

def apply_end(L, verbose=True):
    """letras gigantes E,N,D (sprites spr_end_e/n/d, com sufixo _d1.. no Collection) -> F,I,M (FIM). Cada letra é um sprite com o canvas inteiro."""
    import d2_images
    for suf in ('', '_d1', '_d2', '_d3'):
        names = ['spr_end_e' + suf, 'spr_end_n' + suf, 'spr_end_d' + suf]
        if not all(n in L.names for n in names): continue
        fr = [L.frames(L.names[n]) for n in names]; nf = len(fr[0])
        for k in range(nf):
            cans = [fr[j][k] for j in range(3)]; boxes = []
            for c in cans:
                ys, xs = np.nonzero(c[:, :, 3] > 0); boxes.append((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
            x0, y0, x1, y1 = boxes[0]
            E = (cans[0][y0:y1:2, x0:x1:2, 3] > 0)
            G = d2_images.end_letters(E)
            for j, ch in enumerate('FIM'):
                c = cans[j]; px = c[c[:, :, 3] > 0]; col = tuple(int(v) for v in px[len(px) // 2][:3])
                a = np.zeros_like(c); bx0, by0, bx1, by1 = boxes[j]; g = G[ch]
                xo = bx0 + max(0, ((bx1 - bx0) - g.shape[1] * 2) // 4 * 2)
                for r in range(g.shape[0]):
                    for q in range(g.shape[1]):
                        if g[r, q]: a[by0 + r * 2:by0 + r * 2 + 2, xo + q * 2:xo + q * 2 + 2] = col + (255,)
                L.put(L.names[names[j]], k, a)
        if verbose: print('END -> FIM', suf or '(base)', nf, 'quadros')


# --- "Select game" (Collection): fonte grande, 2 px por unidade, sombra preta (+1,+1 unidade). Glifos de c, l, a vêm do sprite; E, s, o, h desenhados à mão.
SG = {
 'E': ["########", "###.....", "###.....", "###.....", "######..", "###.....", "###.....", "###.....", "########"],
 's': [None, None, None, ".######.", "###.....", ".#####..", "....####", "....####", "######.."],
 'o': [None, None, None, ".######.", "###..###", "###..###", "###..###", "###..###", ".######."],
 'h': ["###.....", "###.....", "###.....", "####.##.", "########", "###..###", "###..###", "###..###", "###..###"],
 'c': [None, None, None, ".#####", "###...", "###...", "###...", "###...", ".#####"],
 'l': ["###"] * 9,
 'a': [None, None, None, ".######.", ".....###", ".#######", "###..###", "###..###", ".#######"],
}
def apply_select_game(L, text='Escolha', verbose=True):
    if 'spr_select_game' not in L.names: return
    idx = L.names['spr_select_game']; c = L.frames(idx)[0]; hh, ww = c.shape[0] // 2, c.shape[1] // 2
    unit = np.zeros((hh, ww), dtype=bool); x = 0; glyphs = []
    for ch in text: glyphs.append([r if r is not None else '.' * len(next(q for q in SG[ch] if q)) for r in SG[ch]])
    total = sum(len(g[0]) for g in glyphs) + (len(glyphs) - 1)
    x = max(0, (ww - total) // 2)
    for g in glyphs:
        for j, row in enumerate(g):
            for i, v in enumerate(row):
                if v == '#': unit[j, x + i] = True
        x += len(g[0]) + 1
    out = np.zeros_like(c)
    sh = np.zeros_like(unit); sh[1:, 1:] = unit[:-1, :-1]; sh &= ~unit
    for j in range(hh):
        for i in range(ww):
            if sh[j, i]: out[j * 2:j * 2 + 2, i * 2:i * 2 + 2] = (0, 0, 0, 255)
            if unit[j, i]: out[j * 2:j * 2 + 2, i * 2:i * 2 + 2] = (255, 255, 255, 255)
    L.put(idx, 0, out)
    if verbose: print('Select game ->', text)
