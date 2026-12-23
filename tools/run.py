#!/usr/bin/env python3
"""
Play a list of steps in the hidden private PCSX2 and take screenshots (captures/OUT/NNN.png).

Usage: run.py IMAGE OUTDIR STEP ...   (e.g. load:1 as the first step starts from save-state slot 1)
Steps:  wait:SECONDS          shot:NAME            press:BUTTON[+BUTTON] (Cross, Circle, Start, Up ...)
        tap:BUTTON:COUNT:GAP  (press COUNT times, GAP seconds apart, screenshot after each: NAME_k)
        save:SLOT  load:SLOT  turbo:on|off (unlimited speed toggle)
        poke:ADDR:VALUE (write one byte of emulator memory, hex; test only, e.g. poke:32281a:1 = Scene Replay on)
        peek:ADDR:N (print N bytes of emulator memory)   dump:ADDR:SIZE:FILE (hex; save memory to FILE)
        every:SECONDS:TOTAL:BUTTON   (press BUTTON every SECONDS for TOTAL seconds, shot each time; BUTTON may be -)
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "ps2"))
import pcsx2_ctl  # noqa: E402


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    image, out = argv[0], argv[1]
    steps = argv[2:]
    os.makedirs(out, exist_ok=True)
    p = pcsx2_ctl.Pcsx2(image)
    n = 0
    try:
        p.wait_ready()
        for st in steps:
            kind, _, arg = st.partition(":")
            if kind == "wait":
                time.sleep(float(arg))
            elif kind == "shot":
                p.shot(os.path.join(out, f"{n:03d}_{arg}.png"))
                n += 1
            elif kind == "press":
                p.press(*arg.split("+"))
            elif kind == "tap":
                b, cnt, gap = arg.split(":")
                for k in range(int(cnt)):
                    p.press(b)
                    time.sleep(float(gap))
                    p.shot(os.path.join(out, f"{n:03d}_{b}{k}.png"))
                    n += 1
            elif kind == "every":
                gap, total, b = arg.split(":")
                t0 = time.time()
                k = 0
                while time.time() - t0 < float(total):
                    if b != "-":
                        p.press(b)
                    time.sleep(float(gap))
                    p.shot(os.path.join(out, f"{n:03d}_e{k}.png"))
                    n += 1
                    k += 1
            elif kind == "mash":                      # GAP:TOTAL:B1,B2,...  cycle the buttons fast, shot every GAP s
                gap, total, bl = arg.split(":")
                bl = bl.split(",")
                t0 = t1 = time.time()
                j = k = 0
                while time.time() - t0 < float(total):
                    p.press(bl[j % len(bl)], hold=0.08, after=0.12)
                    j += 1
                    if time.time() - t1 >= float(gap):
                        p.shot(os.path.join(out, f"{n:03d}_m{k}.png"))
                        n += 1
                        k += 1
                        t1 = time.time()
            elif kind == "save":
                p.save_state(int(arg))
            elif kind == "load":
                p.load_state(int(arg))
            elif kind == "poke":
                a, v = arg.split(":")
                p.pine.write8(int(a, 16), int(v, 16))
            elif kind == "peek":
                a, k = arg.split(":")
                print(arg, " ".join("%02x" % p.pine.read8(int(a, 16) + i) for i in range(int(k))))
            elif kind == "dump":
                a, k, fn = arg.split(":", 2)
                t0 = time.time()
                import struct
                base, size = int(a, 16), int(k, 16)
                data = bytearray()
                for c in range(base, base + size, 0x4000):
                    vals = p.pine.read32_many(list(range(c, min(c + 0x4000, base + size), 4)))
                    data += struct.pack("<%dI" % len(vals), *vals)
                open(fn, "wb").write(data)
                print("dump", a, k, "->", fn, "%.1fs" % (time.time() - t0))
            elif kind == "dumpevery":                 # GAP:TOTAL:BUTTON:ADDR:SIZE:PREFIX  shot + small dump each time
                import struct
                gap, total, b, a, k, pre = arg.split(":", 5)
                base, size = int(a, 16), int(k, 16)
                t0 = time.time()
                k2 = 0
                while time.time() - t0 < float(total):
                    if b != "-":
                        p.press(b)
                    time.sleep(float(gap))
                    p.shot(os.path.join(out, f"{n:03d}_d{k2}.png"))
                    vals = p.pine.read32_many(list(range(base, base + size, 4)))
                    open(f"{pre}{n:03d}.bin", "wb").write(struct.pack("<%dI" % len(vals), *vals))
                    n += 1
                    k2 += 1
            elif kind == "turbo":
                p.key("O")
            else:
                raise SystemExit(f"unknown step {st}")
    finally:
        p.stop()
    print(n, "screenshots ->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
