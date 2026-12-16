"""Monta a tradução do Dadish (Stencyl): gera os arquivos alterados em saida\\Dadish\\ (mesma estrutura do jogo).
Uso: python -I d2_build.py   (instalar = copiar saida\\Dadish\\* para a pasta do jogo; originais em backup\\Dadish\\)"""
import os, sys, json, re, shutil, importlib.util, collections
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import cfg, mbs, d2_fonts, d2_exe, d2_images
d2_images.RUMBLE_ID = 727
SPECS1 = [(686, [0, 1], ['CONTINUAR'], 9, 'center'), (534, [0, 1], ['IR'], 12, 'center'), (727, [0, 1, 2], ['VIBRAR'], 7, 'center')]
GAME = os.environ.get('DADISH_GAME') or 'C:/Program Files (x86)/Steam/steamapps/common/Dadish'
ROOT = os.path.join(here, '..'); OUT = os.path.join(ROOT, 'saida', 'Dadish 1'); BAK = os.path.join(ROOT, 'backup', 'Dadish 1')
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
    _T = json.load(open(os.path.join(cfg.TABELAS, 'stencyl_d1.json'), encoding='utf-8'))
    for nm, itens in _T['cenas'].items():
        _S = {j: t for j, _, t in mbs.strings(open(orig('assets/data/' + nm), 'rb').read())}
        for i, (hh, pt) in itens.items():
            if cfg.h(_S.get(int(i)) or '') == hh: byfile[nm][int(i)] = pt
            else: print('AVISO: texto diferente em', nm, i, '(versão do jogo?)')
else:
    PT = load(os.path.join(ROOT, 'lotes', 'd1_pt.py')).PT
    en = json.load(open(os.path.join(ROOT, 'dados', 'd1_dialogos_en.json'), encoding='utf-8'))
    extra = os.path.join(ROOT, 'lotes', 'd1_ui_pt.py')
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
# fontes de créditos/UI em maiúsculas (Ê e Á)
for n in (441, 479, 526):
    f, p = 'assets/graphics/1x/font-%d.fnt' % n, 'assets/graphics/1x/font-%d.png' % n
    of, op = orig(f), orig(p); tf, tp = os.path.join(OUT, f), os.path.join(OUT, p)
    d2_fonts.patch(of, op, tf, tp, chars='ÊÁ'); sizes[f] = os.path.getsize(tf); sizes[p] = os.path.getsize(tp)
    print('fonte de créditos', n, '+ÊÁ')
# --- imagens com texto (CONTINUAR, IR, VIBRAR, FIM); fonte de 7 unidades do data.win ORIGINAL do Dadish 3
for sid in [x[0] for x in SPECS1] + [520]:
    for f in d2_images.frames_of(GAME, sid): orig('assets/graphics/1x/' + os.path.basename(f))
import sprite_text
fonts = d2_images.load_fonts(BAK, sprite_text.glyph_source(ROOT))
sizes.update(d2_images.patch_all(BAK, OUT, fonts, SPECS1)); sizes.update(d2_images.patch_end(BAK, OUT))
# --- executável (PRESS ANY KEY e créditos)
if cfg.RELEASE:
    import re as _re
    _X = _T['exe']; _raw = open(orig('Dadish PC.exe'), 'rb').read(); _seen = {}
    for _m in _re.finditer(rb'\x00\x00\x10\x80([\x20-\x7e]+)\x00', _raw):
        _s = _m.group(1).decode('ascii')
        if cfg.h(_s) in _X and cfg.h(_s) not in _seen: _seen[cfg.h(_s)] = _s
    EXE = [(_seen[hh], d2_exe.esc(v[0])) + tuple(v[1:]) for hh, v in _X.items() if hh in _seen]   # mesma ordem do desenvolvimento
    print('exe: %d textos encontrados de %d' % (len(EXE), len(_X)))
else:
    EXE = [(t[0], d2_exe.esc(t[1])) + tuple(t[2:]) for t in load(os.path.join(ROOT, 'lotes', 'd1_exe_pt.py')).todos()]
exe_rel = 'Dadish PC.exe'; put(exe_rel, d2_exe.patch_exe(open(orig(exe_rel), 'rb').read(), EXE))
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
