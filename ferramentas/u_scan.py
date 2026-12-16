"""Varre MonoBehaviours (sem typetree, IL2CPP) e lista strings UTF-8 com prefixo de tamanho que parecem texto de jogo.
uso: python u_scan.py <pasta _Data> <saida.json>"""
import UnityPy, struct, re, sys, json, collections
GOOD = re.compile(rb'^[\x20-\x7e\xc2-\xf4\x80-\xbf\n\r\t]+$')
def scan(raw):
    out = []; i = 0; n = len(raw)
    while i + 8 <= n:
        ln = struct.unpack_from('<I', raw, i)[0]
        if 3 <= ln <= 2000 and i + 4 + ln <= n:
            b = raw[i + 4:i + 4 + ln]
            if GOOD.match(b) and re.search(rb'[A-Za-z]{3}', b):
                out.append((i, b.decode('utf-8', 'replace'))); i += 4 + ((ln + 3) & ~3); continue
        i += 4
    return out
if __name__ == '__main__':
    data, outp = sys.argv[1], sys.argv[2]
    env = UnityPy.load(data)
    scripts = {}
    for o in env.objects:
        if o.type.name == 'MonoScript':
            try: scripts[(o.assets_file.name, o.path_id)] = o.read().m_ClassName
            except Exception: pass
    res = []
    for o in env.objects:
        if o.type.name != 'MonoBehaviour': continue
        raw = o.get_raw_data()
        if len(raw) < 28: continue
        sfid, spid = struct.unpack_from('<iq', raw, 16)
        key = None
        # script pode estar em outro arquivo: resolve por external
        sc = scripts.get((o.assets_file.name, spid))
        if sc is None:
            sc = '?%d/%d' % (sfid, spid)
        for off, s in scan(raw[24:]):
            res.append({'f': o.assets_file.name.replace('\\', '/').split('/')[-1], 'id': o.path_id, 'off': off + 24, 'sc': sc, 's': s})
    json.dump(res, open(outp, 'w', encoding='utf-8'), ensure_ascii=False)
    c = collections.Counter(r['sc'] for r in res); print(len(res), c.most_common(25))
