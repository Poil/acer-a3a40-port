import sys, capstone
d = open(sys.argv[1],'rb').read(); BASE = 0xffffffc000080000
start = int(sys.argv[2], 16); n = int(sys.argv[3])
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
o = start - BASE
for ins in md.disasm(d[o:o+4*n], start):
    print(f'{ins.address:#x}: {ins.mnemonic:8s} {ins.op_str}')
    if ins.mnemonic == 'ret': break
