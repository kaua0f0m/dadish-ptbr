"""Configuração comum dos builders (modo desenvolvimento x modo instalador) e tabelas de tradução indexadas por HASH do texto original
(nenhum texto em inglês vai para o repositório: só sha1[:14] do original -> tradução)."""
import os, sys, json, hashlib
RELEASE = os.environ.get('DADISH_RELEASE') == '1'
TABELAS = os.environ.get('DADISH_TABELAS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tabelas')
def h(s): return hashlib.sha1(s.encode('utf-8')).hexdigest()[:14]
def _sig(col): return h('\x00'.join(col[:300]) + str(len(col)))
def dump_table(key, col, strings):
    T = {}; I = {}
    for i, pt in sorted(strings.items()):
        k = h(col[i])
        if k in T and T[k] != pt: I[str(i)] = pt
        else: T[k] = pt
    X = [j for j, s in enumerate(col) if j not in strings and h(s) in T]      # strings que NÃO eram traduzidas mas teriam o mesmo hash
    out = {'n': len(col), 'sig': _sig(col), 't': T, 'i': I, 'x': X}
    chk = apply_table(key, col, out)
    assert chk == {int(k): v for k, v in strings.items()}, ('tabela não reproduz as strings', key, len(chk), len(strings))
    os.makedirs(TABELAS, exist_ok=True)
    json.dump(out, open(os.path.join(TABELAS, 'gm_%s.json' % key), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    print('tabela', key, 'hashes', len(T), 'por índice', len(I), 'exclusões', len(X))
    if os.environ.get('DADISH_DUMP_ONLY'): sys.exit(0)
def apply_table(key, col, tab=None):
    if tab is None: tab = json.load(open(os.path.join(TABELAS, 'gm_%s.json' % key), encoding='utf-8'))
    if tab['n'] != len(col) or tab['sig'] != _sig(col):
        print('AVISO: este jogo parece ser de outra versão (%d textos, esperado %d); a tradução pode ficar incompleta.' % (len(col), tab['n']))
    X = set(tab['x']); out = {}
    for i, s in enumerate(col):
        if str(i) in tab['i']: out[i] = tab['i'][str(i)]
        elif i not in X and h(s) in tab['t']: out[i] = tab['t'][h(s)]
    return out
