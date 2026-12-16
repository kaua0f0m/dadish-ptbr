# -*- coding: utf-8 -*-
"""Instalador da tradução PT-BR da série Dadish (Dadish 1, 2, 3, 4, Daily Dadish, Dadish Collection e Dadish 3D).

Uso:
  python instalar.py                              menu interativo
  python instalar.py --instalar d3 d4             instala só nos jogos indicados (um a um; "todos" só se pedir)
  python instalar.py --desinstalar d3             restaura os arquivos originais de um jogo
  python instalar.py --listar                     mostra os jogos encontrados e o estado de cada um
  python instalar.py --pasta d3="D:\\Jogos\\Dadish 3" --instalar d3

Jogos: d1 (Dadish), d2 (Dadish 2), d3 (Dadish 3), d4 (Dadish 4), daily (Daily Dadish), col (Dadish Collection), d3d (Dadish 3D)

Como funciona: o instalador lê os arquivos do SEU jogo, troca os textos pelos da tradução (tabelas em tabelas/, indexadas por hash:
não há texto em inglês nem arquivo do jogo neste repositório), refaz as fontes e as imagens com texto a partir das do próprio jogo
e grava de volta. Os originais ficam guardados em <pasta do jogo>\\_backup_ptbr, de onde a desinstalação os restaura.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time

AQUI = os.path.dirname(os.path.abspath(__file__))
BACKUP = '_backup_ptbr'
JOGOS = {   # chave: (nome na pasta do Steam, arquivo de build, pasta de saída em saida\, nome amigável)
    'd1': ('Dadish', 'd1_build.py', 'Dadish 1', 'Dadish'),
    'd2': ('Dadish 2', 'd2_build.py', 'Dadish 2', 'Dadish 2'),
    'd3': ('Dadish 3', 'build_d3.py', 'Dadish 3', 'Dadish 3'),
    'd4': ('Dadish 4', 'd4_build.py', 'Dadish 4', 'Dadish 4'),
    'daily': ('Daily Dadish', 'daily_build.py', 'Daily Dadish', 'Daily Dadish'),
    'col': ('Dadish Collection', 'col_build.py', 'Dadish Collection', 'Dadish Collection'),
    'd3d': ('Dadish 3D', 'd3d_build.py', 'Dadish 3D', 'Dadish 3D'),
}
ARQUIVO_CHAVE = {'d1': 'Dadish PC.exe', 'd2': 'Dadish 2 PC.exe', 'd3': 'data.win', 'd4': 'data.win', 'daily': 'data.win', 'col': 'data.win',
                 'd3d': os.path.join('Dadish 3D_Data', 'globalgamemanagers')}
DEPENDENCIAS = {'numpy': 'numpy', 'PIL': 'pillow', 'fontTools': 'fonttools'}
DEP_UNITY = {'UnityPy': 'UnityPy'}


# ---------------------------------------------------------------- achar os jogos
def bibliotecas_steam():
    pastas = []
    try:
        import winreg
        for raiz, sub, nome in ((winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
                                (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath'),
                                (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Valve\Steam', 'InstallPath')):
            try:
                with winreg.OpenKey(raiz, sub) as k: pastas.append(winreg.QueryValueEx(k, nome)[0])
            except OSError: pass
    except ImportError: pass
    pastas += [r'C:\Program Files (x86)\Steam', r'C:\Program Files\Steam', os.path.expanduser('~/.steam/steam'), os.path.expanduser('~/.local/share/Steam')]
    libs = []
    for p in pastas:
        p = os.path.normpath(p)
        if os.path.isdir(p) and p not in libs: libs.append(p)
        vdf = os.path.join(p, 'steamapps', 'libraryfolders.vdf')
        if os.path.isfile(vdf):
            try:
                for m in re.finditer(r'"path"\s+"([^"]+)"', open(vdf, encoding='utf-8', errors='ignore').read()):
                    q = os.path.normpath(m.group(1).replace('\\\\', '\\'))
                    if os.path.isdir(q) and q not in libs: libs.append(q)
            except OSError: pass
    for letra in 'CDEFGH':      # bibliotecas comuns fora do registro
        for suf in (r'SteamLibrary', r'Steam', r'Games\SteamLibrary'):
            q = '%s:\\%s' % (letra, suf)
            if os.path.isdir(q) and q not in libs: libs.append(q)
    return libs


def achar_jogos(manual):
    achados = dict(manual)
    for lib in bibliotecas_steam():
        comum = os.path.join(lib, 'steamapps', 'common')
        for k, (pasta, _, _, _) in JOGOS.items():
            if k in achados: continue
            p = os.path.join(comum, pasta)
            if os.path.isfile(os.path.join(p, ARQUIVO_CHAVE[k])): achados[k] = p
    return achados


def estado(pasta):
    return 'traduzido' if os.path.isfile(os.path.join(pasta, BACKUP, 'instalado.json')) else 'original'


# ---------------------------------------------------------------- dependências
def checar_dependencias(chaves, auto):
    faltam = []
    for mod, pacote in list(DEPENDENCIAS.items()) + (list(DEP_UNITY.items()) if 'd3d' in chaves else []):
        try: __import__(mod)
        except ImportError: faltam.append(pacote)
    if not faltam: return True
    print('Faltam bibliotecas do Python:', ', '.join(faltam))
    if not auto:
        r = input('Instalar agora com o pip? [S/n] ').strip().lower()
        if r not in ('', 's', 'sim', 'y', 'yes'): return False
    return subprocess.call([sys.executable, '-m', 'pip', 'install'] + faltam) == 0


# ---------------------------------------------------------------- operações
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def arquivos_em(pasta):
    for dp, _, fs in os.walk(pasta):
        for f in fs:
            p = os.path.join(dp, f); yield os.path.relpath(p, pasta), p


def preparar_trabalho(chave, achados, trabalho):
    """monta a pasta de trabalho: ferramentas + tabelas + originais (do backup, se o jogo já estiver traduzido)"""
    shutil.copytree(os.path.join(AQUI, 'ferramentas'), os.path.join(trabalho, 'ferramentas'), ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(os.path.join(AQUI, 'tabelas'), os.path.join(trabalho, 'tabelas'))
    nome = JOGOS[chave][0]; jogo = achados[chave]; bk = os.path.join(jogo, BACKUP)
    if os.path.isdir(bk):      # o jogo já tem a tradução: os originais estão no backup
        destino = os.path.join(trabalho, 'backup', {'d1': 'Dadish 1'}.get(chave, nome))
        for rel, p in arquivos_em(bk):
            if rel == 'instalado.json': continue
            os.makedirs(os.path.dirname(os.path.join(destino, rel)), exist_ok=True); shutil.copy2(p, os.path.join(destino, rel))
        if chave == 'd3d': # o backup do 3D fica sob Dadish 3D_Data; o builder espera backup\Dadish 3D\Dadish 3D_Data
            pass

    if 'd3' in achados and chave != 'd3':
        d3 = achados['d3']; orig = os.path.join(d3, BACKUP, 'data.win')
        orig = orig if os.path.isfile(orig) else os.path.join(d3, 'data.win')
        if os.path.isfile(orig):
            os.makedirs(os.path.join(trabalho, 'backup', 'Dadish 3'), exist_ok=True); shutil.copy2(orig, os.path.join(trabalho, 'backup', 'Dadish 3', 'data.win'))


def instalar(chave, achados, silencioso=False):
    pasta, build, saida, amigavel = JOGOS[chave]; jogo = achados[chave]
    print('\n=== %s ===\n  pasta: %s' % (amigavel, jogo))
    trabalho = tempfile.mkdtemp(prefix='dadish_ptbr_')
    try:
        preparar_trabalho(chave, achados, trabalho)
        env = dict(os.environ, DADISH_RELEASE='1', DADISH_GAME=jogo, DADISH_TABELAS=os.path.join(trabalho, 'tabelas'), PYTHONIOENCODING='utf-8')
        t0 = time.time()
        log = os.path.join(trabalho, 'log.txt')
        with open(log, 'w', encoding='utf-8') as lf:
            r = subprocess.run([sys.executable, '-I', os.path.join(trabalho, 'ferramentas', build)], cwd=trabalho, env=env,
                               stdout=lf, stderr=subprocess.STDOUT)
        saida_dir = os.path.join(trabalho, 'saida', saida)
        if r.returncode != 0 or not os.path.isdir(saida_dir):
            print('  FALHOU (veja o final do log):'); print('  ' + '\n  '.join(open(log, encoding='utf-8', errors='replace').read().splitlines()[-12:]))
            shutil.copy2(log, os.path.join(AQUI, 'erro_%s.txt' % chave)); print('  log salvo em erro_%s.txt' % chave)
            return False
        for l in open(log, encoding='utf-8', errors='replace').read().splitlines():
            if l.startswith('AVISO'): print('  ' + l)
        novos = list(arquivos_em(saida_dir))
        bk = os.path.join(jogo, BACKUP); os.makedirs(bk, exist_ok=True)
        meta_p = os.path.join(bk, 'instalado.json')
        meta = json.load(open(meta_p, encoding='utf-8')) if os.path.isfile(meta_p) else {'modificados': [], 'novos': []}
        for rel, _ in novos:           # 1) backup do original (só na primeira vez)
            orig = os.path.join(jogo, rel); dest = os.path.join(bk, rel)
            if rel in meta['modificados'] or rel in meta['novos']: continue
            if os.path.isfile(orig):
                os.makedirs(os.path.dirname(dest), exist_ok=True); shutil.copy2(orig, dest); meta['modificados'].append(rel)
            else: meta['novos'].append(rel)
        json.dump(meta, open(meta_p, 'w', encoding='utf-8'), indent=1)
        for rel, p in novos:           # 2) grava e confere
            destino = os.path.join(jogo, rel); os.makedirs(os.path.dirname(destino), exist_ok=True)
            try: shutil.copy2(p, destino)
            except PermissionError:
                print('  ERRO: não consegui gravar %s — feche o jogo e tente de novo.' % rel); return False
            if md5(p) != md5(destino): print('  ERRO: arquivo gravado diferente: %s' % rel); return False
        print('  OK: %d arquivos gravados em %.0fs. Original guardado em %s' % (len(novos), time.time() - t0, BACKUP))
        return True
    finally:
        shutil.rmtree(trabalho, ignore_errors=True)


def desinstalar(chave, achados):
    jogo = achados[chave]; bk = os.path.join(jogo, BACKUP); meta_p = os.path.join(bk, 'instalado.json')
    print('\n=== %s ===' % JOGOS[chave][3])
    if not os.path.isfile(meta_p): print('  nada a desfazer (não está traduzido).'); return True
    meta = json.load(open(meta_p, encoding='utf-8'))
    try:
        for rel in meta['modificados']: shutil.copy2(os.path.join(bk, rel), os.path.join(jogo, rel))
        for rel in meta['novos']:
            try: os.remove(os.path.join(jogo, rel))
            except FileNotFoundError: pass
    except PermissionError:
        print('  ERRO: feche o jogo e tente de novo.'); return False
    shutil.rmtree(bk, ignore_errors=True); print('  restaurado.'); return True


# ---------------------------------------------------------------- interface
def listar(achados):
    print('Jogos da série Dadish:')
    for n, (k, (pasta, _, _, nome)) in enumerate(JOGOS.items(), 1):
        print('  [%d] %-8s %-18s %s' % (n, k, nome, ('[%s]  %s' % (estado(achados[k]), achados[k])) if k in achados else '(não encontrado)'))


def escolher(achados, texto):
    """o usuário escolhe os jogos pelo número ou pela chave; cada jogo é instalado/desinstalado por si"""
    chaves = list(JOGOS)
    r = input('%s (números ou chaves separados por espaço, ex.: 3 d4; "todos" para todos; Enter volta): ' % texto).split()
    out = []
    for x in r:
        if x.lower() == 'todos': out = [k for k in chaves if k in achados]; break
        k = chaves[int(x) - 1] if x.isdigit() and 1 <= int(x) <= len(chaves) else x
        if k in achados: out.append(k)
        else: print('  ignorado: %s (não encontrado)' % x)
    return out


def menu(achados, auto):
    while True:
        print(); listar(achados)
        print('\n[1] Instalar a tradução   [2] Desinstalar (volta ao original)   [0] Sair')
        op = input('> ').strip()
        if op == '0': return
        if op == '1':
            escolha = escolher(achados, 'Instalar em quais jogos?')
            if escolha and checar_dependencias(escolha, auto):
                for k in escolha: instalar(k, achados)
        elif op == '2':
            for k in escolher(achados, 'Desinstalar de quais jogos?'): desinstalar(k, achados)


def main():
    ap = argparse.ArgumentParser(description='Tradução PT-BR da série Dadish (cada jogo é instalado e desinstalado separadamente)')
    ap.add_argument('--instalar', nargs='+', metavar='JOGO', help='jogos a instalar (d1 d2 d3 d4 daily col d3d) ou "todos"')
    ap.add_argument('--desinstalar', nargs='+', metavar='JOGO', help='jogos a desinstalar ou "todos"')
    ap.add_argument('--listar', action='store_true'); ap.add_argument('--pasta', action='append', default=[], metavar='JOGO=CAMINHO')
    ap.add_argument('--sim', action='store_true', help='instala as dependências do Python sem perguntar')
    a = ap.parse_args()
    manual = {}
    for x in a.pasta:
        k, _, p = x.partition('=')
        if k in JOGOS and os.path.isdir(p): manual[k] = p
        else: print('ignorado:', x)
    achados = achar_jogos(manual)
    def pedidos(lista):
        out = [k for k in achados] if 'todos' in lista else [k for k in lista if k in achados]
        for k in lista:
            if k != 'todos' and k not in achados: print('ignorado: %s (jogo não encontrado; use --pasta %s=CAMINHO)' % (k, k))
        return out
    if a.listar: listar(achados); return
    if a.instalar:
        escolha = pedidos(a.instalar)
        if not escolha or not checar_dependencias(escolha, a.sim): return
        ok = [instalar(k, achados) for k in escolha]; print('\nConcluído: %d de %d.' % (sum(ok), len(ok))); return
    if a.desinstalar:
        for k in pedidos(a.desinstalar): desinstalar(k, achados)
        return
    if not achados: print('Nenhum jogo da série encontrado. Use --pasta jogo=CAMINHO ou veja o README.'); input('Enter para sair'); return
    menu(achados, a.sim)


if __name__ == '__main__':
    main()
