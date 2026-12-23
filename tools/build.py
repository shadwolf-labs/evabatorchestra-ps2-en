"""Build the test disc test_j.iso from the original image + our changes.

Steps: work/overlay/ is rebuilt from scratch (font with English letters, translated text files, pictures),
then PACKALL.DAT is rebuilt (tools/packall.py), the program is patched (tools/elfpatch.py), and
tools/ps2/isopatch.py writes test_j.iso next to the original image's folder (project root).

  python -X utf8 tools/build.py [--test]     (--test: put test lines in, for checking the pipeline)
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import font  # noqa: E402
import packall  # noqa: E402
import strparam  # noqa: E402

WORK = os.path.join(ROOT, 'work')
ORIG_ISO = os.path.join(WORK, 'Shin Seiki Evangelion - Battle Orchestra (Japan).iso')
PACK = os.path.join(WORK, 'pack')          # extracted original files
OVER = os.path.join(WORK, 'overlay')       # changed files only
TTF = os.path.join(HERE, 'fonts', 'CabinCondensed-Bold.ttf')


def put(rel, data):
    p = os.path.join(OVER, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(data)


def build_font():
    import elfpatch
    src = open(os.path.join(PACK, 'd/fnt/font.dat'), 'rb').read()
    glyphs, widths = elfpatch.english_glyphs(TTF)
    d = font.add_single_byte(src, glyphs, widths)
    # full-width Latin letters (used where the game needs 2-byte text, e.g. speaker names) = same glyphs
    fw = {}
    for c in list(range(0x30, 0x3A)) + list(range(0x41, 0x5B)) + list(range(0x61, 0x7B)):
        code = 0x824F + c - 0x30 if c < 0x41 else 0x8260 + c - 0x41 if c < 0x61 else 0x8281 + c - 0x61
        fw[code] = (glyphs[c], 2)
    d = font.replace_glyphs(d, fw)
    put('d/fnt/font.dat', font.add_list(d, 0xF0, elfpatch.nameplate(TTF)[1]))


def build_text(test):
    import script
    script.export_en()
    script.apply(OVER)
    if os.environ.get('TEST_HP1'):     # test discs only: every story enemy gets 1 HP (the developers' own
        import glob, re                # commented-out debug line), to reach the staff roll in the emulator
        for f in glob.glob(os.path.join(OVER, 'd/scr/adv/00*/*.txt')):
            t = open(f, 'rb').read()
            t2 = re.sub(rb'(?m)^(?://)?<btlmaxhp n=(\d+) hp=[0-9,]+>', rb'<btlmaxhp n=\1 hp=1,1,1>', t)
            open(f, 'wb').write(t2)
        print('TEST_HP1: story enemies at 1 HP - test disc only, rebuild without it')
    if not test:
        return
    p = os.path.join(PACK, 'd/prm/strparam.hpd')
    hdr, recs, strs = strparam.load(p)
    strs[130] = b'TEST: Shinji Ikari became the pilot\nof Evangelion Unit-01. WMQ wmq\nThe fight makes the boy grow up!'
    tmp = os.path.join(OVER, 'd/prm/strparam.hpd')
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    strparam.save(tmp, hdr, recs, strs)
    s = open(os.path.join(PACK, 'd/scr/adv/001/001.txt'), 'rb').read()
    ja = '「いい、シンジ君\r\nまずは歩くことだけを考えるの」'.encode('cp932')
    assert ja in s, 'test line not found'
    s = s.replace(ja, '「Listen,`Shinji.`Just`think`about`walking`for`now,\r\nand`nothing`else.`OK?`WMWMWM`iiiii`lllll」'.encode('cp932'))
    ja2 = '「そう、無理はしないで\r\nゆっくり操作に慣れればいいわ」'.encode('cp932')
    assert ja2 in s
    s = s.replace(ja2, '「Don\'t`push`it!`"Quotes"`(test)`-`a;`b:`c?\r\n1/2`&`3%`#4`$5`*6`+7`=8`@9`[x]`{y}`|z|`~_^\\」'.encode('cp932'))
    put('d/scr/adv/001/001.txt', s)


def build_icon():
    """Save title shown by the PS2 memory card browser (d/icon/icon.sys, copied into the save): full-width
    Shift-JIS, at most 68 bytes, second line starting at byte offset 0x06."""
    d = bytearray(open(os.path.join(PACK, 'd', 'icon', 'icon.sys'), 'rb').read())
    assert d[:4] == b'PS2D'
    full = lambda t: ''.join('\u3000' if c == ' ' else chr(ord(c) + 0xFEE0) for c in t)
    l1, l2 = full('Evangelion').encode('cp932'), full('Battle Orchestra').encode('cp932')
    title = l1 + l2
    assert len(title) <= 68
    d[0xC0:0x104] = title.ljust(68, b'\0')
    d[6:8] = len(l1).to_bytes(2, 'little')
    put('d/icon/icon.sys', bytes(d))


def rebuild_bundles():
    """d/pack/*.dat bundles hold copies of some files (e.g. strparam.hpd in preloadscenepack.dat, menu
    pictures): any bundle holding a changed file is rebuilt into the overlay too."""
    bdir = os.path.join(PACK, 'd', 'pack')
    n = 0
    for b in sorted(os.listdir(bdir)):
        src = os.path.join(bdir, b)
        with open(src, 'rb') as f:
            names = [e[0] for e in packall.directory(f)]
        if any(os.path.isfile(os.path.join(OVER, nm)) for nm in names):
            dst = os.path.join(OVER, 'd', 'pack', b)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            packall.build(src, dst, OVER)
            n += 1
    print('bundles rebuilt:', n)


def main():
    test = '--test' in sys.argv
    if os.path.isdir(OVER):
        shutil.rmtree(OVER)
    os.makedirs(OVER)
    build_font()
    build_text(test)
    build_icon()
    import pics
    pics.apply(OVER)
    skip = os.environ.get('BUILD_SKIP', '')
    if 'loading' not in skip:
        import loading
        loading.apply(OVER)
    if 'select' not in skip:
        import selectfix
        selectfix.apply(OVER)
    import moneyfix
    moneyfix.apply(OVER)
    rebuild_bundles()
    new_pack = os.path.join(WORK, 'PACKALL_new.DAT')
    packall.build(os.path.join(WORK, 'PACKALL.DAT'), new_pack, OVER)
    import elfpatch
    new_elf = os.path.join(WORK, 'SLPM_667.63_new')
    elfpatch.apply(os.path.join(WORK, 'SLPM_667.63'), new_elf)
    import voicesubs
    voicesubs.apply(new_elf)
    out = os.path.join(ROOT, 'test_j.iso')
    subprocess.check_call([sys.executable, '-I', os.path.join(HERE, 'ps2', 'isopatch.py'), ORIG_ISO, out,
                           'PACKALL.DAT=' + new_pack, 'SLPM_667.63=' + new_elf])
    print('built', out)


if __name__ == '__main__':
    main()
