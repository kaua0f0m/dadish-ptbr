"""Leitor/gravador de .mbs do Stencyl (haxe-mbs): inteiros big-endian; cabeçalho: [0]=versão [4]=hash [8]=tabela de tipos
[12]=tabela de strings. Tabela de strings: u32 N, depois N offsets absolutos de 'registros de string' (u32 tamanho + bytes UTF-8).
Campos de string no resto do arquivo guardam o ÍNDICE na tabela, não o offset: trocar um texto = anexar o registro novo no
fim do arquivo e repontar a entrada da tabela (nada desloca)."""
import struct
def table_pos(d): return struct.unpack_from('>I', d, 12)[0]
def entries(d):
    t = table_pos(d); n = struct.unpack_from('>I', d, t)[0]
    assert t + 4 + 4*n <= len(d), ('tabela fora do arquivo', t, n, len(d))
    return t, list(struct.unpack_from('>%dI' % n, d, t + 4))
def strings(d):
    """[(índice, offset do registro, texto)]"""
    t, es = entries(d); out = []
    for i, o in enumerate(es):
        l = struct.unpack_from('>I', d, o)[0]
        try: out.append((i, o, d[o+4:o+4+l].decode('utf-8')))
        except Exception: out.append((i, o, None))
    return out
def set_strings(d, changes):
    """changes: {índice: novo texto}; devolve bytes novos"""
    d = bytearray(d); t, es = entries(bytes(d))
    for i, text in changes.items():
        b = text.encode('utf-8')
        while len(d) % 4: d.append(0)
        off = len(d); d += struct.pack('>I', len(b)) + b
        d[t + 4 + 4*i: t + 8 + 4*i] = struct.pack('>I', off)
    return bytes(d)
