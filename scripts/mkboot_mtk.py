"""Build an MTK-style Android boot image (v0) like the stock A3-A40 one."""
import struct, sys, hashlib
image_gz, dtb, stock_boot, out = sys.argv[1:5]
extra_cmd = (' ' + sys.argv[5]) if len(sys.argv) > 5 else ''
PS = 2048
d = open(stock_boot, 'rb').read()
ks, ka, rs, ra, ss, sa, ta, ps = struct.unpack_from('<8I', d, 8)
assert ps == PS
name = d[48:64]; extra = d[608:1632]
cmdline = (d[64:576].rstrip(bytes(1)) + extra_cmd.encode()).ljust(512, bytes(1))
ramdisk = d[PS + (ks + PS - 1) // PS * PS:][:rs]          # stock ramdisk, MTK header kept
import os
if os.environ.get('RAMDISK_GZ'):
    ramdisk = None

def mtk_hdr(payload, label):
    if os.environ.get('MTK_HDR', '1') == '0':   # plain AOSP layout, no 512-byte MTK headers
        return payload
    h = struct.pack('<II', 0x58881688, len(payload)) + label.ljust(32, b'\0')
    return h + b'\xff' * (512 - len(h)) + payload
if ramdisk is None:
    ramdisk = mtk_hdr(open(os.environ['RAMDISK_GZ'], 'rb').read(), b'ROOTFS')
kernel = mtk_hdr(open(image_gz, 'rb').read() + open(dtb, 'rb').read(), b'KERNEL')
sha = hashlib.sha1()
for blob in (kernel, ramdisk, b''):
    sha.update(blob); sha.update(struct.pack('<I', len(blob)))
hdr = b'ANDROID!' + struct.pack('<10I', len(kernel), ka, len(ramdisk), ra, 0, sa, ta, PS, 0, 0)
hdr += name + cmdline + sha.digest().ljust(32, b'\0') + extra
pad = lambda b: b + b'\0' * ((PS - len(b) % PS) % PS)
img = pad(hdr) + pad(kernel) + pad(ramdisk)
open(out, 'wb').write(img)
print(f'{out}: {len(img)} bytes, kernel {len(kernel)}, ramdisk {len(ramdisk)}, cmdline {cmdline.rstrip(bytes(1)).decode()}')
