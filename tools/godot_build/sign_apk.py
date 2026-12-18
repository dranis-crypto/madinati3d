#!/usr/bin/env python3
"""Minimal APK Signature Scheme v2 signer (RSA-2048 / SHA-256), no Android SDK needed.
usage: sign_apk.py in.apk out.apk keydir"""
import sys, os, struct, hashlib, datetime
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding

def load_key(d):
    os.makedirs(d, exist_ok=True); kp, cp = os.path.join(d, 'key.pem'), os.path.join(d, 'cert.der')
    if not os.path.exists(kp):
        k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        n = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Madinati 3D'), x509.NameAttribute(NameOID.COUNTRY_NAME, 'DZ')])
        now = datetime.datetime(2026, 1, 1)
        c = x509.CertificateBuilder().subject_name(n).issuer_name(n).public_key(k.public_key()).serial_number(x509.random_serial_number()) \
            .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=365 * 30)).sign(k, hashes.SHA256())
        open(kp, 'wb').write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        open(cp, 'wb').write(c.public_bytes(serialization.Encoding.DER))
    k = serialization.load_pem_private_key(open(kp, 'rb').read(), None)
    return k, open(cp, 'rb').read()

lp = lambda b: struct.pack('<I', len(b)) + b

def find_eocd(d):
    for i in range(len(d) - 22, max(-1, len(d) - 22 - 65536), -1):
        if d[i:i + 4] == b'PK\x05\x06': return i
    raise SystemExit('no EOCD')

def digest(sections):
    chunks = []
    for s in sections:
        for o in range(0, len(s), 1 << 20):
            c = s[o:o + (1 << 20)]; chunks.append(hashlib.sha256(b'\xa5' + struct.pack('<I', len(c)) + c).digest())
    return hashlib.sha256(b'\x5a' + struct.pack('<I', len(chunks)) + b''.join(chunks)).digest()

def main(src, dst, kd):
    d = open(src, 'rb').read(); e = find_eocd(d)
    cd_size, cd_off = struct.unpack('<II', d[e + 12:e + 20])
    if d[cd_off - 16:cd_off] == b'APK Sig Block 42': raise SystemExit('already signed')
    contents, cdir, eocd = d[:cd_off], d[cd_off:cd_off + cd_size], d[e:]
    key, cert = load_key(kd)
    dg = digest([contents, cdir, eocd])
    ALG = 0x0103
    signed = lp(lp(struct.pack('<I', ALG) + lp(dg))) + lp(lp(cert)) + lp(b'')
    sig = key.sign(signed, padding.PKCS1v15(), hashes.SHA256())
    pub = key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    signer = lp(signed) + lp(lp(struct.pack('<I', ALG) + lp(sig))) + lp(pub)
    value = lp(lp(signer))
    pair = struct.pack('<Q', 4 + len(value)) + struct.pack('<I', 0x7109871a) + value
    size = len(pair) + 8 + 16
    block = struct.pack('<Q', size) + pair + struct.pack('<Q', size) + b'APK Sig Block 42'
    new_eocd = eocd[:16] + struct.pack('<I', cd_off + len(block)) + eocd[20:]
    open(dst, 'wb').write(contents + block + cdir + new_eocd)
    print('signed', dst, len(block), 'bytes block')

if __name__ == '__main__': main(*sys.argv[1:4])
