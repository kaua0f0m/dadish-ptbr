import struct, sys, io

sys.path.insert(0, __file__.rsplit('\\', 1)[0])
from gm_strings import chunks

def cstr(d, o):
    l = struct.unpack_from('<I', d, o-4)[0]
    return d[o:o+l].decode('utf-8', 'replace')

def fonts(path, verbose=True):
    d = open(path, 'rb').read()
    c = chunks(d)
    p, sz = c['FONT']
    gen = struct.unpack_from('<I', d, p)[0]
    cnt = struct.unpack_from('<I', d, p)[0]
    offs = struct.unpack_from('<%dI' % cnt, d, p+4)
    out = []
    for o in offs:
        nm, dn = struct.unpack_from("<II", d, o)
        # struct: name, dispname, emsize(i32), bold(b4?) ...
        out.append((o, nm, dn))
    return d, c, out

if __name__ == '__main__':
    d, c, out = fonts(sys.argv[1])
    p, sz = c['FONT']
    print('FONT at', p, 'size', sz)
    print(d[p:p+16].hex())
    for o, nm, dn in out:
        print(o, cstr(d, nm), cstr(d, dn), d[o:o+64].hex())
