"""Acrescenta letras acentuadas (Á À Â Ã Ç É Ê Í Ó Ô Õ Ú Ü) a uma fonte TTF pixelada de caixa alta (pixel = 64 unidades) copiando a letra-base e
desenhando os acentos como quadrados de pixel. uso: add_accents(bytes_ttf) -> bytes_ttf"""
import io
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables import ttProgram
PX = 64
ACC = {  # nome: lista de (dx, linha) relativos ao pixel central; linha 1 = logo acima da letra (com 1 pixel de vão), 2 = acima
 'acute': [(1, 2), (0, 1)], 'grave': [(-1, 2), (0, 1)], 'circ': [(0, 2), (-1, 1), (1, 1)],
 'tilde': [(-1, 2), (0, 2), (2, 2), (-2, 1), (1, 1)], 'diaer': [(-1, 1), (1, 1)], 'cedil': [(0, -1)],
}
MAP = {'Á': ('A', 'acute'), 'À': ('A', 'grave'), 'Â': ('A', 'circ'), 'Ã': ('A', 'tilde'), 'Ç': ('C', 'cedil'), 'É': ('E', 'acute'), 'Ê': ('E', 'circ'),
       'Í': ('I', 'acute'), 'Ó': ('O', 'acute'), 'Ô': ('O', 'circ'), 'Õ': ('O', 'tilde'), 'Ú': ('U', 'acute'), 'Ü': ('U', 'diaer'),
       'È': ('E', 'grave'), 'Ì': ('I', 'grave'), 'Ò': ('O', 'grave'), 'Ù': ('U', 'grave'), 'Ñ': ('N', 'tilde')}
def add_accents(data, chars=None, vgap=1):
    f = TTFont(io.BytesIO(data), recalcTimestamp=False); glyf = f['glyf']; cmap = f.getBestCmap(); order = list(f.getGlyphOrder())
    capH = max(glyf[cmap[ord(c)]].yMax for c in 'ABCDE')
    top = capH // PX
    for ch, (base, acc) in MAP.items():
        if chars is not None and ch not in chars: continue
        if ord(ch) in cmap or ord(base) not in cmap: continue
        bn = cmap[ord(base)]; bg = glyf[bn]
        coords, ends, flags = bg.getCoordinates(glyf)
        pts = list(coords); ends = list(ends); flags = list(flags)
        cx = ((bg.xMax - bg.xMin) // PX - 1) // 2 + bg.xMin // PX
        for dx, row in ACC[acc]:
            x0 = (cx + dx) * PX
            if row > 0: y0 = (top + vgap + (row - 1)) * PX
            else: y0 = -PX
            sq = [(x0, y0), (x0, y0 + PX), (x0 + PX, y0 + PX), (x0 + PX, y0)]   # horário = contorno externo
            pts += sq; flags += [1] * 4; ends.append(len(pts) - 1)
        g = Glyph(); g.numberOfContours = len(ends); g.coordinates = GlyphCoordinates(pts); g.endPtsOfContours = ends; g.flags = flags
        g.program = ttProgram.Program(); g.program.fromBytecode(b'')
        g.recalcBounds(glyf)
        name = 'uni%04X' % ord(ch)
        glyf.glyphs[name] = g; order.append(name)
        f['hmtx'].metrics[name] = (f['hmtx'].metrics[bn][0], g.xMin)
        for t in f['cmap'].tables:
            if t.isUnicode() and (t.format in (4, 12, 6, 0) or True): t.cmap[ord(ch)] = name
    f.setGlyphOrder(order); glyf.glyphOrder = order
    f['maxp'].numGlyphs = len(order)
    if 'post' in f and f['post'].formatType == 2.0: f['post'].extraNames = []; f['post'].mapping = {}
    buf = io.BytesIO(); f.save(buf); return buf.getvalue()


# ---- fonte pixelada "grossa" de caixa mista (ex.: ChevyRay - Thicket, 1 px = UPM/12, traço de 3 px) ----
# acentos: lista de (x0, x1, linha) relativos ao centro cx (em px); linha 1 = 1 px de vão acima da letra
ACC2 = {
 'acute': [(-1, 1, 1), (1, 3, 2)], 'grave': [(-1, 1, 1), (-3, -1, 2)] ,
 'circ': [(-1, 1, 2), (-3, -1, 1), (1, 3, 1)],
 'tilde': [(-2, 0, 2), (1, 2, 2), (-3, -2, 1), (0, 1, 1), (2, 3, 1)], 'diaer': [(-3, -1, 1), (1, 3, 1)], 'cedil': [(-1, 1, -1)],
}
ACC2['grave'] = [(-1, 1, 1), (-3, -1, 2)]
ACC2['acute'] = [(-1, 1, 1), (1, 3, 2)]
LOW = {'á': ('a', 'acute'), 'à': ('a', 'grave'), 'â': ('a', 'circ'), 'ã': ('a', 'tilde'), 'ç': ('c', 'cedil'), 'é': ('e', 'acute'), 'è': ('e', 'grave'),
       'ê': ('e', 'circ'), 'í': ('i', 'acute'), 'ó': ('o', 'acute'), 'ô': ('o', 'circ'), 'õ': ('o', 'tilde'), 'ú': ('u', 'acute'), 'ü': ('u', 'diaer')}
def add_accents2(data, px=None):
    f = TTFont(io.BytesIO(data), recalcTimestamp=False); glyf = f['glyf']; cmap = f.getBestCmap(); order = list(f.getGlyphOrder())
    upm = f['head'].unitsPerEm; px = px or upm / 12.0
    R = lambda v: int(round(v * px))
    capH = round(glyf[cmap[ord('A')]].yMax / px); xH = round(glyf[cmap[ord('e')]].yMax / px)
    todo = dict(LOW); todo.update({k.upper() if k != 'ß' else k: (v[0].upper(), v[1]) for k, v in LOW.items() if k not in 'ü' or True})
    todo.update({'Ü': ('U', 'diaer'), 'Ã': ('A', 'tilde'), 'Õ': ('O', 'tilde')})
    for ch, (base, acc) in todo.items():
        if ord(ch) in cmap or ord(base) not in cmap: continue
        bn = cmap[ord(base)]; bg = glyf[bn]
        coords, ends, flags = bg.getCoordinates(glyf)
        pts = list(coords); ends = list(ends); flags = list(flags)
        if base == 'i' and acc == 'acute':      # tira o pingo (último contorno)
            s = ends[-2] + 1; pts = pts[:s]; flags = flags[:s]; ends = ends[:-1]
        top = capH if base.isupper() else xH
        cx = (bg.xMin + bg.xMax) / 2 / px; cx = int(cx)
        for x0, x1, row in ACC2[acc]:
            if row > 0: y0 = top + row; y1 = y0 + 1
            else: y0 = -1; y1 = 0
            sq = [(R(cx + x0), R(y0)), (R(cx + x0), R(y1)), (R(cx + x1), R(y1)), (R(cx + x1), R(y0))]
            pts += sq; flags += [1] * 4; ends.append(len(pts) - 1)
        g = Glyph(); g.numberOfContours = len(ends); g.coordinates = GlyphCoordinates(pts); g.endPtsOfContours = ends; g.flags = flags
        g.program = ttProgram.Program(); g.program.fromBytecode(b''); g.recalcBounds(glyf)
        name = 'uni%04X' % ord(ch); glyf.glyphs[name] = g; order.append(name)
        f['hmtx'].metrics[name] = (f['hmtx'].metrics[bn][0], g.xMin)
        for t in f['cmap'].tables:
            if t.isUnicode(): t.cmap[ord(ch)] = name
    f.setGlyphOrder(order); glyf.glyphOrder = order; f['maxp'].numGlyphs = len(order)
    if 'post' in f and f['post'].formatType == 2.0: f['post'].extraNames = []; f['post'].mapping = {}
    buf = io.BytesIO(); f.save(buf); return buf.getvalue()
