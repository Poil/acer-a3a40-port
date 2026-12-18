import sys, struct
d = open(sys.argv[1],'rb').read()
BASE = 0xffffffc000080000
va = lambda off: BASE + off
off = lambda v: v - BASE
name = d.find(b'NT71397_WUXGA_DSI_VDO_NT65902')
p = struct.pack('<Q', va(name))
refs = []; i = 0
while (i := d.find(p, i)) >= 0:
    if i % 8 == 0: refs.append(i)
    i += 1
print('name va', hex(va(name)), 'refs', [hex(r) for r in refs])
# also list all LCM driver name strings near it (other panels compiled in?)
for r in refs:
    print('--- struct at', hex(r))
    for k in range(16):
        v = struct.unpack_from('<Q', d, r + 8*k)[0]
        tag = ''
        if 0 <= off(v) < len(d):
            s = d[off(v):off(v)+40].split(b'\0')[0]
            tag = repr(s) if len(s) > 3 and all(32 <= c < 127 for c in s) else 'code/data'
        print(f'  [{k}] {v:#x} {tag}')
