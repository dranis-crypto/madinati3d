#!/usr/bin/env python3
"""zipalign replacement: rewrites the archive so every STORED entry's data starts on a 4-byte boundary
(16 KiB for .so files). Raw compressed data is copied untouched. usage: zipalign.py in.apk out.apk"""
import sys, struct

def main(src, dst):
    d = open(src, 'rb').read()
    e = max(i for i in range(len(d) - 22, max(-1, len(d) - 65558), -1) if d[i:i + 4] == b'PK\x05\x06')
    n = struct.unpack('<H', d[e + 10:e + 12])[0]; cd_size, cd_off = struct.unpack('<II', d[e + 12:e + 20])
    out = bytearray(); cds = []; p = cd_off
    for _ in range(n):
        h = d[p:p + 46]; assert h[:4] == b'PK\x01\x02'
        meth = struct.unpack('<H', h[10:12])[0]; csize = struct.unpack('<I', h[20:24])[0]
        fl, xl, cl = struct.unpack('<HHH', h[28:34]); loff = struct.unpack('<I', h[42:46])[0]
        name = d[p + 46:p + 46 + fl]; rest = d[p + 46:p + 46 + fl + xl + cl]
        # local header
        lh = d[loff:loff + 30]; assert lh[:4] == b'PK\x03\x04'
        lfl, lxl = struct.unpack('<HH', lh[26:30]); data = d[loff + 30 + lfl + lxl: loff + 30 + lfl + lxl + csize]
        flags = struct.unpack('<H', lh[6:8])[0]
        new_off = len(out); extra = b''
        if meth == 0:
            al = 16384 if name.endswith(b'.so') else 4
            pos = new_off + 30 + lfl
            pad = (-pos) % al
            if pad and pad < 4: pad += al  # an extra-field record needs at least 4 bytes
            if pad:
                extra = struct.pack('<HH', 0xd935, pad - 4) + b'\0' * (pad - 4)
        out += lh[:28] + struct.pack('<H', len(extra)) + name + extra + data
        if flags & 8:  # data descriptor follows the data
            q = loff + 30 + lfl + lxl + csize
            dd = d[q:q + 16] if d[q:q + 4] == b'PK\x07\x08' else d[q:q + 12]
            out += dd
        cds.append(h[:42] + struct.pack('<I', new_off) + rest)
        p += 46 + fl + xl + cl
    cd = b''.join(cds); co = len(out); out += cd
    out += d[e:e + 12] + struct.pack('<II', len(cd), co) + d[e + 20:]
    open(dst, 'wb').write(out); print('aligned', dst)

if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
