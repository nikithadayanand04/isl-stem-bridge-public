#!/usr/bin/env python3
"""ISL STEM Bridge - receive one glove's readings over Wi-Fi, show and save them.

Run:      python3 glove_receiver.py
Commands: type a letter and press Enter
          s = straight   b = bent (fist)   c = check   x = clear   q = quit

Laptop and ESP32 must be on the same Wi-Fi. The glove finds the laptop by
itself. Every reading is saved to sessions/<date>_<time>_<hand>.csv next to
this file. Never edit a saved file: it is raw data. Standard Python only.
"""

import csv
import datetime
import queue
import socket
import sys
import threading
import time
from pathlib import Path

DATA_PORT = 4210        # this program listens here
CMD_PORT = 4211         # the ESP32 listens here
FINGERS = ['thumb', 'index', 'middle', 'ring', 'pinky']
SAVE_DIR = Path(__file__).resolve().parent / 'sessions'
HEADER = (['laptop_time', 'hand', 'seq', 'esp_ms']
          + ['raw_' + f for f in FINGERS] + ['ang_' + f for f in FINGERS])


def parse(text):
    """'R,12,3456,r1..r5,a1..a5' -> dict, or None if it is not a reading."""
    parts = text.strip().split(',')
    if len(parts) != 3 + 2 * len(FINGERS) or parts[0] not in ('R', 'L'):
        return None
    try:
        return {'hand': parts[0], 'seq': int(parts[1]), 'ms': int(parts[2]),
                'raw': [int(v) for v in parts[3:8]],
                'ang': [float(v) for v in parts[8:13]]}
    except ValueError:
        return None


def bar(ang, width=4):
    """A small bar for one finger: '##..' = half bent."""
    full = round(ang / 90 * width)
    return '#' * full + '.' * (width - full)


def read_keyboard(q):
    for line in sys.stdin:
        q.put(line.strip().lower())
    q.put('q')


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('', DATA_PORT))
    sock.settimeout(0.2)

    keys = queue.Queue()
    threading.Thread(target=read_keyboard, args=(keys,), daemon=True).start()

    print('Waiting for the glove on UDP port', DATA_PORT, '...')
    print('Commands: s=straight b=bent(fist) c=check x=clear q=quit + Enter\n')

    glove = None            # (ip, port) of the ESP32 once it is heard
    last_hello = 0.0
    out = writer = None
    count = lost = 0
    last_seq = None
    start = last_show = last_stats = time.time()

    try:
        while True:
            # 1. Commands typed on the keyboard
            while not keys.empty():
                k = keys.get()
                if k == 'q':
                    raise KeyboardInterrupt
                if k and glove:
                    sock.sendto(k[0].encode(), glove)
                elif k:
                    print('  (no glove yet, command not sent)')

            # 2. Remind the glove where the laptop is (also after a reset)
            now = time.time()
            if glove and now - last_hello > 2:
                sock.sendto(b'hello', glove)
                last_hello = now

            # 3. Receive
            try:
                data, addr = sock.recvfrom(512)
            except socket.timeout:
                continue
            now = time.time()
            text = data.decode(errors='replace')

            if glove is None or glove[0] != addr[0]:
                glove = (addr[0], CMD_PORT)
                print('Glove found at', addr[0])
                sock.sendto(b'hello', glove)
                last_hello = now

            if text.startswith('#'):            # a message from the glove
                print('  glove:', text[1:].strip())
                continue

            r = parse(text)
            if r is None:
                continue
            if last_seq is not None and r['seq'] > last_seq + 1:
                lost += r['seq'] - last_seq - 1
            elif last_seq is not None and r['seq'] < last_seq:
                print('  (glove restarted)')
            last_seq = r['seq']
            count += 1

            # 4. Save
            if writer is None:
                SAVE_DIR.mkdir(exist_ok=True)
                stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                path = SAVE_DIR / (stamp + '_' + r['hand'] + '.csv')
                out = open(path, 'w', newline='')
                writer = csv.writer(out)
                writer.writerow(HEADER)
                print('Saving to', path)
            writer.writerow(['%.4f' % now, r['hand'], r['seq'], r['ms']]
                            + r['raw'] + r['ang'])

            # 5. Show: one line twice a second (fits an 80-column Terminal)
            if now - last_show >= 0.5:
                last_show = now
                cells = []
                for name, raw, ang in zip(FINGERS, r['raw'], r['ang']):
                    if ang >= 0:
                        cells.append('%-7s%s %3.0f' % (name, bar(ang), ang))
                    else:
                        cells.append('%-7s%4d' % (name, raw))
                print(' '.join(cells))
            if now - last_stats >= 10:
                last_stats = now
                rate = count / max(now - start, 0.001)
                print('  [%.0f readings/s, %d lost so far]' % (rate, lost))
    except KeyboardInterrupt:
        pass
    finally:
        if out:
            out.close()
        total = count + lost
        print('\nReceived %d readings, lost %d%s.' % (
            count, lost, ' (%.1f%%)' % (100 * lost / total) if total else ''))


if __name__ == '__main__':
    main()
