import struct,zstandard,zlib
def decompress(d):
    assert d[:4]==b'RSCC'
    mode,bs,total=struct.unpack('<III',d[4:16])
    nb=(total+bs-1)//bs if total else 0
    sizes=struct.unpack('<%dI'%nb,d[16:16+4*nb]); off=16+4*nb; out=bytearray()
    dc=zstandard.ZstdDecompressor()
    for i,s in enumerate(sizes):
        blk=d[off:off+s]; off+=s
        want=bs if i<nb-1 else total-bs*(nb-1)
        if mode==2: out+=dc.decompress(blk,max_output_size=want)
        elif mode==1: out+=zlib.decompress(blk)
        else: raise Exception(mode)
    return bytes(out)
