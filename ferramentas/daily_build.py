"""Daily Dadish (GameMaker): reaproveita D3 por TEXTO IDÊNTICO + diálogos/UI próprios (lotes/d4_pt.py).  uso: python -I d4_build.py"""
import sys, os, json, re, difflib, importlib.util, shutil
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import gm_build
from gm_sprites import Sprites
ROOT = os.path.join(here, '..')
SRC = (os.environ.get('DADISH_GAME') or 'C:/Program Files (x86)/Steam/steamapps/common/Daily Dadish') + '/data.win'
BAK = os.path.join(ROOT, 'backup', 'Daily Dadish', 'data.win')
if not os.path.exists(BAK): os.makedirs(os.path.dirname(BAK), exist_ok=True); shutil.copy2(SRC, BAK)
OUT = os.path.join(ROOT, 'saida', 'Daily Dadish', 'data.win'); os.makedirs(os.path.dirname(OUT), exist_ok=True)
def load(p):
    sp = importlib.util.spec_from_file_location('m', p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
norm = lambda s: s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
def _dev_strings():
    col = json.load(open(os.path.join(ROOT, 'dados', 'str_Daily_Dadish.json'), encoding='utf-8'))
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
    P4_ = load(os.path.join(ROOT, 'lotes', 'd4_pt.py')); d4s = json.load(open(os.path.join(ROOT, 'dados', 'str_Dadish_4.json'), encoding='utf-8'))
    for k_, v_ in P4_.DIAL.items(): MAP[norm(d4s[k_])] = v_
    for k_, v_ in P4_.UI.items(): MAP[norm(k_)] = v_
    # textos próprios do Daily (diálogos, nomes de fase, tutorial/UI)
    DAILY = {}
    for f_ in ['daily_pt_%s.py' % c for c in 'abcdefgh'] + ['daily_nomes_a.py', 'daily_nomes_b.py', 'daily_ui_pt.py']:
        DAILY.update(load(os.path.join(ROOT, 'lotes', f_)).PT)
    EXTRA = DAILY; P4 = P4_
    strings = {}; fuzzy = []
    keys = [k for k in MAP if len(k) > 25]
    for i, s in enumerate(col):
        n = norm(s)
        if i in EXTRA: strings[i] = EXTRA[i]
        elif s in P4.UI: strings[i] = P4.UI[s]
        elif n in MAP and MAP[n] != s: strings[i] = MAP[n]
        elif len(n) > 40 and '|' in n and not re.search(r'^[A-Z]\d', n):
            b = difflib.get_close_matches(n, keys, n=1, cutoff=0.9)
            if b: strings[i] = MAP[b[0]]; fuzzy.append((i, n[:60], b[0][:60]))
    print('strings traduzidas:', len(strings), '| aproximadas:', len(fuzzy))
    for f in fuzzy: print('  ~', f)
    return col, strings
import cfg, gm_strings
if cfg.RELEASE:
    col = gm_strings.strings(BAK)[3]; strings = cfg.apply_table('daily', col); print('strings traduzidas:', len(strings))
else:
    col, strings = _dev_strings()
    if os.environ.get('DADISH_DUMP'): cfg.dump_table('daily', col, strings)
import struct
from gm_strings import chunks
def find_fonts(path):
    d = open(path, 'rb').read(); c = chunks(d); p, sz = c['CODE']; w = struct.unpack_from('<%dI' % (sz // 4), d, p)
    maps = [i for i, t in enumerate(col) if t.startswith('ABCDEFGHIJKLMNOPQRSTUVWXYZ') and len(t) < 90]; res = []
    for k in range(len(w) - 6):
        if w[k] == 0xc0060000 and w[k + 1] in maps:
            sp_ = None
            for j in range(k + 2, k + 8):
                if (w[j] >> 24) == 0x01 and (w[j] & 0xffffff) < 4000: sp_ = w[j] & 0xffffff; break
                if (w[j] >> 16) == 0x840f: sp_ = w[j] & 0xffff; break
            if sp_ is not None and (sp_, w[k + 1]) not in res: res.append((sp_, w[k + 1]))
    return res
fonts = find_fonts(BAK); print('fontes:', fonts)
names = set(Sprites(BAK).names)
ST = []; WHITE3 = (255, 255, 255)
def add(nm, *a):
    if nm in names: ST.append((nm,) + a)
for suf in ('on', 'off'):
    add('spr_rumble_button_' + suf, None, ['VIBRAÇÃO DO', 'CONTROLE'], 5, 'clamp', 12)
    add('spr_panic_button_' + suf, None, ['MODO PAPANETE'], 7, 'left', 0, WHITE3, None, 8)
    add('spr_fowlst_button_' + suf, None, ['MODO GALINHA'], 7, 'left', 0, WHITE3, None, 8)
add('spr_rumble_button_down', None, ['VIBRAÇÃO DO', 'CONTROLE'], 5, 'clamp', 12)
add('spr_panic_button_down', None, ['MODO PAPANETE'], 7, 'left', 0, WHITE3, None, 8)
add('spr_fowlst_button_down', None, ['MODO GALINHA'], 7, 'left', 0, WHITE3, None, 8)
for nm in ('spr_settings_restore_button', 'spr_settings_restore_button_down'): add(nm, None, ['RESTAURAR COMPRAS'], 7, 'center', 0)
for nm in ('spr_settings_ads_button', 'spr_settings_ads_button_down', 'spr_pause_ads_button', 'spr_pause_ads_button_down'): add(nm, None, ['SEM ANÚNCIOS'], 'b5', 'left', 0)
for nm in ('spr_costumes_button', 'spr_costumes_button_down'): add(nm, None, ['FANTASIAS'], 'b5', 'center', 0)
KEYC = [(123, 123, 107), (107, 105, 105)]
for nm in [n for n in names if re.fullmatch(r'spr_(start_key_hint|help_sign_[23]_keyboard(_off)?(_d\d)?)', n)]:
    for col_ in KEYC: add(nm, None, ['ESPAÇO'], 5, 'center', 0, col_)
for nm in [n for n in names if re.fullmatch(r'spr_help_sign_1_keyboard(_off)?(_d\d)?', n)]:
    add(nm, None, ['OU'], 5, 'center', 0, (255, 255, 255), (57, 55, 90, 75))
ST.append(('@END',))
ST.append(('@BIG', {'spr_dd_stage_complete_inner': 'MANDOU BEM!', 'spr_settings_title': 'AJUSTES', 'spr_got_it_button': 'Entendi'}))
print('sprites com texto:', len(ST))
import sprite_text
sprite_text.GLYPH_SRC = sprite_text.glyph_source(ROOT)
UP = 'ÁÀÂÃÇÉÊÍÓÔÕÚÜ'; LOWA = 'áàâãçéêíóôõúü'
ACCD = {m_: (UP + LOWA if 'abcdefghij' in col[m_] else UP) for _, m_ in fonts}; ACCD['*'] = UP
print('mapas com minúsculas:', [m_ for m_, a_ in ACCD.items() if m_ != '*' and len(a_) > len(UP)])
gm_build.build(BAK, OUT, strings=strings, fonts=fonts, bitfonts=['fnt_dialog'], sprite_texts=ST, accents=ACCD)
