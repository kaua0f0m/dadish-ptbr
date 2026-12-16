"""Fonte grande (9 unidades de altura) do Daily Dadish: 'SETTINGS' (1 un = 2 px, branco + sombra cinza) e
'STAGE CLEAR' (1 un = 4 px, branco + contorno preto). Glifos vêm dos próprios sprites; os que faltam são desenhados à mão
em grade de unidades (9 linhas)."""
import numpy as np
def mask(a, col=(255, 255, 255)): return (a[:, :, :3] == col).all(2) & (a[:, :, 3] == 255)
def cut(m):
    cols = m.any(0); out = []; i = 0
    while i < len(cols):
        if cols[i]:
            j = i
            while j < len(cols) and cols[j]: j += 1
            out.append((i, j)); i = j
        else: i += 1
    return out
def show(g):
    for r in g: print(''.join('#' if v else '.' for v in r))
def pool(S):
    G = {}
    st = mask(S.frames(S.names['spr_settings_title'])[0]); ys = np.nonzero(st.any(1))[0]; st = st[ys.min():ys.max() + 1]
    for c, (a, b) in zip('SETTINGS', cut(st)): G.setdefault(c, st[:, a:b][::2, ::2])
    inn = mask(S.frames(S.names['spr_dd_stage_complete_inner'])[0])[28:76]; ys = np.nonzero(inn.any(1))[0]; inn = inn[ys.min():ys.max() + 1]
    for c, (a, b) in zip('STAGECLEAR', cut(inn)): G.setdefault(c, inn[:, a:b][::4, ::4])
    return G

# glifos que o jogo não tem (grade de unidades, 9 linhas, traço de 3 unidades como o resto)
HAND = {
 'F': ["######", "###...", "###...", "###...", "#####.", "###...", "###...", "###...", "###..."],
 'M': ["###...###", "####.####", "#########", "###.#.###", "###...###", "###...###", "###...###", "###...###", "###...###"],
 'D': ["######..", "###..###", "###..###", "###..###", "###..###", "###..###", "###..###", "###..###", "######.."],
 'U': ["###..###", "###..###", "###..###", "###..###", "###..###", "###..###", "###..###", "###..###", ".######."],
 'O': [".######.", "###..###", "###..###", "###..###", "###..###", "###..###", "###..###", "###..###", ".######."],
 'B': ["######..", "###..###", "###..###", "###..###", "#######.", "###..###", "###..###", "###..###", "######.."],
 '!': ["###", "###", "###", "###", "###", "###", "...", "###", "###"],
 'J': ["....###", "....###", "....###", "....###", "....###", "....###", "###.###", "###.###", ".#####."],
}
def full_pool(S):
    G = pool(S)
    for c, rows in HAND.items(): G.setdefault(c, np.array([[ch == '#' for ch in r] for r in rows], dtype=bool))
    return G
def layout(G, text, gap=1, space=4):
    """máscara (9, W) em unidades com o texto"""
    parts = []
    for ch in text:
        parts.append(None if ch == ' ' else G[ch])
    w = sum((space if p is None else p.shape[1]) + gap for p in parts) - gap
    m = np.zeros((9, w), dtype=bool); x = 0
    for p in parts:
        if p is None: x += space + gap; continue
        m[:, x:x + p.shape[1]] = p; x += p.shape[1] + gap
    return m

def white_px(G, text, unit, gap_px, space_px):
    parts = []
    for ch in text: parts.append(None if ch == ' ' else G[ch].repeat(unit, 0).repeat(unit, 1))
    w = sum((space_px if p is None else p.shape[1]) + gap_px for p in parts) - gap_px
    m = np.zeros((9 * unit, w), dtype=bool); x = 0
    for p in parts:
        if p is None: x += space_px + gap_px; continue
        m[:, x:x + p.shape[1]] = p; x += p.shape[1] + gap_px
    return m
def dilate(m, shape):
    """shape: lista de (dy,dx)"""
    out = np.zeros_like(m); H, W = m.shape
    for dy, dx in shape:
        ys0, ys1 = max(0, dy), min(H, H + dy); xs0, xs1 = max(0, dx), min(W, W + dx)
        out[ys0:ys1, xs0:xs1] |= m[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out
def disc(r, corner=0):
    return [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if abs(dy) + abs(dx) <= 2 * r - corner]

BLACK_SH = sorted({(dy + oy, dx) for oy in (0, 4) for dy in range(-4, 5) for dx in range(-4, 5)})
def draw_stage(canvas, G, text, cx=174, y_white=32, gap=2, space=16):
    """'STAGE CLEAR' (sprite spr_dd_stage_complete_inner): apaga faixa 28..76 e redesenha texto branco com contorno preto (4 px) + queda de 4 px."""
    c = canvas.copy(); c[28:76, :] = 0
    W = white_px(G, text, 4, gap, space - gap)
    x0 = cx - W.shape[1] // 2; x0 -= x0 % 2
    wm = np.zeros(c.shape[:2], dtype=bool); wm[y_white:y_white + W.shape[0], x0:x0 + W.shape[1]] = W
    blk = dilate(wm, BLACK_SH) & ~wm
    blk[:28] = False; blk[76:] = False
    c[blk] = (0, 0, 0, 255); c[wm] = (255, 255, 255, 255)
    return c
def draw_settings(canvas, G, text, color=(52, 52, 52)):
    c = canvas.copy(); c[:] = 0
    m = layout(G, text, gap=1)
    W = m.repeat(2, 0).repeat(2, 1)
    x0 = (c.shape[1] - W.shape[1]) // 2; x0 -= x0 % 2
    wm = np.zeros(c.shape[:2], dtype=bool); wm[0:W.shape[0], x0:x0 + W.shape[1]] = W
    sh = np.zeros_like(wm); sh[2:, 2:] = wm[:-2, :-2]; sh &= ~wm
    c[sh] = color + (255,); c[wm] = (255, 255, 255, 255)
    return c

# fonte "larga" de 5 linhas dos botões (COSTUMES / REMOVE ADS): glifos que faltam
HAND_BOLD = {
 'N': ["###..###", "####.###", "########", "###.####", "###..###"],
 'I': ["#####", ".###.", ".###.", ".###.", "#####"],
 'P': ["######.", "###.###", "###.###", "######.", "###...."],
 'F': ["#######", "###....", "######.", "###....", "###...."],
}
def draw_gotit(canvas, S, text, gap=1, space=4):
    """botão "Got it": texto branco (fonte do tutorial, 1 un = 2 px) sobre fundo transparente com moldura branca"""
    fr = S.frames(S.names['spr_tutorial_font']); cm = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!,'.?(`{@ *"
    G = {}
    for ch in set(text) - {' '}:
        a = fr[cm.index(ch)]; m = a[:, :, 3] > 0; ys, xs = np.nonzero(m)
        sub = m[:, xs.min():xs.max() + 1][::2, ::2]    # 30 linhas -> 15 un; linha base = linha 21 (orig.) -> 10
        G[ch] = sub
    base = 10
    parts = [None if ch == ' ' else G[ch] for ch in text]
    w = sum((space if p is None else p.shape[1]) + gap for p in parts) - gap
    mm = np.zeros((15, w), dtype=bool); x = 0
    for p in parts:
        if p is None: x += space + gap; continue
        mm[:, x:x + p.shape[1]] = p; x += p.shape[1] + gap
    ys, xs = np.nonzero(mm); mm = mm[ys.min():ys.max() + 1]
    # linha base do texto = fundo das letras sem descendente; centraliza pelo bbox original (y 16..33, x 116..187)
    c = canvas.copy(); inner = (c[:, :, :3] == 255).all(2) & (c[:, :, 3] == 255)
    box = np.zeros_like(inner); box[6:-6, 6:-6] = True
    c[inner & box] = 0
    W = mm.repeat(2, 0).repeat(2, 1)
    x0 = (c.shape[1] - W.shape[1]) // 2; x0 -= x0 % 2
    y0 = 16 + (18 - W.shape[0]) // 2; y0 -= y0 % 2
    blk = np.zeros(c.shape[:2], dtype=bool); blk[y0:y0 + W.shape[0], x0:x0 + W.shape[1]] = W
    c[blk] = (255, 255, 255, 255)
    return c
