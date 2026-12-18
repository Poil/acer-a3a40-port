import sys
sys.argv = [sys.argv[0], sys.argv[1], '/dev/null']
exec(open('' + __import__('os').path.join(__import__('os').path.dirname(__file__), 'offsets.py') + '').read().replace("for line in open(stores):", "for line in []:"))
for o, p, s in leaves:
    if 0x20 <= o <= 0x2c0 and '.dsi.' in p: print(f'{o:#06x} {s} {p}')
