"""Battle voice clips (d/snd/vce/*.vag not used by the story scripts) -> work/audio/battle/<clip>.wav.
  python -X utf8 -I tools/battle_voices.py          (writes the WAVs and work/audio/battle_list.txt)"""
import glob
import os
import re
import struct
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from vag import decode  # noqa: E402

VCE = os.path.join(ROOT, 'work', 'pack', 'd', 'snd', 'vce')
OUT = os.path.join(ROOT, 'work', 'audio', 'battle')


def story_clips():
    used = set()
    for f in glob.glob(os.path.join(ROOT, 'work', 'pack', 'd', 'scr', '**', '*.txt'), recursive=True):
        used |= set(re.findall(r'<v\s+(\w+)>', open(f, 'rb').read().decode('cp932', 'replace')))
    return used


def battle_clips():
    used = story_clips()
    return sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(VCE, '*.vag'))
                  if os.path.basename(p)[:-4] not in used)


def seconds(clip):
    d = open(os.path.join(VCE, clip + '.vag'), 'rb').read()
    size, rate = struct.unpack_from('>II', d, 12)
    return size / 16 * 28 / rate


def main():
    os.makedirs(OUT, exist_ok=True)
    clips = battle_clips()
    for c in clips:
        d = open(os.path.join(VCE, c + '.vag'), 'rb').read()
        assert d[:4] == b'VAGp', c
        size, rate = struct.unpack_from('>II', d, 12)
        pcm = decode(d[48:48 + size])
        with wave.open(os.path.join(OUT, c + '.wav'), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(pcm.tobytes())
    open(os.path.join(ROOT, 'work', 'audio', 'battle_list.txt'), 'w').write('\n'.join(clips) + '\n')
    print(len(clips), 'clips ->', OUT, '; longest %.1f s' % max(seconds(c) for c in clips))


if __name__ == '__main__':
    main()
