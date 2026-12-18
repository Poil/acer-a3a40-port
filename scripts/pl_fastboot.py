"""Ask an MTK preloader to boot LK in fastboot mode (handshake 'FASTBOOT')."""
import glob, time, serial
deadline = time.time() + 300
tries = 0
while time.time() < deadline:
    ports = glob.glob('/dev/ttyACM*')
    if not ports:
        time.sleep(0.05)
        continue
    p = ports[0]
    try:
        s = serial.Serial(p, 115200, timeout=0.2)
    except Exception as e:
        print('open', p, 'failed:', e, flush=True)
        time.sleep(0.5)
        continue
    tries += 1
    got = b''
    for _ in range(40):
        try:
            s.write(b'FASTBOOT')
            got += s.read(16)
        except Exception as e:
            print('io:', e, flush=True)
            break
        if b'READY' in got:
            break
    print('try', tries, 'port', p, 'reply', got[:64], flush=True)
    try:
        s.close()
    except Exception:
        pass
    if b'READY' in got:
        print('preloader acknowledged FASTBOOT', flush=True)
        break
    time.sleep(1)
