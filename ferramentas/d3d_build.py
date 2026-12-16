"""Dadish 3D (Unity IL2CPP): gera saida/Dadish 3D/ com os arquivos modificados (mesmo layout da pasta do jogo)."""
import UnityPy, struct, sys, os, json, re, importlib.util, io, shutil
sys.path.insert(0, os.path.dirname(__file__)); sys.stdout.reconfigure(encoding='utf-8')
import u_scan, ttf_accents, d3d_signs, cfg
ROOT = os.path.join(os.path.dirname(__file__), '..')
GAME = os.environ.get('DADISH_GAME') or r'C:\Program Files (x86)\Steam\steamapps\common\Dadish 3D'
GDATA = os.path.join(GAME, 'Dadish 3D_Data')
BAK = os.path.join(ROOT, 'backup', 'Dadish 3D', 'Dadish 3D_Data')
SRC = os.path.join(ROOT, '3D', 'src_orig'); DATA = SRC + r'\Dadish 3D_Data'
def _lk(a, b):
    try: os.link(a, b)
    except OSError: shutil.copy2(a, b)
def make_src():
    """pasta com os arquivos ORIGINAIS: hardlinks do jogo + cópias do backup por cima (o jogo instalado já pode estar traduzido)"""
    if os.path.exists(SRC): shutil.rmtree(SRC)
    shutil.copytree(GDATA, DATA, copy_function=_lk)
    for dp, dn, fn in os.walk(BAK):
        for f in fn:
            sp = os.path.join(dp, f); dp2 = os.path.join(DATA, os.path.relpath(sp, BAK))
            os.remove(dp2); shutil.copy2(sp, dp2)
make_src()
OUT = os.path.join(ROOT, 'saida', 'Dadish 3D')
def load(p):
    sp = importlib.util.spec_from_file_location('m', p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
NOWRAP = ('INVERT Y AXIS', 'MUSIC', 'SOUND', 'TIMER', 'VIBRATION', 'POSSUM MODE', 'ON SCREEN CONTROLS')
if cfg.RELEASE:
    _TAB = json.load(open(os.path.join(cfg.TABELAS, 'unity_d3d.json'), encoding='utf-8')); _TH = _TAB['t']; LITH = {int(k): v for k, v in _TAB['lit'].items()}
    has = lambda s: cfg.h(s) in _TH; get = lambda s: _TH[cfg.h(s)][0]; nowrap = lambda s: bool(_TH[cfg.h(s)][1])
else:
    P1 = load(os.path.join(ROOT, 'lotes', 'd3d_pt1.py')).PT; UIM = load(os.path.join(ROOT, 'lotes', 'd3d_ui.py'))
    EN = json.load(open(os.path.join(ROOT, '3D', 'dialogos_en.json'), encoding='utf-8'))
    TR = dict(UIM.UI)
    for i, (s, _) in enumerate(EN):
        if s in TR and TR[s] != P1[i]: pass
        TR[s] = P1[i]
    has = lambda s: s in TR; get = lambda s: TR[s]; nowrap = lambda s: s.startswith(NOWRAP)
    LITH = {i: (cfg.h(en), pt) for i, (en, pt) in UIM.LIT.items()}
    if os.environ.get('DADISH_DUMP'):
        json.dump({'t': {cfg.h(k): [v, int(k.startswith(NOWRAP))] for k, v in TR.items()}, 'lit': {str(i): list(v) for i, v in LITH.items()}}, open(os.path.join(cfg.TABELAS, 'unity_d3d.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':')); print('tabela unity', len(TR), len(LITH))
        if os.environ.get('DADISH_DUMP_ONLY'): sys.exit(0)
def enc(s):
    b = s.encode('utf-8'); return struct.pack('<I', len(b)) + b + b'\0' * ((4 - len(b) % 4) % 4)
def patch_raw(raw):
    hits = [(off, s) for off, s in u_scan.scan(raw[24:]) if has(s)]
    if not hits: return None, 0
    raw = bytearray(raw)
    for off, s in sorted(hits, reverse=True):
        off += 24; ln = struct.unpack_from('<I', raw, off)[0]; old = 4 + ((ln + 3) & ~3)
        if nowrap(s) and struct.unpack_from('<f', raw, off - 4)[0] == 1.0 and struct.unpack_from('<i', raw, off - 12)[0] == 0:
            struct.pack_into('<i', raw, off - 12, 1)      # m_HorizontalOverflow = Overflow (o PT é mais longo: não quebrar linha p/ fora do botão)
        raw[off:off + old] = enc(get(s))
    return bytes(raw), len(hits)
env = UnityPy.load(DATA)
changed = {}; total = 0
for o in env.objects:
    if o.type.name == 'MonoBehaviour':
        raw = o.get_raw_data()
        if len(raw) < 28: continue
        new, n = patch_raw(raw)
        if new is not None:
            o.set_raw_data(new); total += n; changed[o.assets_file.name] = changed.get(o.assets_file.name, 0) + n
    elif o.type.name == 'Texture2D' and o.assets_file.name.endswith('resources.assets'):
        t = o.read()
        if 'help_sign' in t.m_Name:
            r = d3d_signs.patch(t.m_Name, t.image)
            if r is not None:
                t.image = r; t.save(); changed[o.assets_file.name] = changed.get(o.assets_file.name, 0) + 1
    elif o.type.name == 'Texture2D' and o.assets_file.name.endswith('sharedassets2.assets') and o.read().m_Name in ('spr_paused', 'spr_settings_button', 'spr_settings_button_down'):
        t = o.read()
        t.image = d3d_signs.paused_pt(t.image)[0] if t.m_Name == 'spr_paused' else d3d_signs.settings_pt(t.image)
        t.save(); changed[o.assets_file.name] = changed.get(o.assets_file.name, 0) + 1
    elif o.type.name == 'Font' and o.path_id == 372 and o.assets_file.name.endswith('sharedassets2.assets'):
        f = o.read(); f.m_FontData = ttf_accents.add_accents2(bytes(f.m_FontData)); f.save(); changed[o.assets_file.name] = changed.get(o.assets_file.name, 0) + 1
    elif o.type.name == 'Font' and o.path_id == 315 and o.assets_file.name.endswith('sharedassets0.assets'):
        f = o.read(); f.m_FontData = ttf_accents.add_accents(bytes(f.m_FontData)); f.save(); changed[o.assets_file.name] = changed.get(o.assets_file.name, 0) + 1
print('strings trocadas nos objetos:', total, 'arquivos:', len(changed))
os.makedirs(OUT + r'\Dadish 3D_Data', exist_ok=True)
for name, n in changed.items():
    fobj = env.files[name] if name in env.files else next(v for k, v in env.files.items() if os.path.basename(k) == os.path.basename(name))
    rel = os.path.join('Dadish 3D_Data', os.path.basename(name))
    dst = os.path.join(OUT, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(fobj.save()); print('  salvo', rel, n)
# --- global-metadata.dat
mp = DATA + r'\il2cpp_data\Metadata\global-metadata.dat'
d = bytearray(open(mp, 'rb').read()); h = list(struct.unpack_from('<8I', d, 0)); so, ss, do, ds = h[2:6]
data = bytearray(d[do:do + ds]); ents = []
for i in range(ss // 8): ents.append(list(struct.unpack_from('<2I', d, so + 8 * i)))
for i, (en, pt) in LITH.items():
    ln, idx = ents[i]; cur = bytes(d[do + idx:do + idx + ln]).decode('utf-8')
    assert cfg.h(cur) == en, (i, 'literal do código diferente: versão do jogo?')
    b = pt.encode('utf-8'); ents[i] = [len(b), len(data)]; data += b
for i, (ln, idx) in enumerate(ents): struct.pack_into('<2I', d, so + 8 * i, ln, idx)
pad = (-len(d)) % 16; d += b'\0' * pad
struct.pack_into('<I', d, 16, len(d)); struct.pack_into('<I', d, 20, len(data)); d += data
dst = os.path.join(OUT, r'Dadish 3D_Data\il2cpp_data\Metadata\global-metadata.dat'); os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'wb').write(d); print('metadata ok', len(LITH), 'literais')
