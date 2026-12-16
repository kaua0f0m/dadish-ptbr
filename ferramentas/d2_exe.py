"""Troca strings do Dadish 2 PC.exe (constantes hxcpp: 8 bytes de cabeçalho + texto + \\0; o COMPRIMENTO fica como imediato (4 bytes) no código).
Cabe no espaço do original -> troca no lugar; senão vai para uma SEÇÃO NOVA (.trad) no fim do exe, e ponteiro+comprimento são corrigidos em cada referência."""
import struct, re
def esc(t):
    """caracteres fora do ASCII viram ~xHHHH (formato do Stencyl)"""
    return ''.join(c if ord(c) < 128 else '~x%04x' % ord(c) for c in t)
def patch_exe(data, subs, verbose=True):
    d = bytearray(data); pe = struct.unpack_from('<I', d, 0x3c)[0]
    nsec = struct.unpack_from('<H', d, pe + 6)[0]; opt = struct.unpack_from('<H', d, pe + 20)[0]
    base = struct.unpack_from('<I', d, pe + 24 + 28)[0]; salign = struct.unpack_from('<I', d, pe + 24 + 32)[0]; falign = struct.unpack_from('<I', d, pe + 24 + 36)[0]
    secs = []
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        nm = bytes(d[o:o + 8]).rstrip(b'\0').decode(); vs, va, rs, ro = struct.unpack_from('<IIII', d, o + 8); secs.append((nm, va, vs, ro, rs))
    rd = [s for s in secs if s[0] == '.rdata'][0]
    def off2va(off): return base + rd[1] + off - rd[3]
    last = max(secs, key=lambda s: s[1]); newva_rel = (last[1] + last[2] + salign - 1) // salign * salign
    newraw = (len(d) + falign - 1) // falign * falign; assert newraw == len(d) or not any(d[len(d):newraw])
    blob = bytearray(); out = []
    for sub in subs:
        old, new = sub[0], sub[1]; lo, hi = (sub[2], sub[3]) if len(sub) > 2 else (0, len(d))   # (lo,hi): só referências nesse trecho do código
        ob, nb = old.encode('ascii'), new.encode('ascii')
        key = b'\x00\x00\x10\x80' + ob + b'\x00'; assert d.count(key) == 1, (old[:40], d.count(key))
        pos = bytes(d).find(key) + 4; slot = (len(ob) + 1 + 3) // 4 * 4
        refs = [m.start() for m in re.finditer(re.escape(struct.pack('<I', off2va(pos))), bytes(d))]; assert refs, old
        refs = [r for r in refs if lo <= r < hi]; assert refs, ('sem refs no trecho', old)
        if len(sub) == 2 and len(nb) + 1 <= slot:
            d[pos:pos + slot] = nb + b'\0' * (slot - len(nb)); newva = off2va(pos); where = 'no lugar'
        else:
            while len(blob) % 4: blob.append(0)
            blob += struct.pack('<I', 0) + b'\x00\x00\x10\x80'; newva = base + newva_rel + len(blob); blob += nb + b'\0'; where = 'seção nova'
        for r in refs:
            if len(nb) != len(ob):
              win = bytes(d[max(0, r - 28):r]); pk = struct.pack('<I', len(ob)); k = win.rfind(pk)
              assert win.count(pk) == 1 and k >= 2 and b'\xc7' in win[max(0, k - 7):k], ('comprimento', old[:40], r, win.hex(' '))
              struct.pack_into('<I', d, r - len(win) + k, len(nb))
            struct.pack_into('<I', d, r, newva)
        out.append((old, new, where, len(refs)))
        if verbose: print('exe: %r -> %r (%s, %d refs)' % (old[:30], new[:30], where, len(refs)))
    if blob:
        while len(blob) % 4: blob.append(0)
        raw = bytes(blob) + b'\0' * ((-len(blob)) % falign)
        o = pe + 24 + opt + nsec * 40; first_raw = min(s[3] for s in secs); assert o + 40 <= first_raw and not any(d[o:o + 40]), 'sem espaço para cabeçalho de seção'
        d[o:o + 40] = b'.trad\0\0\0' + struct.pack('<IIIIIIHHI', len(blob), newva_rel, len(raw), newraw, 0, 0, 0, 0, 0x40000040)
        struct.pack_into('<H', d, pe + 6, nsec + 1)
        struct.pack_into('<I', d, pe + 24 + 56, (newva_rel + len(blob) + salign - 1) // salign * salign)
        d += b'\0' * (newraw - len(d)); d += raw
    return bytes(d)
