"""Script workbook script/BattleOrchestra_script.xlsx <-> game text.

Sheets
  story   : every 「...」 of d/scr/adv/NNN/NNN.txt (story mode). key = file#n (n-th quote in the file).
            Columns: key, speaker, voice, japanese, english, notes. Lines in `english` are wrapped
            automatically (story box: 460 units, max 3 lines); a manual break is "\\n".
  staff   : <text ...> lines of the staff roll d/scr/adv/str/001.txt (key = str#n).
  system  : d/prm/strparam.hpd strings (key = sys#index). "\\n" = line break (kept as written).
  voice   : Sound Library character names, d/prm/voiceparam.hpd (key = voice#n).
Speaker names (the "ミサト：" lines) come from SPEAKERS below (docs/GLOSSARY.md).
Existing English cells are kept when the workbook is exported again.

  python -X utf8 tools/script.py export      (create/refresh the workbook from work/pack)
  python -X utf8 tools/script.py check       (fit report: story lines too wide/too many, bad characters)
  build.py calls apply(overlay_dir).
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
PACK = os.path.join(ROOT, 'work', 'pack')
XLSX = os.path.join(ROOT, 'script', 'BattleOrchestra_script.xlsx')

SPEAKERS = {'ミサト': 'Misato', 'カヲル': 'Kaworu', 'ケンスケ': 'Kensuke', 'アスカ': 'Asuka', 'トウジ': 'Toji',
            'シンジ': 'Shinji', 'キール': 'Keel', 'レイ': 'Rei', 'ゲンドウ': 'Gendo', '？？？': '???'}
STORY_W, STORY_LINES = 460.0, 3
BAD = set('[]{}|~_^\\`')
QUOTE = re.compile('「(.*?)」', re.S)


def story_files():
    return sorted(p for p in glob.glob(os.path.join(PACK, 'd', 'scr', 'adv', '*', '*.txt'))
                  if os.sep + 'str' + os.sep not in p)


def rel(p):
    return os.path.relpath(p, PACK).replace(os.sep, '/')


def read_story():
    rows = []
    for p in story_files():
        t = open(p, 'rb').read().decode('cp932')
        name = rel(p)[len('d/scr/adv/'):]
        speaker = voice = ''
        pos = 0
        n = 0
        for m in QUOTE.finditer(t):
            before = t[pos:m.start()]
            sp = re.findall(r'^([^<\r\n/]+?)：(?:<v ([^>]*)>)?', before, re.M)
            if sp:
                speaker, voice = sp[-1][0], sp[-1][1]
            elif before.strip():
                speaker, voice = '', ''
            rows.append(('%s#%d' % (name, n), speaker, voice, m.group(1).replace('\r\n', '\\n')))
            n += 1
            pos = m.end()
    return rows


def read_staff():
    t = open(os.path.join(PACK, 'd', 'scr', 'adv', 'str', '001.txt'), 'rb').read().decode('cp932')
    rows = []
    for n, m in enumerate(re.finditer(r'<text ([^ >]+)((?: [a-z]+)*)>', t)):
        rows.append(('str#%d' % n, m.group(2).strip(), '', m.group(1)))
    return rows


def read_system():
    import strparam
    _, recs, strs = strparam.load(os.path.join(PACK, 'd', 'prm', 'strparam.hpd'))
    return [('sys#%d' % r[0], '', '', s.decode('cp932').replace('\n', '\\n')) for r, s in zip(recs, strs)]


SHOP0, SHOPSTRIDE, SHOPN = 0x230, 0x34, 42
VOICE0, VOICESTRIDE, VOICEN = 0xC0, 0x30, 10   # d/prm/voiceparam.hpd: Sound Library character names (32 bytes)


def read_voice():
    d = open(os.path.join(PACK, 'd', 'prm', 'voiceparam.hpd'), 'rb').read()
    return [('voice#%d' % i, '', '', d[VOICE0 + VOICESTRIDE * i:][:32].split(b'\0')[0].decode('cp932'))
            for i in range(VOICEN)]


def read_shop():
    d = open(os.path.join(PACK, 'd', 'prm', 'shopparam.hpd'), 'rb').read()
    return [('shop#%d' % i, '', '', d[SHOP0 + SHOPSTRIDE * i:][:32].split(b'\0')[0].decode('cp932'))
            for i in range(SHOPN)]


EN = os.path.join(ROOT, 'script', 'en')     # English only, one file per sheet (key<TAB>english); in git


def load_wb():
    """{key: (english, notes)} from the workbook; without it (a copy from GitHub) from script/en/*.tsv."""
    if not os.path.exists(XLSX):
        out = {}
        for f in sorted(glob.glob(os.path.join(EN, '*.tsv'))):
            for ln in open(f, encoding='utf-8'):
                ln = ln.rstrip('\n')
                if ln and not ln.startswith('#'):
                    k, en = ln.split('\t', 1)
                    out[k] = (en, '')
        return out
    import openpyxl
    wb = openpyxl.load_workbook(XLSX)
    out = {}
    for ws in wb.worksheets:
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row and row[0]:
                out[row[0]] = (row[4] or '', row[5] or '')
    return out


def export_en():
    """Write the workbook's English to script/en/SHEET.tsv (build.py does this every time)."""
    if not os.path.exists(XLSX):
        return
    import openpyxl
    wb = openpyxl.load_workbook(XLSX)
    os.makedirs(EN, exist_ok=True)
    for ws in wb.worksheets:
        lines = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row and row[0] and row[4]:
                en = str(row[4])
                assert '\t' not in en and '\n' not in en, (row[0], en)
                lines.append('%s\t%s\n' % (row[0], en))
        with open(os.path.join(EN, ws.title + '.tsv'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('# %s sheet of the script workbook, English only (written by tools/script.py)\n' % ws.title)
            f.writelines(lines)


def export():
    import openpyxl
    from openpyxl.styles import Alignment, Font
    old = load_wb()
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for title, rows, extra in (('story', read_story(), 'voice'), ('staff', read_staff(), ''),
                               ('system', read_system(), ''), ('shop', read_shop(), ''), ('voice', read_voice(), '')):
        ws = wb.create_sheet(title)
        ws.append(['key', 'speaker' if title == 'story' else 'style', extra, 'japanese', 'english', 'notes'])
        for r in rows:
            en, note = old.get(r[0], ('', ''))
            ws.append(list(r) + [en, note])
        for col, w in zip('ABCDEF', (14, 10, 14, 60, 60, 30)):
            ws.column_dimensions[col].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row[3:5]:
                c.alignment = Alignment(wrap_text=True, vertical='top')
        ws.freeze_panes = 'B2'
        for c in ws[1]:
            c.font = Font(bold=True)
    os.makedirs(os.path.dirname(XLSX), exist_ok=True)
    wb.save(XLSX)
    print('wrote', XLSX)


_ADV = None


def adv():
    """Story-box advance per character (units of the 20-px box)."""
    global _ADV
    if _ADV is None:
        import elfpatch
        _, widths = elfpatch.english_glyphs(elfpatch.DEFAULT_TTF)
        _ADV = {chr(c): w * 20.0 / 32 for c, w in widths.items()}
        _ADV[' '] = elfpatch.SPACE_W * 20.0 / 32
    return _ADV


def width(s):
    a = adv()
    return sum(a.get(ch, 20.0) for ch in s)


def wrap(text, maxw):
    out = []
    for para in text.split('\\n'):
        line = ''
        for word in para.split(' '):
            cand = word if not line else line + ' ' + word
            if width(cand) <= maxw or not line:
                line = cand
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


def encode_line(s):
    bad = set(s) & BAD
    if bad:
        raise ValueError('characters the game cannot show: %r in %r' % (''.join(sorted(bad)), s))
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    s = s.replace('\u2026', '...').replace('\u2014', '--').replace('\u2013', '-')
    return s.encode('cp932').replace(b' ', b'`')


def apply(over, only_done=True):
    """Write translated files into the overlay directory. Rows without English keep the Japanese."""
    wb = load_wb()
    # story
    for p in story_files():
        t = open(p, 'rb').read().decode('cp932')
        name = rel(p)[len('d/scr/adv/'):]
        n = [0]
        changed = [False]

        def q(m):
            key = '%s#%d' % (name, n[0])
            n[0] += 1
            en = wb.get(key, ('', ''))[0]
            if not en:
                return m.group(0)
            changed[0] = True
            lines = wrap(en, STORY_W)
            if m.group(1).startswith('\u3000'):        # centred title (stage name): centre the English
                lines = [' ' * max(0, int((STORY_W - width(x)) / 2 / width(' '))) + x for x in lines]
            return '「' + '\r\n'.join(x.decode('cp932') for x in map(encode_line, lines)) + '」'
        t2 = QUOTE.sub(q, t)
        if changed[0]:      # speaker tags: 2-letter plate glyphs, same as the program's name table (elfpatch)
            import elfpatch
            plate = elfpatch.nameplate()[0]
            # (three scripts write アスカ「…………」 with no colon: the name still shows on the plate)
            t2 = re.sub(r'^([^<\r\n/「]+?)(：|(?=「))',
                        lambda m: plate.get(SPEAKERS.get(m.group(1)), m.group(1)) + m.group(2), t2, flags=re.M)
        if t2 != t:
            dst = os.path.join(over, rel(p))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(t2.encode('cp932'))
    # staff roll
    p = os.path.join(PACK, 'd', 'scr', 'adv', 'str', '001.txt')
    t = open(p, 'rb').read().decode('cp932')
    n = [0]

    def s(m):
        key = 'str#%d' % n[0]
        n[0] += 1
        en = wb.get(key, ('', ''))[0]
        if not en:
            return m.group(0)
        return '<text %s%s>' % (encode_line(en).decode('cp932'), m.group(2))
    t2 = re.sub(r'<text ([^ >]+)((?: [a-z]+)*)>', s, t)
    if t2 != t:
        dst = os.path.join(over, rel(p))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(t2.encode('cp932'))
    # system strings
    import strparam
    src = os.path.join(PACK, 'd', 'prm', 'strparam.hpd')
    hdr, recs, strs = strparam.load(src)
    ch = False
    for i, r in enumerate(recs):
        en = wb.get('sys#%d' % r[0], ('', ''))[0]
        if en:
            strs[i] = en.replace('\\n', '\n').encode('cp932')
            ch = True
    if ch:
        dst = os.path.join(over, 'd', 'prm', 'strparam.hpd')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        strparam.save(dst, hdr, recs, strs)
    apply_shop(over, wb)
    apply_voice(over, wb)


def apply_voice(over, wb):
    src = os.path.join(PACK, 'd', 'prm', 'voiceparam.hpd')
    d = bytearray(open(src, 'rb').read())
    for i in range(VOICEN):
        en = wb.get('voice#%d' % i, ('', ''))[0]
        if en:
            b = en.encode('cp932')
            assert len(b) < 32, en
            o = VOICE0 + VOICESTRIDE * i
            d[o:o + 32] = b.ljust(32, b'\0')
    dst = os.path.join(over, 'd', 'prm', 'voiceparam.hpd')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(d)


def apply_shop(over, wb):
    src = os.path.join(PACK, 'd', 'prm', 'shopparam.hpd')
    d = bytearray(open(src, 'rb').read())
    ch = False
    for i in range(SHOPN):
        en = wb.get('shop#%d' % i, ('', ''))[0]
        if en:
            b = en.encode('cp932')
            assert len(b) < 32, en
            o = SHOP0 + SHOPSTRIDE * i
            d[o:o + 32] = b.ljust(32, b'\0')
            ch = True
    if ch:
        dst = os.path.join(over, 'd', 'prm', 'shopparam.hpd')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(d)


def check():
    wb = load_wb()
    bad = 0
    for key, (en, _) in sorted(wb.items()):
        if not en or not key[0].isdigit():
            continue
        lines = wrap(en, STORY_W)
        if len(lines) > STORY_LINES or any(width(x) > STORY_W for x in lines) or set(en) & BAD:
            bad += 1
            print(key, len(lines), 'lines:', ' | '.join(lines))
    print('problems:', bad)


if __name__ == '__main__':
    {'export': export, 'check': check, 'en': export_en}[sys.argv[1]]()
