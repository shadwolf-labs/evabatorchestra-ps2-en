# Neon Genesis Evangelion: Battle Orchestra (PlayStation 2): English Translation

This is an English fan translation of *Shinseiki Evangelion: Battle Orchestra* (新世紀エヴァンゲリオン
バトルオーケストラ, Broccoli 2007, developer Headlock, SLPM-66763) for the Sony PlayStation 2, by
**shadwolf-labs**. The game is a brawler in which Evas and Angels fight it out, with a fully voiced story mode
for Shinji, Rei, Asuka, Toji, Kensuke and Kaworu, and Noriko and Kazumi of *Gunbuster* as guests.

**Also known as:** Evangelion: Battle Orchestra. **Platform:** PlayStation 2 (PS2).

**Current version: 1.0** (22 December 2026). Download it from [Releases](../../releases/latest).

## Screenshots

![Title logo](screenshots/01_logo.png)
![Title screen](screenshots/02_title.png)
![Main menu](screenshots/03_menu.png)
![Story mode character select](screenshots/04_story_select.png)
![Story synopsis](screenshots/05_story_text.png)
![Story dialogue](screenshots/06_dialogue.png)
![Battle with a subtitled voice line](screenshots/07_battle_voice.png)
![Battle results](screenshots/08_results.png)
![Shop](screenshots/09_shop.png)
![Sound Library with a subtitled voice](screenshots/10_sound_library.png)

## Translated

- All story dialogue: 495 lines, with English speaker name plates.
- All game text: menus, options, rules, memory-card messages, the 42 shop items, the Sound Library and the staff
  roll.
- Pictures: menu and help pictures, stage names, unit and team stats, the pause menu, results screens, the battle
  banners (LAUNCH READY, MISSION CLEAR ...), the WARNING event ticker, the shop stamps, the character-select
  portraits and tabs, and all 83 loading screens (story synopses and battle tips).
- Money is written the way English readers expect: "4,112,990M yen" instead of the Japanese 万 units.
- Battle voice lines (Awakening, special moves, wins and losses) are subtitled while they play, in battle and in
  the Sound Library: 455 lines.
- "Translation by shadwolf-labs" on the title screen.

Names follow the ADV Films English release of *Neon Genesis Evangelion*: Shinji Ikari, Rei Ayanami, Asuka
Langley Soryu, Misato Katsuragi, Gendo Ikari, Toji Suzuhara, Kensuke Aida, Kaworu Nagisa, Keel Lorenz, NERV,
SEELE, Angel, AT Field. The game's own Evas 甲号機 and 乙号機 are Unit-A and Unit-B.
*Gunbuster* names follow its official English release (Noriko Takaya, Kazumi Amano).

## Patching

The patch applies to the Redump image of the game (a single-layer DVD image; the reprint SLPM-66957 is the same
image):

| Your copy (Redump) | Patch |
|---|---|
| `Shin Seiki Evangelion - Battle Orchestra (Japan).iso` | `Evangelion.Battle.Orchestra.English.v1.0.xdelta` |

Apply it to the `.iso` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta
patcher. The patcher refuses a file that is not the right image. If your copy is a `.chd`, turn it back into an
`.iso` first with MAME's `chdman extractcd` (the 2048-byte data track is the `.iso`).

Checksums of the `.iso` before patching (Redump):

| Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|
| 3,575,480,320 | 099E30AC | 0edadae2c047c717c33b9745236ae270 | a5b05b58d86a2039dce49d0b6171e8a16706419e |

For the checksums of the patched image, see the release's `README.txt`.

The patched game is meant to run on a real PlayStation 2, burned to a disc or through the usual loaders.

## Known limitations

- The *Evangelion* and *Battle Orchestra* title logos are left as they are, as in the original artwork.
- Songs, grunts and wordless battle cries are not subtitled.
- Some voice lines were transcribed by speech recognition and then checked by hand. A few short or noisy clips
  are best readings.
- The money shown is rounded to millions of yen. Every amount the game hands out is a whole number of
  millions, so nothing is lost.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game. They need Python 3,
Pillow, numpy and openpyxl, on Windows (the relettered pictures use Windows' Times New Roman, Impact,
Segoe UI and Arial Black fonts). This repository contains no game data.

1. Put the Redump `.iso` in `work/` under the name `Shin Seiki Evangelion - Battle Orchestra (Japan).iso`.
2. Copy the two files the build changes off the disc:
   `python tools/ps2/disc_extract.py "work/Shin Seiki Evangelion - Battle Orchestra (Japan).iso" work PACKALL.DAT SLPM_667.63`.
3. Unpack the game archive: `python -X utf8 tools/packall.py extract work/PACKALL.DAT work/pack`.
4. Decode the battle voices (their lengths time the subtitles): `python -X utf8 tools/battle_voices.py`.
5. Run `python -X utf8 tools/build.py`. It builds `test_j.iso`.
6. Run `python -X utf8 tools/release.py v1.0`. It makes the patch in `work/release/`.

The English text is in [`script/en/`](script/en/) (the build writes it from the working spreadsheet, which is
not published) and [`script/battle_voices.tsv`](script/battle_voices.tsv). [`NOTES.md`](NOTES.md) lists this game's formats and addresses.

## Credits

- Translation and hacking: shadwolf-labs.
- Font: Cabin Condensed, © The Cabin Project Authors, SIL Open Font License 1.1 (see
  `tools/fonts/LICENSE_CABIN_OFL.txt`).
- *Shinseiki Evangelion: Battle Orchestra* © GAINAX・khara / Project Eva. © BROCCOLI.

This is an unofficial fan project, not affiliated with the rights holders. Please own the original game.

## Version history

- **1.0** (2026-12-22): first release.
