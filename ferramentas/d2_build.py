"""Monta a tradução do Dadish 2 (Stencyl): gera os arquivos alterados em saida\\Dadish 2\\ (mesma estrutura do jogo).
Uso: python -I d2_build.py   (instalar = copiar saida\\Dadish 2\\* para a pasta do jogo; originais em backup\\Dadish 2\\)"""
import os, sys, json, re, shutil, importlib.util, collections
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import cfg, mbs, d2_fonts, d2_images, d2_exe
GAME = os.environ.get('DADISH_GAME') or 'C:/Program Files (x86)/Steam/steamapps/common/Dadish 2'
ROOT = os.path.join(here, '..'); OUT = os.path.join(ROOT, 'saida', 'Dadish 2'); BAK = os.path.join(ROOT, 'backup', 'Dadish 2')
def load(path):
    sp = importlib.util.spec_from_file_location('m', path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def orig(rel):
    """arquivo original: do backup se existir, senão do jogo (e salva backup)"""
    b = os.path.join(BAK, rel)
    if not os.path.exists(b):
        os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(os.path.join(GAME, rel), b)
    return b
def put(rel, data):
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data)
    return len(data)

sizes = {}
# --- diálogos
byfile = collections.defaultdict(dict)
if cfg.RELEASE:
    _T = json.load(open(os.path.join(cfg.TABELAS, 'stencyl_d2.json'), encoding='utf-8'))
    for nm, itens in _T['cenas'].items():
        _S = {j: t for j, _, t in mbs.strings(open(orig('assets/data/' + nm), 'rb').read())}
        for i, (hh, pt) in itens.items():
            if cfg.h(_S.get(int(i)) or '') == hh: byfile[nm][int(i)] = pt
            else: print('AVISO: texto diferente em', nm, i, '(versão do jogo?)')
else:
    PT = load(os.path.join(ROOT, 'lotes', 'd2_pt.py')).PT
    en = json.load(open(os.path.join(ROOT, 'dados', 'd2_dialogos_en.json'), encoding='utf-8'))
    extra = os.path.join(ROOT, 'lotes', 'd2_ui_pt.py')
    for e in en:
        for nm, i in e['loc']: byfile[nm][i] = PT[e['id']]
    if os.path.exists(extra):   # textos extras: {(arquivo, índice): texto}
        for (nm, i), t in load(extra).PT.items(): byfile[nm][i] = t
for nm, ch in byfile.items():
    rel = 'assets/data/' + nm
    d = open(orig(rel), 'rb').read()
    sizes[rel] = put(rel, mbs.set_strings(d, ch))
print('cenas alteradas:', len(byfile))
# --- fontes
for n in (228, 229, 102, 165, 168):
    f, p = 'assets/graphics/1x/font-%d.fnt' % n, 'assets/graphics/1x/font-%d.png' % n
    of, op = orig(f), orig(p); tf, tp = os.path.join(OUT, f), os.path.join(OUT, p)
    os.makedirs(os.path.dirname(tf), exist_ok=True)
    k = d2_fonts.patch(of, op, tf, tp)
    sizes[f] = os.path.getsize(tf); sizes[p] = os.path.getsize(tp)
    print('fonte', n, '+', k, 'glifos')
# fontes dos créditos (só Ê, para '...A VOCÊ!')
for n in (1052, 1053):
    f, p = 'assets/graphics/1x/font-%d.fnt' % n, 'assets/graphics/1x/font-%d.png' % n
    of, op = orig(f), orig(p); tf, tp = os.path.join(OUT, f), os.path.join(OUT, p)
    d2_fonts.patch(of, op, tf, tp, chars='Ê'); sizes[f] = os.path.getsize(tf); sizes[p] = os.path.getsize(tp)
    print('fonte de créditos', n, '+Ê')
# --- imagens com texto (botões, FIM). Fonte de 7 unidades vem do data.win ORIGINAL do Dadish 3 (backup)
for sid in [s_[0] for s_ in d2_images.SPECS] + [520]:
    for f in d2_images.frames_of(GAME, sid): orig('assets/graphics/1x/' + os.path.basename(f))
import sprite_text
fonts = d2_images.load_fonts(BAK, sprite_text.glyph_source(ROOT))
sizes.update(d2_images.patch_all(BAK, OUT, fonts)); sizes.update(d2_images.patch_end(BAK, OUT))
# --- executável (PRESS ANY KEY e créditos)
if cfg.RELEASE:
    import re as _re
    _X = _T['exe']; _raw = open(orig('Dadish 2 PC.exe'), 'rb').read(); _seen = {}
    for _m in _re.finditer(rb'\x00\x00\x10\x80([\x20-\x7e]+)\x00', _raw):
        _s = _m.group(1).decode('ascii')
        if cfg.h(_s) in _X and cfg.h(_s) not in _seen: _seen[cfg.h(_s)] = _s
    EXE = [(_seen[hh], d2_exe.esc(v[0])) + tuple(v[1:]) for hh, v in _X.items() if hh in _seen]   # mesma ordem do desenvolvimento
    print('exe: %d textos encontrados de %d' % (len(EXE), len(_X)))
else:
    EXE = [(t[0], d2_exe.esc(t[1])) + tuple(t[2:]) for t in load(os.path.join(ROOT, 'lotes', 'd2_exe_pt.py')).todos()]
exe_rel = 'Dadish 2 PC.exe'; put(exe_rel, d2_exe.patch_exe(open(orig(exe_rel), 'rb').read(), EXE))
# --- manifest: tamanhos
mf = 'manifest/default.json'
m = open(orig(mf), encoding='utf-8').read()
for rel, sz in sizes.items():
    enc = rel.replace('/', '%2F')
    pat = re.compile(r'(' + re.escape(enc) + r')(R2i|y4:sizei)(\d+)')
    assert pat.search(m), rel
    m = pat.sub(lambda mm: mm.group(1) + mm.group(2) + str(sz), m, count=1)
put(mf, m.encode('utf-8'))
print('manifest atualizado;', len(sizes), 'arquivos')
