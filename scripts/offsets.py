import sys
from elftools.elf.elffile import ELFFile
obj, stores = sys.argv[1], sys.argv[2]
f = ELFFile(open(obj, 'rb')); dw = f.get_dwarf_info()
dies = {}
for cu in dw.iter_CUs():
    for die in cu.iter_DIEs(): dies[die.offset] = die
def strip(t):
    while t.tag in ('DW_TAG_typedef', 'DW_TAG_const_type', 'DW_TAG_volatile_type'):
        t = dies[t.attributes['DW_AT_type'].value + t.cu.cu_offset]
    return t
def size(t):
    t = strip(t)
    if 'DW_AT_byte_size' in t.attributes: return t.attributes['DW_AT_byte_size'].value
    return 0
leaves = []
def walk(t, base, path):
    t = strip(t)
    if t.tag == 'DW_TAG_structure_type':
        for m in t.iter_children():
            if m.tag != 'DW_TAG_member': continue
            o = m.attributes['DW_AT_data_member_location'].value
            mt = dies[m.attributes['DW_AT_type'].value + m.cu.cu_offset]
            walk(mt, base + o, path + '.' + m.attributes['DW_AT_name'].value.decode())
    elif t.tag == 'DW_TAG_array_type':
        leaves.append((base, path + '[]', 0))
    else:
        leaves.append((base, path, size(t)))
for die in dies.values():
    if die.tag == 'DW_TAG_variable' and die.attributes.get('DW_AT_name') and die.attributes['DW_AT_name'].value == b'lcm_params_instance':
        t = dies[die.attributes['DW_AT_type'].value + die.cu.cu_offset]
        print('sizeof(LCM_PARAMS) =', hex(size(t))); walk(t, 0, 'params')
lk = {o: p for o, p, s in reversed(leaves)}
for line in open(stores):
    o, v = line.split(); o = int(o, 16); v = int(v, 16)
    name = lk.get(o) or next((p + f'+{o-b:#x}' for b, p, s in sorted(leaves, reverse=True) if b <= o), '?')
    print(f'{o:#06x} = {v:<6} ({v:#x})  {name}')
