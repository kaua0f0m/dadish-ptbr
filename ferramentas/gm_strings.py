import struct, sys, json, io

def chunks(d):
    assert d[:4] == b'FORM'
    pos = 8; out = {}
    while pos < len(d):
        n = d[pos:pos+4].decode('latin1'); sz = struct.unpack_from('<I', d, pos+4)[0]
        out[n] = (pos+8, sz); pos += 8+sz
    return out
def strings(path):
    d = open(path,'rb').read()
    c = chunks(d)
    p, sz = c['STRG']
    cnt = struct.unpack_from('<I', d, p)[0]
    offs = struct.unpack_from('<%dI' % cnt, d, p+4)
    res = []
    for o in offs:
        l = struct.unpack_from('<I', d, o)[0]
        res.append(d[o+4:o+4+l].decode('utf-8', 'replace'))
    return d, c, offs, res
if __name__ == '__main__':
    d, c, offs, res = strings(sys.argv[1])
    print({k: v for k, v in c.items()})
    print(len(res))
    json.dump(res, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
