"""Line up the Whisper transcripts of the battle clips (work/asr/<model>/<clip>.srt) for translating.
  python -X utf8 -I tools/battle_draft.py      -> work/battle_asr.tsv (clip, speaker, seconds, model texts...)
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from battle_voices import seconds  # noqa: E402

SPEAKERS = {"ask": "Asuka", "snj": "Shinji", "rei": "Rei", "mst": "Misato", "kwr": "Kaworu", "tuj": "Toji",
            "kns": "Kensuke", "gnd": "Gendo", "kel": "Keel", "top": "Noriko (Gunbuster)", "eva": "Eva",
            "ev3": "Unit-03"}


def srt_text(p):
    if not os.path.exists(p):
        return ""
    lines = open(p, encoding="utf-8").read().splitlines()
    return " ".join(l for l in lines if l and not l[0].isdigit()).strip()


def main():
    models = sorted(d for d in os.listdir(os.path.join(ROOT, "work", "asr")))
    clips = open(os.path.join(ROOT, "work", "audio", "battle_list.txt")).read().split()
    with open(os.path.join(ROOT, "work", "battle_asr.tsv"), "w", encoding="utf-8") as f:
        f.write("clip\tspeaker\tsec\t" + "\t".join(models) + "\n")
        for c in clips:
            t = [srt_text(os.path.join(ROOT, "work", "asr", m, c + ".srt")) for m in models]
            f.write("%s\t%s\t%.1f\t%s\n" % (c, SPEAKERS.get(c.split("_")[0], "?"), seconds(c), "\t".join(t)))
    print(len(clips), "clips, models:", models)


if __name__ == "__main__":
    main()
