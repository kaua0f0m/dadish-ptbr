"""Grava traduções num data.win do GameMaker (modo append-only) e cria glifos acentuados nas fontes de sprite.

build(src, dst, strings={idx: texto}, fonts=[(sprite_idx, map_idx)], accents='ÁÀÂÃÇÉÊÍÓÔÕÚÜ')
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gm_strings import chunks
from gm_fonts import cstr
import gm_tex

BASE = {'Á': 'A', 'À': 'A', 'Â': 'A', 'Ã': 'A', 'Ç': 'C', 'É': 'E', 'Ê': 'E', 'Í': 'I', 'Ó': 'O', 'Ô': 'O', 'Õ': 'O',
        'Ú': 'U', 'Ü': 'U', 'á': 'a', 'à': 'a', 'â': 'a', 'ã': 'a', 'ç': 'c', 'é': 'e', 'ê': 'e', 'í': 'i', 'ó': 'o',
        'ô': 'o', 'õ': 'o', 'ú': 'u', 'ü': 'u'}
ACC = {
    'acute':  ["....##", "...##.", "..##..", ".##..."],
    'grave':  ["##....", ".##...", "..##..", "...##."],
    'circ':   ["..##..", ".####.", "##..##"],
    'tilde':  [".##..#", "#..##."],
    'diaer':  ["##..##", "##..##"],
    'cedil':  ["#.", "##", ".#"],
}
KIND = {'Á': 'acute', 'À': 'grave', 'Â': 'circ', 'Ã': 'tilde', 'Ç': 'cedil', 'É': 'acute', 'Ê': 'circ', 'Í': 'acute',
        'Ó': 'acute', 'Ô': 'circ', 'Õ': 'tilde', 'Ú': 'acute', 'Ü': 'diaer'}
for k, v in list(KIND.items()):
    KIND[k.lower()] = v
GAP = 1


class Win:
    def __init__(self, path):
        self.d = bytearray(open(path, 'rb').read())
        self.c = chunks(bytes(self.d))
        self.orig_len = len(self.d)

    def u32(self, o): return struct.unpack_from('<I', self.d, o)[0]

    def append(self, data):
        while len(self.d) % 4: self.d.append(0)
        off = len(self.d); self.d += data
        return off

    def save(self, path):
        # o runner lê os chunks em sequência até o fim do FORM: os dados anexados têm de ficar
        # DENTRO do último chunk (senão são lidos como um chunk novo e o jogo crasha)
        last = max(self.c.items(), key=lambda kv: kv[1][0])
        pos, sz = last[1]
        assert pos + sz == self.orig_len, 'último chunk não termina no fim do arquivo'
        self.d[pos-4:pos] = struct.pack('<I', len(self.d) - pos)
        self.d[4:8] = struct.pack('<I', len(self.d) - 8)
        open(path, 'wb').write(self.d)


def dominant_top_color(px, w, h):
    from collections import Counter
    for y in range(h):
        cnt = Counter()
        for x in range(w):
            r, g, b, a = px[(y*w+x)*4:(y*w+x)*4+4]
            if a > 200: cnt[(r, g, b, a)] += 1
        if cnt: return cnt.most_common(1)[0][0]
    return (255, 255, 255, 255)


# --- fontes bitmap do GameMaker (chunk FONT) -------------------------------------------------------
# acentos em "pixels do jogo" (cada pixel do jogo = 2x2 pixels do atlas, como em fnt_dialog)
LOW_ACC = {'acute': [".#", "#."], 'grave': ["#.", ".#"], 'circ': [".#.", "#.#"], 'tilde': [".##..#", "#..##."], 'diaer': ["#.#"]}
CAP_ACC = {'acute': ["..##"], 'grave': ["##.."], 'circ': [".###"], 'tilde': [".##..#", "#..##."], 'diaer': ["#.#"]}
CEDIL = [".#", "#."]
FKIND = {'Á': 'acute', 'À': 'grave', 'Â': 'circ', 'Ã': 'tilde', 'É': 'acute', 'Ê': 'circ', 'Í': 'acute', 'Ó': 'acute',
         'Ô': 'circ', 'Õ': 'tilde', 'Ú': 'acute', 'Ü': 'diaer', 'Ç': 'cedil'}
for _k, _v in list(FKIND.items()):
    FKIND[_k.lower()] = _v
ALLACC = 'ÀÁÂÃÇÉÊÍÓÔÕÚÜàáâãçéêíóôõúü'


def _compress_cap(g, groups_to_drop=2, scale=2):
    """g: array (24, w, 4) com a maiúscula nas linhas 0..17. Remove `groups_to_drop` pixels de jogo de altura."""
    import numpy as np
    rows = [g[i*scale:(i+1)*scale] for i in range(len(g) // scale)]
    capn = 9
    body = rows[:capn]
    keep = list(range(capn))
    def same(a, b): return np.array_equal(body[a], body[b])
    dropped = 0
    for i in range(1, capn - 1):
        if dropped < groups_to_drop and i in keep and (i - 1) in keep and same(i, i - 1):
            keep.remove(i); dropped += 1
    for i in (4, 5, 3, 6, 2, 7):
        if dropped < groups_to_drop and i in keep:
            keep.remove(i); dropped += 1
    return np.concatenate([body[i] for i in keep], axis=0)


def add_bitfont_accents(W, fname, page, newpx, verbose=True, scale=2):
    import numpy as np
    d = W.d
    fp, _ = W.c['FONT']
    n = W.u32(fp)
    fo = [W.u32(fp + 4 + 4*i) for i in range(n)]
    for fi, o in enumerate(fo):
        if cstr(d, W.u32(o)) == fname: break
    else:
        raise KeyError(fname)
    tpag = W.u32(o + 28)
    tx, ty, tw, th, _, _, _, _, _, _, tid = struct.unpack_from('<8H2HH', d, tpag)
    HOFF = None   # posição da contagem de glifos (GM novo tem campos extras: +56 no Collection/Dadish 4)
    for cand in (48, 52, 56, 60):
        n_ = W.u32(o + cand)
        if 20 <= n_ <= 1000 and o + cand + 4 + 4 * n_ < len(d):
            gp0 = W.u32(o + cand + 4)
            if gp0 < len(d) - 20 and struct.unpack_from('<H', d, gp0)[0] < 128: HOFF = cand; break
    assert HOFF is not None, 'layout de FONT desconhecido'
    cnt = W.u32(o + HOFF)
    gptr = [W.u32(o + HOFF + 4 + 4*i) for i in range(cnt)]
    glyphs = {}
    for gp in gptr:
        ch, x, y, w, h, sh, off, kn = struct.unpack_from('<HHHHHhhH', d, gp)
        glyphs[ch] = (gp, x, y, w, h, sh, off, kn)
    if tid not in newpx:
        pw, ph, ppx = page(tid)
        newpx[tid] = np.frombuffer(bytes(ppx), dtype=np.uint8).copy().reshape(ph, pw, 4)
    px = newpx[tid]
    reg = px[ty:ty+th, tx:tx+tw]     # vista do atlas da fonte
    occ = reg[:, :, 3] > 0
    for ch, (gp, x, y, w, h, sh, off, kn) in glyphs.items():
        occ[y:y+h, x:x+w] = True
    newg = []
    cur_x, cur_y = 2, int(np.nonzero(occ.any(1))[0].max()) + 3
    rowh = 0
    for ch in ALLACC:
        b = BASE[ch]
        if ord(b) not in glyphs: continue
        gp, x, y, w, h, sh, off, kn = glyphs[ord(b)]
        base = reg[y:y+h, x:x+w].copy()
        kind = FKIND[ch]
        g = np.zeros_like(base)
        lower = ch.islower()
        white = (255, 255, 255, 255)
        if kind == 'cedil':
            g[:] = base
            bm = CEDIL; ax = (w - len(bm[0])*scale) // 2 + scale; ay = 18
            for j, rowtxt in enumerate(bm):
                for i, cc in enumerate(rowtxt):
                    if cc == '#': g[ay+j*scale:ay+(j+1)*scale, ax+i*scale:ax+(i+1)*scale] = white
        elif lower:
            g[:] = base
            if b == 'i': g[0:2*scale] = 0     # tira o pingo
            bm = LOW_ACC[kind]; bw_ = len(bm[0]) * scale
            ax = (w - bw_) // 2
            ay = 0 if kind != 'diaer' else 2*scale
            for j, rowtxt in enumerate(bm):
                for i, cc in enumerate(rowtxt):
                    if cc == '#': g[ay+j*scale:ay+(j+1)*scale, ax+i*scale:ax+(i+1)*scale] = white
        else:
            if kind == 'tilde':
                # til de 2 linhas: letra 1 pixel mais baixa (-1 de altura e linha de base 1 pixel abaixo)
                body = _compress_cap(base[:18], 1, scale); bot = 18 + scale
            else:
                body = _compress_cap(base[:18], 2, scale); bot = 18
            g[bot - len(body):bot] = body
            bm = CAP_ACC[kind]; bw_ = len(bm[0]) * scale
            ax = (w - bw_) // 2
            for j, rowtxt in enumerate(bm):
                for i, cc in enumerate(rowtxt):
                    if cc == '#': g[0+j*scale:0+(j+1)*scale, ax+i*scale:ax+(i+1)*scale] = white
        # procura lugar livre na parte de baixo do atlas
        if cur_x + w + 2 > tw: cur_x = 2; cur_y += rowh + 2; rowh = 0
        assert cur_y + h <= th, 'atlas da fonte sem espaço'
        reg[cur_y:cur_y+h, cur_x:cur_x+w] = g
        newg.append((ord(ch), cur_x, cur_y, w, h, sh, off))
        cur_x += w + 2; rowh = max(rowh, h)
    # novas estruturas de glifo + lista ordenada de ponteiros
    entries = {ch: gp for ch, (gp, *_r) in glyphs.items()}
    for ch, gx, gy, gw, gh, sh, off in newg:
        entries[ch] = W.append(struct.pack('<HHHHHhhH', ch, gx, gy, gw, gh, sh, off, 0))
    order = sorted(entries)
    head = bytes(d[o: o + HOFF])
    blob = head + struct.pack('<I', len(order)) + struct.pack('<%dI' % len(order), *[entries[c] for c in order])
    newo = W.append(blob)
    d[fp + 4 + 4*fi: fp + 8 + 4*fi] = struct.pack('<I', newo)
    if verbose: print('fonte bitmap', fname, ': +', len(newg), 'glifos (página', tid, ')')


def build(src, dst, strings=None, fonts=(), bitfonts=(), sprite_texts=None, accents='ÁÀÂÃÇÉÊÍÓÔÕÚÜ', tex_extra_rows=64, verbose=True):
    W = Win(src); d = W.d
    strings = dict(strings or {})
    sp, ssz = W.c['STRG']
    scount = W.u32(sp)
    def get_str(i):
        o = W.u32(sp + 4 + 4*i); l = W.u32(o); return bytes(d[o+4:o+4+l]).decode('utf-8')
    if fonts:
        # mapas de caracteres: acrescenta os acentos no fim (ordem = ordem dos quadros novos)
        maps = {m for _, m in fonts}
        ACC_OF = (lambda m: accents.get(m, accents.get('*', 'ÁÀÂÃÇÉÊÍÓÔÕÚÜ'))) if isinstance(accents, dict) else (lambda m: accents)
        for m in maps:
            strings[m] = strings.get(m, get_str(m)) + ACC_OF(m)
    # --- texturas
    tp, tsz = W.c['TXTR']
    ntex = W.u32(tp)
    texoff = [W.u32(tp + 4 + 4*i) for i in range(ntex)]
    STRIDE = texoff[1] - texoff[0] if ntex > 1 else 16
    PTR = 12 if STRIDE == 16 else 24   # GM novo (Collection): entrada de 28 bytes, ponteiro em +24
    gm_tex.NEW = (STRIDE != 16)
    pages = {}
    def page(i):
        if i not in pages:
            size, ptr = struct.unpack_from('<I', d, texoff[i] + 8)[0], struct.unpack_from('<I', d, texoff[i] + PTR)[0]
            pages[i] = list(gm_tex.decode(bytes(d[ptr:ptr+size])))   # w,h,px
        return pages[i]
    new_glyphs = []   # (w,h,rgba bytes)
    import numpy as np
    newpx = {}
    # --- sprites
    sprp, _ = W.c['SPRT']
    sprc = W.u32(sprp)
    if fonts:
        import numpy as np
        sprp_ = sprp
        composed = {}      # (fp, ch) -> dict
        sprite_plan = []
        for spr_idx, map_idx in fonts:
            so = W.u32(sprp + 4 + 4*spr_idx)
            name = cstr(d, W.u32(so))
            w, h = struct.unpack_from('<2i', d, so + 4)
            nf = W.u32(so + 84)
            frames = list(struct.unpack_from('<%dI' % nf, d, so + 88))
            m = get_str(map_idx)
            assert len(m) <= nf, (name, len(m), nf)
            tail = bytes(d[so + 88 + 4*nf: so + 88 + 4*nf + 4 + ((W.u32(so + 88 + 4*nf) * ((w+7)//8) * h + 3)//4)*4])
            keys = []
            for ch in ACC_OF(map_idx):
                b_ = BASE[ch]
                if b_ not in m:
                    continue
                fp = frames[m.index(b_)]
                key = (fp, ch)
                if key not in composed:
                    x, y, gw, gh, rx, ry, rw, rh, bw, bh, tid = struct.unpack_from('<8H2HH', d, fp)
                    pw, ph, ppx = page(tid)
                    arr = np.frombuffer(bytes(ppx), dtype=np.uint8).reshape(ph, pw, 4)[y:y+gh, x:x+gw]
                    col = dominant_top_color(arr.tobytes(), gw, gh)
                    kind = KIND[ch]; bm = ACC[kind]
                    aw = len(bm[0]); ah = len(bm)
                    # sombra (ex.: spr_cutscene_font_shadow tem sombra preta deslocada +2,+2)
                    A = arr
                    opaque = A[:, :, 3] > 0
                    colmask = opaque & (A[:, :, 0] == col[0]) & (A[:, :, 1] == col[1]) & (A[:, :, 2] == col[2])
                    other = opaque & ~colmask
                    sdx = sdy = 0; scol = None
                    if other.sum() > 4:
                        vals, cnts = np.unique(A[other].reshape(-1, 4), axis=0, return_counts=True)
                        scol = tuple(int(v) for v in vals[cnts.argmax()])
                        best = (-1, 0, 0)
                        for dyy in range(-3, 4):
                            for dxx in range(-3, 4):
                                if dxx == 0 and dyy == 0: continue
                                sh = np.zeros_like(colmask)
                                ys_, xs_ = np.nonzero(colmask)
                                ys2, xs2 = ys_ + dyy, xs_ + dxx
                                ok = (ys2 >= 0) & (ys2 < gh) & (xs2 >= 0) & (xs2 < gw)
                                sh[ys2[ok], xs2[ok]] = True
                                sc_ = int((sh & other).sum())
                                if sc_ > best[0]: best = (sc_, dxx, dyy)
                        sdx, sdy = best[1], best[2]
                    top = 0 if kind == 'cedil' else min(ah + GAP, ry)
                    bot = (ah + max(sdy, 0)) if kind == 'cedil' else 0
                    cw = max(gw, aw + max(sdx, 0)); chh = gh + top + bot
                    img = np.zeros((chh, cw, 4), dtype=np.uint8)
                    ox = (cw - gw) // 2
                    img[top:top+gh, ox:ox+gw] = arr
                    ax = ox + (gw - aw) // 2
                    ayy = top + gh if kind == 'cedil' else 0
                    if scol is not None:
                        for j, row in enumerate(bm):
                            for i, cc in enumerate(row):
                                if cc == '#':
                                    yy, xx = ayy + j + sdy, ax + i + sdx
                                    if 0 <= yy < chh and 0 <= xx < cw and img[yy, xx, 3] == 0: img[yy, xx] = scol
                    for j, row in enumerate(bm):
                        for i, cc in enumerate(row):
                            if cc == '#': img[ayy + j, ax + i] = col
                    composed[key] = dict(img=img, w=cw, h=chh, rx=rx - ox, ry=ry - top, bw=bw, bh=bh, tid=tid)
                keys.append(key)
            sprite_plan.append((spr_idx, name, so, nf, frames, tail, keys))
        # --- ocupação das páginas (TPAG + pixels não transparentes) e escolha do lugar dos glifos novos
        tpp, _ = W.c['TPAG']; ntp = W.u32(tpp)
        used = {}
        def used_mask(t):
            if t not in used:
                pw, ph, ppx = page(t)
                a = np.frombuffer(bytes(ppx), dtype=np.uint8).reshape(ph, pw, 4)[:, :, 3] > 0
                used[t] = a.copy()
            return used[t]
        for i in range(ntp):
            o = W.u32(tpp + 4 + 4*i)
            x, y, gw, gh, rx, ry, rw, rh, bw, bh, tid = struct.unpack_from('<8H2HH', d, o)
            if tid < ntex: used_mask(tid)[y:y+gh, x:x+gw] = True
        # Os glifos novos aparecem lidos na página vizinha (índice-1) pelo jogo; por segurança o mesmo pixel é
        # gravado no mesmo lugar das páginas t-1, t e t+1 e o TPAG aponta para t.
        def nb(t): return [u for u in (t - 1, t) if 0 <= u < ntex]
        best = None
        for t in range(ntex):
            if len({used_mask(u).shape for u in nb(t)}) != 1: continue   # páginas vizinhas de tamanhos diferentes (Collection)
            m_ = np.zeros_like(used_mask(t))
            for u in nb(t): m_ |= used_mask(u)
            fr_ = int((~m_).sum())
            if best is None or fr_ > best[0]: best = (fr_, t)
        t = best[1]
        group = nb(t)
        m_ = np.zeros_like(used_mask(t))
        for u in group: m_ |= used_mask(u)
        def place(m0):
            pos = {}; m2 = m0.copy()
            for key, g in sorted(composed.items(), key=lambda kv: -kv[1]['h']):
                gw2, gh2 = g['w'], g['h']
                ii = np.zeros((m2.shape[0] + 1, m2.shape[1] + 1), dtype=np.int32)
                ii[1:, 1:] = m2.astype(np.int32).cumsum(0).cumsum(1)
                H, Wd = m2.shape
                win = ii[gh2:, gw2:] - ii[:H-gh2+1, gw2:] - ii[gh2:, :Wd-gw2+1] + ii[:H-gh2+1, :Wd-gw2+1]
                ys, xs = np.nonzero(win == 0)
                if not len(ys): return None
                y0, x0 = int(ys[0]), int(xs[0])
                m2[y0:y0+gh2, x0:x0+gw2] = True
                pos[key] = (x0, y0)
            return pos
        pos = place(m_)
        if pos is None:   # atlas fragmentado (Dadish 4): cresce as páginas do grupo para baixo (linhas transparentes)
            R = 512
            for u in group:
                w_, h_, px_ = page(u)
                pages[u] = [w_, h_ + R, bytearray(bytes(px_)) + bytearray(R * w_ * 4)]
                used[u] = np.vstack([used[u], np.zeros((R, w_), dtype=bool)])
                if STRIDE != 16: d[texoff[u] + 16: texoff[u] + 20] = struct.pack('<I', h_ + R)
            m_ = np.vstack([m_, np.zeros((R, m_.shape[1]), dtype=bool)])
            pos = place(m_); assert pos is not None, 'sem espaço mesmo após crescer a página'
            if verbose: print('páginas', group, 'ganharam', R, 'linhas')
        for u in group:
            newpx[u] = np.frombuffer(bytes(page(u)[2]), dtype=np.uint8).copy().reshape(page(u)[1], page(u)[0], 4)
        for key, g in composed.items():
            x0, y0 = pos[key]
            for u in group:
                newpx[u][y0:y0+g['h'], x0:x0+g['w']] = g['img']
            g['tp'] = W.append(struct.pack('<8H2HH', x0, y0, g['w'], g['h'], g['rx'], g['ry'], g['w'], g['h'], g['bw'], g['bh'], t))
        if verbose: print('glifos novos: página', t, 'e vizinhas', group, len(composed), 'glifos')
        for spr_idx, name, so, nf, frames, tail, keys in sprite_plan:
            ptrs = [composed[k]['tp'] for k in keys]
            head = bytes(d[so: so + 84])
            blob = head + struct.pack('<I', nf + len(ptrs)) + struct.pack('<%dI' % nf, *frames) + struct.pack('<%dI' % len(ptrs), *ptrs) + tail
            newso = W.append(blob)
            d[sprp + 4 + 4*spr_idx: sprp + 8 + 4*spr_idx] = struct.pack('<I', newso)
            if verbose: print('sprite', name, 'frames', nf, '->', nf + len(ptrs))
    # --- fontes bitmap (FONT): glifos acentuados dentro do próprio atlas da fonte
    for fname in bitfonts:
        add_bitfont_accents(W, fname, page, newpx, verbose)
    if sprite_texts:
        import sprite_text
        sprite_text.apply_texts(W, page, newpx, sprite_texts, verbose)
    for t, px in newpx.items():
        blob = gm_tex.encode(page(t)[0], page(t)[1], px.tobytes())
        bo = W.append(blob)
        d[texoff[t]+8: texoff[t]+12] = struct.pack('<I', len(blob)); d[texoff[t]+PTR: texoff[t]+PTR+4] = struct.pack('<I', bo)
    # --- strings
    for idx, text in sorted(strings.items()):
        b = text.encode('utf-8')
        off = W.append(struct.pack('<I', len(b)) + b + b'\0')
        d[sp + 4 + 4*idx: sp + 8 + 4*idx] = struct.pack('<I', off)
    W.save(dst)
    if verbose: print('gravado', dst, len(d), 'bytes (original', W.orig_len, ')')
