import struct, sys, os, gzip, zlib
img, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = open(img, 'rb').read()
assert d[:8] == b'ANDROID!'
ks, ka, rs, ra, ss, sa, ta, ps = struct.unpack_from('<8I', d, 8)
name = d[48:64].rstrip(b'\0').decode(errors='replace')
cmd = d[64:576].rstrip(b'\0').decode(errors='replace')
extra = d[608:1632].rstrip(b'\0').decode(errors='replace')
pg = lambda n: (n + ps - 1) // ps * ps
k = d[ps:ps + ks]; r = d[ps + pg(ks):ps + pg(ks) + rs]
MTK_MAGIC = bytes.fromhex('88168858')
def mtk(b):
    if b[:4] == MTK_MAGIC:
        print('MTK hdr:', b[8:40].rstrip(b'\0').decode(errors='replace'))
        return b[512:]
    return b
k = mtk(k); r = mtk(r)
open(f'{out}/kernel', 'wb').write(k); open(f'{out}/ramdisk', 'wb').write(r)
info = f"name={name}\nkernel_size={ks:#x} kernel_addr={ka:#x}\nramdisk_size={rs:#x} ramdisk_addr={ra:#x}\nsecond_size={ss:#x} tags_addr={ta:#x} page={ps}\ncmdline={cmd}{extra}\n"
open(f'{out}/info.txt', 'w').write(info); print(info)
# kernel: Image.gz with appended DTB(s)
print('kernel head:', k[:4].hex(), 'ramdisk head:', r[:4].hex())
if k[:2] == b'\x1f\x8b':
    dobj = zlib.decompressobj(31); img_raw = dobj.decompress(k); tail = dobj.unused_data
    open(f'{out}/Image', 'wb').write(img_raw); print('Image size', len(img_raw), 'appended bytes', len(tail))
else:
    img_raw, tail = k, b''
i = 0; n = 0
src = tail if tail else k
while True:
    i = src.find(b'\xd0\x0d\xfe\xed', i)
    if i < 0: break
    size = struct.unpack_from('>I', src, i + 4)[0]
    if 0x100 < size < 0x200000:
        open(f'{out}/dtb{n}.dtb', 'wb').write(src[i:i+size]); print(f'dtb{n} at {i:#x} size {size:#x}'); n += 1; i += size
    else: i += 4
j = img_raw.find(b'Linux version'); print(img_raw[j:j+160].split(b'\n')[0].decode(errors='replace'))
c = img_raw.find(b'IKCFG_ST')
if c >= 0:
    cfg = gzip.decompress(img_raw[c+8:img_raw.find(b'IKCFG_ED', c)]); open(f'{out}/kernel.config', 'wb').write(cfg); print('kernel config extracted', len(cfg))
else: print('no IKCONFIG')
