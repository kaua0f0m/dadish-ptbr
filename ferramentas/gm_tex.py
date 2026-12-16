"""Texturas do GameMaker 2022+: bloco '2zoq' = cabeçalho(8: magic, w u16, h u16) + BZ2( 'fioq' w h len + ops QOI do GM ).
Formato das ops conferido na descrição do QoiConverter do UndertaleModTool."""
import struct, bz2

def _s(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v

def decode(blob):
    """-> (w, h, bytearray RGBA)"""
    assert blob[:4] == b'2zoq', blob[:4]
    w, h = struct.unpack_from('<HH', blob, 4)
    q = bz2.decompress(blob[8:] if blob[8:10] == b'BZ' else blob[12:])   # GM novo: cabeçalho de 12 bytes (+ u32 com o tamanho descomprimido)
    assert q[:4] == b'fioq'
    w2, h2, ln = struct.unpack_from('<HHI', q, 4)
    assert (w2, h2) == (w, h)
    d = q[12:12 + ln]
    pos = 0; run = 0
    r = g = b = 0; a = 255
    idx = [(0, 0, 0, 0)] * 64
    n = w * h
    out = bytearray(n * 4)
    o = 0
    for _ in range(n):
        if run > 0:
            run -= 1
        elif pos < len(d):
            b1 = d[pos]; pos += 1
            if (b1 & 0xC0) == 0x00:
                r, g, b, a = idx[b1]
            elif (b1 & 0xE0) == 0x40:
                run = b1 & 0x1F
            elif (b1 & 0xE0) == 0x60:
                b2 = d[pos]; pos += 1
                run = (((b1 & 0x1F) << 8) | b2) + 32
            elif (b1 & 0xC0) == 0x80:
                r = (r + _s(b1 >> 4, 2)) & 255; g = (g + _s(b1 >> 2, 2)) & 255; b = (b + _s(b1, 2)) & 255
            elif (b1 & 0xE0) == 0xC0:
                m = (b1 << 8) | d[pos]; pos += 1
                r = (r + _s(m >> 8, 5)) & 255; g = (g + _s(m >> 4, 4)) & 255; b = (b + _s(m, 4)) & 255
            elif (b1 & 0xF0) == 0xE0:
                m = (b1 << 16) | (d[pos] << 8) | d[pos + 1]; pos += 2
                r = (r + _s(m >> 15, 5)) & 255; g = (g + _s(m >> 10, 5)) & 255
                b = (b + _s(m >> 5, 5)) & 255; a = (a + _s(m, 5)) & 255
            else:
                if b1 & 8: r = d[pos]; pos += 1
                if b1 & 4: g = d[pos]; pos += 1
                if b1 & 2: b = d[pos]; pos += 1
                if b1 & 1: a = d[pos]; pos += 1
            idx[(r ^ g ^ b ^ a) & 63] = (r, g, b, a)
        out[o] = r; out[o+1] = g; out[o+2] = b; out[o+3] = a
        o += 4
    return w, h, out

NEW = False   # True = formato do Collection (cabeçalho com u32 extra)
def encode(w, h, rgba):
    """Codificador simples (COLOR completo + RUN) -> bloco 2zoq."""
    body = bytearray()
    prev = (0, 0, 0, 255)
    run = 0   # repetições de prev ainda não gravadas
    def flush():
        nonlocal run
        while run > 0:
            k = min(run, 8224)
            if k <= 32:
                body.append(0x40 | (k - 1))
            else:
                v = k - 1 - 32
                body.append(0x60 | (v >> 8)); body.append(v & 255)
            run -= k
    mv = memoryview(bytes(rgba))
    for i in range(w * h):
        px = bytes(mv[4*i:4*i+4])
        if px == bytes(prev):
            run += 1
            continue
        flush()
        body.append(0xFF); body += px
        prev = tuple(px)
    flush()
    q = b'fioq' + struct.pack('<HHI', w, h, len(body)) + bytes(body)
    if NEW: return b'2zoq' + struct.pack('<HHI', w, h, len(q)) + bz2.compress(q, 9)
    return b'2zoq' + struct.pack('<HH', w, h) + bz2.compress(q, 9)
