import sys, os, json, importlib.util
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import gm_build
SRC = (os.environ.get('DADISH_GAME') or 'C:/Program Files (x86)/Steam/steamapps/common/Dadish 3') + '/data.win'
BAK = os.path.join(here, '..', 'backup', 'Dadish 3', 'data.win')
src = BAK if os.path.exists(BAK) else SRC
OUT = os.path.join(here, '..', 'saida', 'Dadish 3', 'data.win')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
lotes = os.path.join(here, '..', 'lotes')
def _dev_strings():
    dial = {int(k): v for k, v in json.load(open(os.path.join(lotes, 'd3_dialogos_pt.json'), encoding='utf-8')).items()}
    spec = importlib.util.spec_from_file_location('ui', os.path.join(lotes, 'd3_ui_pt.py')); ui = importlib.util.module_from_spec(spec); spec.loader.exec_module(ui)
    strings = dict(dial); strings.update(ui.PT)
    spec2 = importlib.util.spec_from_file_location('ui2', os.path.join(lotes, 'd3_ui_pt2.py')); ui2 = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(ui2)
    strings.update(ui2.PT)
    col = json.load(open(os.path.join(here, '..', 'dados', 'str_Dadish_3.json'), encoding='utf-8'))
    return col, strings
import cfg, gm_strings
if cfg.RELEASE:
    col = gm_strings.strings(src)[3]; strings = cfg.apply_table('d3', col); print('strings traduzidas:', len(strings))
else:
    col, strings = _dev_strings()
    if os.environ.get('DADISH_DUMP'): cfg.dump_table('d3', col, strings)
# sprite fonts do loading_scene: (sprite, string de mapeamento)
fonts = [(85, 3138), (1098, 3138), (543, 3140), (656, 3140), (1236, 3140), (197, 3140)]
# textos desenhados em sprites: (sprite, quadros|None, linhas, altura da fonte, alinhamento, minleft)
ST = []
WHITE3 = (255, 255, 255)
for suf in ('on', 'off'):
    ST.append(('spr_rumble_button_' + suf, None, ['VIBRAÇÃO DO', 'CONTROLE'], 5, 'clamp', 12))
    ST.append(('spr_panic_button_' + suf, None, ['MODO PÂNICO'], 7, 'left', 0, WHITE3, None, 8))
ST.append(('spr_rumble_button_down', None, ['VIBRAÇÃO DO', 'CONTROLE'], 5, 'clamp', 12))
ST.append(('spr_panic_button_down', None, ['MODO PÂNICO'], 7, 'left', 0, WHITE3, None, 8))
for nm in ('spr_settings_restore_button', 'spr_settings_restore_button_down'):
    ST.append((nm, None, ['RESTAURAR COMPRAS'], 7, 'center', 0))
for nm in ('spr_settings_ads_button', 'spr_settings_ads_button_down', 'spr_pause_ads_button', 'spr_pause_ads_button_down'):
    ST.append((nm, None, ['SEM ANÚNCIOS'], 7, 'left', 0))

# teclas SPACE (duas cores de texto: tecla normal e tecla apagada) e "OR" das placas
KEYC = [(123, 123, 107), (107, 105, 105)]
for nm in ('spr_start_key_hint', 'spr_help_sign_2_keyboard', 'spr_help_sign_3_keyboard',
           'spr_help_sign_2_keyboard_off', 'spr_help_sign_3_keyboard_off'):
    for col in KEYC:
        ST.append((nm, None, ['ESPAÇO'], 5, 'center', 0, col))
for nm in ('spr_help_sign_1_keyboard', 'spr_help_sign_1_keyboard_off'):
    ST.append((nm, None, ['OU'], 5, 'center', 0, (255, 255, 255), (57, 55, 90, 75)))
ST.append(('@END',))   # END -> FIM
gm_build.build(src, OUT, strings=strings, fonts=fonts, bitfonts=['fnt_dialog'], sprite_texts=ST)
