"""Dadish Collection (GameMaker): reaproveita as traduções do D1/D2/D3 por TEXTO IDÊNTICO (ids diferentes) + poucos textos próprios.
uso: python -I col_build.py"""
import sys, os, json, re, difflib, importlib.util, shutil
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import gm_build
from gm_sprites import Sprites
ROOT = os.path.join(here, '..')
SRC = (os.environ.get('DADISH_GAME') or 'C:/Program Files (x86)/Steam/steamapps/common/Dadish Collection') + '/data.win'
BAK = os.path.join(ROOT, 'backup', 'Dadish Collection', 'data.win')
if not os.path.exists(BAK): os.makedirs(os.path.dirname(BAK), exist_ok=True); shutil.copy2(SRC, BAK)
OUT = os.path.join(ROOT, 'saida', 'Dadish Collection', 'data.win'); os.makedirs(os.path.dirname(OUT), exist_ok=True)
def load(p):
    sp = importlib.util.spec_from_file_location('m', p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
norm = lambda s: s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
def _dev_strings():
    col = json.load(open(os.path.join(ROOT, 'dados', 'str_Dadish_Collection.json'), encoding='utf-8'))
    # EN -> PT (prioridade: D1 < D2 < D3, o último vence)
    MAP = {}
    for pre in ('d1', 'd2'):
        pt = load(os.path.join(ROOT, 'lotes', pre + '_pt.py')).PT
        for e in json.load(open(os.path.join(ROOT, 'dados', pre + '_dialogos_en.json'), encoding='utf-8')): MAP[norm(e['en'])] = pt[e['id']]
    d3 = json.load(open(os.path.join(ROOT, 'dados', 'str_Dadish_3.json'), encoding='utf-8'))
    pt3 = json.load(open(os.path.join(ROOT, 'lotes', 'd3_dialogos_pt.json'), encoding='utf-8'))
    for e in json.load(open(os.path.join(ROOT, 'lotes', 'd3_dialogos_en.json'), encoding='utf-8')):
        if str(e['id']) in pt3: MAP[norm(e['en'])] = pt3[str(e['id'])]
    for f in ('d3_ui_pt.py', 'd3_ui_pt2.py'):
        for k, v in load(os.path.join(ROOT, 'lotes', f)).PT.items(): MAP[norm(d3[int(k)])] = v
    # textos próprios da Collection (UI de D1/D2 e piadas com diferença de uma palavra)
    EXTRA = load(os.path.join(ROOT, 'lotes', 'col_pt.py')).EXTRA
    strings = {}; fuzzy = []
    keys = [k for k in MAP if len(k) > 25]
    for i, s in enumerate(col):
        n = norm(s)
        if i in EXTRA: strings[i] = EXTRA[i]
        elif n in MAP and MAP[n] != s: strings[i] = MAP[n]
        elif len(n) > 40 and '|' in n and not re.search(r'^[A-Z]\d', n):
            b = difflib.get_close_matches(n, keys, n=1, cutoff=0.9)
            if b: strings[i] = MAP[b[0]]; fuzzy.append((i, n[:60], b[0][:60]))
    print('strings traduzidas:', len(strings), '| aproximadas:', len(fuzzy))
    for f in fuzzy: print('  ~', f)
    return col, strings
import cfg, gm_strings
if cfg.RELEASE:
    col = gm_strings.strings(BAK)[3]; strings = cfg.apply_table('col', col); print('strings traduzidas:', len(strings))
else:
    col, strings = _dev_strings()
    if os.environ.get('DADISH_DUMP'): cfg.dump_table('col', col, strings)
fonts = [(1408, 3324), (818, 3324), (313, 3324), (198, 3326), (869, 3326), (28, 3326)]
names = set(Sprites(BAK).names)
ST = []; WHITE3 = (255, 255, 255)
def add(nm, *a):
    if nm in names: ST.append((nm,) + a)
for suf in ('on', 'off'):
    add('spr_rumble_button_' + suf, None, ['VIBRAÇÃO DO', 'CONTROLE'], 5, 'clamp', 12)
    add('spr_panic_button_' + suf, None, ['MODO PÂNICO'], 7, 'left', 0, WHITE3, None, 8)
add('spr_rumble_button_down', None, ['VIBRAÇÃO DO', 'CONTROLE'], 5, 'clamp', 12)
add('spr_panic_button_down', None, ['MODO PÂNICO'], 7, 'left', 0, WHITE3, None, 8)
for nm in ('spr_settings_restore_button', 'spr_settings_restore_button_down'): add(nm, None, ['RESTAURAR COMPRAS'], 7, 'center', 0)
for nm in ('spr_settings_ads_button', 'spr_settings_ads_button_down', 'spr_pause_ads_button', 'spr_pause_ads_button_down'): add(nm, None, ['SEM ANÚNCIOS'], 7, 'left', 0)
KEYC = [(123, 123, 107), (107, 105, 105)]
for nm in [n for n in names if re.fullmatch(r'spr_(start_key_hint|help_sign_[23]_keyboard(_off)?(_d\d)?)', n)]:
    for col_ in KEYC: add(nm, None, ['ESPAÇO'], 5, 'center', 0, col_)
for nm in [n for n in names if re.fullmatch(r'spr_help_sign_1_keyboard(_off)?(_d\d)?', n)]:
    add(nm, None, ['OU'], 5, 'center', 0, (255, 255, 255), (57, 55, 90, 75))
ST.append(('@END',)); ST.append(('@SELECT',))
print('sprites com texto:', len(ST))
gm_build.build(BAK, OUT, strings=strings, fonts=fonts, bitfonts=['fnt_dialog'], sprite_texts=ST)
