# Technical notes - Battle Orchestra (PS2, SLPM-66763)

First survey 2026-12-20 (Claude app, partial). Disc opened and surveyed 2026-12-21 (Claude Code).

## Image
- `Shin Seiki Evangelion - Battle Orchestra (Japan).chd`: CD-type CHD (one MODE1/2048 track) holding a
  single-layer **DVD** image. `tools/ext/mame/chdman.exe` (MAME 0.289, official build, SHA-256 checked)
  `extractcd -i X.chd -o X.cue -ob X.bin` gives plain 2048-byte sectors: renamed to
  `work/Shin Seiki Evangelion - Battle Orchestra (Japan).iso` (the original .chd is untouched).
- 1,745,840 sectors = 3,575,480,320 bytes. CRC32 **099E30AC**, MD5 0edadae2c047c717c33b9745236ae270,
  SHA-1 a5b05b58d86a2039dce49d0b6171e8a16706419e. The CRC matches the one cdromance lists. **Matches Redump**
  (checked 2026-12-22 in the libretro-database copy of the Redump PS2 DAT, as redump.org itself refuses
  connections from this PC): same size, CRC32, MD5 and SHA-1, listed for SLPM-66763 and for the reprint
  SLPM-66957 (same image), file name "Shin Seiki Evangelion - Battle Orchestra (Japan).iso".
- SYSTEM.CNF: BOOT2 = cdrom0:\SLPM_667.63;1, VER 1.02, VMODE NTSC.
- CHD details (from the short NOTES.md version written outside this session on 2026-12-22 12:05): CHD v5
  made with chdman createcd (codecs cdlz/cdzl/cdfl), SHA-1 d7ad237348ecc5e218320b6d27e954dc5753b7b1, raw SHA-1
  63396fe766c1360c6ba5543cdbf357447a58daa6; metadata `TYPE:MODE1 FRAMES:1745840`. Another chdman is on the PC:
  %USERPROFILE%\Downloads\mame0205b_64bit\chdman.exe (used by ..\..\Lodoss PCE).

## Files on the disc
| File | LBA | Size | What |
|---|---|---|---|
| SLPM_667.63 | 309 | 3,928,368 | program. One LOAD segment: file 0x80 = address 0x100000. RenderWare (core built Jun 9 2005), libpng, zlib, libtiff |
| MODULES\ | 2228- | | IOP modules incl. RWA.IRX (RenderWare Audio), CDVDSTM, RTFSSIOP |
| DATA00.DAT | 2583 | 3,221,225,472 | **all zeros** (checked): padding that pushes the real data to the outer, faster part of the disc. Nothing to translate |
| OP.DAT | 1575447 | 58,163,204 | opening movie: MPEG-2 program stream, 640x480, 29.97 fps, 1:23, **video only** (sound presumably from an RWS stream). Music video with the logo only - no dialogue, no credits |
| PACKALL.DAT | 1603848 | 212,067,409 | **every game file** (5,447 files), see below |
| RWS\001-017, 020, 021 .RWS | 1707397- | 0.5-4 MB | RenderWare audio streams (`rws/%03d.rws` in the program): music |

Same layout as Detective Evangelion (same developer Headlock): RWS folder, 3 GiB DATA00.DAT, and data files
that start with the same scrambled header bytes. Its DATA01-03.DAT very likely use the PACKALL format below
(compared the first bytes: same header keys). Not tested there - that project's business.

## PACKALL.DAT format (solved 2026-12-21; `tools/packall.py list|extract`, every block's checksum verified)
From the program: 0x2632a0 read block, 0x261f30 XOR, 0x261d30 checksum, 0x262a30 LZSS, 0x263580 lookup.
- Block = 12-byte header + payload. Header words: w0 ^ 0x1F84C9AF = unpacked size; w1 ^ 0x9ED835AB = packed
  size (0 = stored); w2 = checksum.
- Payload is XORed with one byte: (sum of w2's four bytes) & 0xFF, or 0xAA if that is 0.
- Checksum (over the payload after un-XOR, before decompression): v = 0x23456789; for each byte b at index i:
  x = b + v; v += rotl(x, (i + x) & 31). 0 -> 0xAAAAAAAA. The game checks it, so a rebuild must recompute it.
- Packed payload: Okumura LZSS (4096 ring, max match 18, min 3, ring starts at 4078, ring filled with **0**).
- Block at offset 0 = directory: entries {u16 name length (padded), u16 ?, u32 ? (hash?), u32 offset, name},
  next entry at +length+12, ends at length 0. Offset is counted from the end of the directory block.
- Names look like `d/scr/adv/001/001.txt` (the program asks for `1:d/...`).

## What is inside PACKALL (5,447 files)
- `d/scr/adv/001-005,007/00N.txt` (36 files): **story mode scripts**, plain Shift-JIS text with tags
  (`<v mst_11_001>` voice clip, `<chr ...>`, `<campos ...>`, `<gobattle>`, `<shop>` ...). Speaker line
  "ミサト：" then 「text」. About **8,600 Japanese characters**, 453 voiced lines, **every voiced line has its
  text on screen** -> no story subtitles to make. Speakers: Misato, Kaworu, Kensuke, Toji, Asuka, Shinji,
  Keel, Rei, Gendo. Stage titles in the script (e.g. 「第三使徒　サキエル」).
- `d/scr/adv/str/001.txt`: **staff roll**, same text format (cast and staff names as `<text ...>` lines).
- `d/prm/*.hpd` + `format*.txt`: parameter tables; the format files describe each table's fields (self-
  documenting). Text in: `strparam.hpd` (memory-card messages, option-menu help lines, battle-rule help: about
  140 strings), `shopparam.hpd` (unlockables: Angels/Evas, maps, voices, BGM titles; names are char[32]),
  small bits in mapparam/voiceparam/cmnparam.
- `d/fnt/font.dat` (208,599 bytes) + `fontlist.txt`: the game font holds **only the characters listed in
  fontlist.txt** (Japanese, full-width ＡＢＣ/ａｂｃ/０-９; **no half-width English letters**). English needs
  font work: add half-width glyphs (and probably proportional widths) - main technical job, as in Girlfriend
  of Steel 2nd.
- `d/snd/vce/*.vag` (889 voice clips), `d/snd/se/*.vag` (sound effects).
- Pictures are plain PNG (stored, not compressed in the archive) - easy to edit and put back.
- `d/pack/*.dat` (429 bundles) are **archives in the same PACKALL format** (`tools/packall.py` opens them).
  They hold copies of files for faster loading: some `d/win/tex/*.png` menu pictures are in up to 4 bundles
  each, so a translated picture must be replaced in the loose copy **and** in every bundle that has it.
- 3D models/animation: `d/chr`, `d/map`, `d/win` (.rp2, .han, .hat, .asd, .mwp).

## Picture survey (2026-12-21, contact sheets of all 300 PNGs)
- `d/win/tex/001-029` (29 sheets of menu parts): about 20 hold Japanese: mode menu help text, options, rule
  settings, battle result words (撃破数, 戦闘時間 ...), stage names (第3新東京市 ..., English small print
  already beside them), difficulty help, Eva names (エヴァンゲリオン初号機 ...), battle banners (発進準備,
  出撃, 活動限界, 完全勝利, 任務完了, 任務失敗), "WARNING!!" event text (Angel names), shop words, yes/no,
  "仲間の戦闘不能 / 作戦失敗 / 再起動". Mode names (Story Mode ...) and PUSH START are already English.
- `d/tex/loading/001-047`: item and character tip screens (Japanese paragraphs over 3D renders);
  `101-136`: **36 story synopsis screens** (5-8 lines of Japanese each). Biggest picture job: 83 screens.
- `d/tex/select`: character portraits with English names already; a few have Japanese labels
  (暴走 berserk, 改, 寄生 ...). `d/tex/cg`: title/logos (English already), "to be continued" (English).
- `d/tex/cutin`, `face`, `std` (pilot cut-ins), `stage`: no text.
- Opening movie: logo only.

## Voices
- `d/snd/vce/*.vag`: 889 clips. 416 are used by the story scripts (all with on-screen text). The other ~470
  are battle voices (special-attack shouts `*_ex*`, character lines by stage number, Gunbuster `top_*`, shop
  "voice" unlockables) - **no on-screen text**. The user decided (2026-12-21): they get subtitles.
- 473 clips are not named by any story script (tools/battle_voices.py lists them and writes
  work/audio/battle/*.wav; VAG = 48-byte big-endian header "VAGp", size at 12, rate at 16, then PS-ADPCM).
  Longest 11.1 s. Rumble battles start with Misato's mst_other_001a/b.

## Battle voice subtitles (tools/voicesubs.py, working in PCSX2 2026-12-22)
- Voice paths are sprintf'ed into one buffer 0x4DB3F0 by FUN_00338100/160/1a0/240/2e0 ("1:d/snd/vce/%s_%s_%03d
  .vag" etc.); every battle voice then starts in FUN_0033ce10(voice object, path, flag) (strcpy to obj+0x18,
  state obj+0x60: 1 loading, 2 ready, 3 playing). Hook: first two instructions -> our code (hash of the path,
  djb2-xor, looked up in our table).
- GS: frame mode 640x448 (SMODE2 interlace, frame), colour buffers at pages 0 and 140 (FBW 10, PSMCT32), Z
  PSMZ16S at page 280 (to 349), textures 350-511 (all used). Display/draw environments in a static struct
  0x4D23C0 (env n at +0x28*n, DISPFB at +0x10).
- Drawing goes through a GS command list of 8-byte entries {cmd, arg}, run by FUN_00216070 (from interrupts):
  cmd&0xFF = 1 VIF1 DMA, 2 GIF DMA (normal mode when (cmd&0x300)==0: MADR = arg, QWC = cmd>>12), 0x21 VIF+GIF,
  0x40/0x41 flip (display env 0/1), 0x42 counter, 0x4F callback, 0x7F jump. Append: FUN_00216ee0(arg, cmd).
  Submit (wait for the previous list, swap): FUN_00216cc8. FUN_00218a60 flushes part-way through a frame
  (model drawing), so in battle a frame is submitted in pieces.
- Swap routine FUN_00217228(env 0x4D23C0, frame counter 0x4BEBF4 & 0xFF) appends the flip at 0x217320..;
  our DRAW hook sits there: appends font upload (Z pages 343-347) + letters (context 2, FRAME_2 from the env
  the flip will show) before the flip. Timing: COP0 Count (294.912 MHz). Test mode VS_TEST=names,hold +
  poke the record pointer into STATE (address printed by `voicesubs.py check`).
- Sound Library / menu voices do NOT go through FUN_0033ce10: the library (class around 0x38a150, call at
  0x38aa38) and three menu voices (tuj/kns/kwr_other, 0x35cdb4) call FUN_00342c30(player, name): path via
  FUN_00338160 ("%s.vag" -> 0x4DB3F0), FUN_00261530 (file exists?), then FUN_0025f780(stream, path, 1).
  The same player's FUN_00342b30 (delayed start, used e.g. 0x342fe4/0x34cdac/0x3636a4) starts through
  FUN_002a3700. Hooks: voice2 at 0x342ccc (replaces daddu a1,s0 / jal 0x25f780, path in s0; voice2 does the
  call itself), voice3 at 0x342ba8 (replaces daddu a1,s1; path in s1; the next instruction runs in the jump's
  delay slot). Both use the same lookup, so an ADV voice that is not in the table stays without a subtitle.
  Checked: Toji's clips 01-03 in the library subtitled (captures/t67, t68).
- d/prm/voiceparam.hpd (Sound Library character names, 10 x char[32] at 0xC0 + 0x30*n): workbook sheet
  "voice" (voice#n), written by script.py apply_voice.
- Our block: 0x4DB900..0x4EB900 (second ELF program header); heap start (0x1001D0/D8), pool size
  (0x271BC8/D0, 0x271C14/1C) and sbrk start (word 0x3BAF7C) moved to 0x4EB900.

## Loading pictures (tools/loadfind.py, tools/loading.py)
- d/tex/loading/NNN.png, 640x480 palette PNGs: 001-047 tips/units (white or red Mincho letters with a dark
  outline, labels on red ribbons, text left or right of a 3-D picture), 101-136 centred synopses on black.
  Lines found automatically (white/red pixels next to a dark outline, grouped into line-shaped boxes);
  hexagon labels (dark red on red) are not found and are set by hand (LABELS in loading.py).

## Tools
- `tools/ext/mame/chdman.exe` (not in git).
- `tools/packall.py` (above). Repacking not written yet.
- `tools/ps2/` copied from Oh My Goddess PS2. `mipsdis.py`: set `ELF_FOFF=0x80` for this game's program.
  Careful: it prints sllv/srlv operands as (rd, rs, rt), i.e. `sllv t3, v1, t4` means t3 = t4 << v1.
- `tools/re/xref.py ELF FILEOFFSET...`: finds code building the address of a string (lui/addiu pairs).
- `tools/survey/isocat.py` is very slow for big files (joins sectors one by one); copy big files with a plain
  seek+read instead.

## English text in the game (2026-12-21, working in PCSX2)
- Font (`tools/font.py`): `font.dat` = u32 table[46] of glyph lists per Shift-JIS lead byte (index = lead
  for < 0x81, so single-byte codes use table[0], empty in the original); records {trail, byte1, u16 len,
  RLE}; RLE byte = shade<<6 | run, 32x32 cells, 4 shades (palette 0x4a71c0, white, alpha 0/2a/55/80).
  We append a table[0] list with Cabin Condensed Bold glyphs for 0x21-0x7E (`elfpatch.english_glyphs`).
- Text routines: FUN_002748d0 and FUN_00274bc0 (menus, descriptions; 32 units per 2-byte char, 16 per
  1-byte char) and FUN_00379790 (story box: 20x20 sprites, 20.0 per char, called per character by the
  script reader FUN_00347040, which also wraps after 23-25 chars). All patched (`tools/elfpatch.py`):
  proportional widths from a table in the code cave FUN_001f0170 (dead libtiff LogLuvDecode32), story box
  advance = width*20/32, auto-wrap limits raised to 997-999.
- Story typing speed: after each letter FUN_00347040 sets short 258(obj) = 8 (0x347644 `addiu a0,zero,8`);
  FUN_0034c0c0 counts it down by the frame step and draws nothing more until it is below 0 (~8.6 frames a
  letter). Patched to 2 (elfpatch.py). The box's own check FUN_00379720 (called at 0x347480) is NOT the
  limit (tried). The story reader object has vtable 0x4BBB30 at +20 (found at 0xC4F200 in Asuka's first scene).
- The script reader (FUN_0034e7b0) skips spaces, tabs and CR: scripts write a space as '`' (0x60), drawn
  as an 8-unit blank. '[' (and probably ] { } | ~ _ ^ \) stops the text: don't use them. "//" starts a
  comment, "/*" a block comment.
- Copies: `d/prm/*.hpd` are ALSO in `d/pack/preloadscenepack.dat` - the game reads that copy.
  `tools/build.py` rebuilds every bundle holding a changed file.
- `d/prm/strparam.hpd` (`tools/strparam.py`): 'hpd0' header, count at +0x10, table at +0x24 of
  {index, 0, offset}, strings packed after the table. Index 130-135: character-select descriptions.
- Navigation in PCSX2: Circle = confirm. Boot ~40 s, Start, Start -> main menu (save state slot 1 per
  build). Story: Circle (Eva-01) / Circle (difficulty) / Circle after loading / Circle per message.
  A save state holds the program and PACKALL directory: make new states after every rebuild.

## Testing pitfalls (2026-12-22)
- Starting from an older save state (load:1 made in another run), the Shop & Gallery screen showed only its
  3-D room with no menu; from a fresh boot the same disc shows the menu. Test the Shop from a boot (or a state
  saved in the same run), and don't read a missing menu there as a broken disc before trying that.
- Save states here are unreliable across runs: a menu state (slot 1) later came back as the Shop room with
  no menu and no reaction to buttons. States also keep pictures already loaded (a rebuilt picture only shows
  after it is loaded again). Prefer routes from a fresh boot (about 60 s to the main menu).
- tools/run.py dump:ADDR:SIZE:FILE exists (batched PINE reads); the user stopped the one big dump run -
  don't use large dumps without a reason (C: is nearly full).
- tools/build.py: BUILD_SKIP=loading,select leaves those picture sets out (for bisecting).
- Battle subtitle data: 451 lines = 49 KB of the 64 KB block (record: <IHH dur,nlines,0>, per line <3H x,y,n>
  + n glyph bytes, padded to even). Font upload sends only the atlas rows in use.

## Memory card (2026-12-22)
- Save messages (sys#0-25) take the slot name for %m from the program (0x4AA028 "slot 1", 0x4AA038
  "slot 1-A"; FUN_0033bc.. copies it into a 20-byte buffer).
- Save title: FUN_0033f0d0 builds icon.sys+0xC0 from two program strings (0x4AA1C0 line 1, 0x4AA1E0 line 2,
  "%s%s" at 0x4AA1F8) and stores strlen(line 1) at +6; d/icon/icon.sys is only the template.
- With a save on the card, the game loads it at boot and waits on "Load complete." for a button: test routes
  then need press:Circle after ~38 s, before the logos. Private test card: captures/pcsx2/memcards/Mcd001.ps2
  (an older one kept as Mcd001_before_icon_test.ps2).

## Reaching the staff roll (2026-12-22)
- `TEST_HP1=1 python -X utf8 tools/build.py` (test disc only) turns every `<btlmaxhp>` line, the commented debug
  ones too, into hp=1,1,1. Then run.py `mash:5:1500:Square,Square,Triangle,Circle,Right` from Story Mode
  (Shinji, Normal) clears the whole route in ~20 min: 6 stages, then the staff roll (d/scr/adv/str/001.txt,
  own renderer with the font's glyphs), then the shop pop-up "New item!" (VOICE: Shinji). Circle alone is not
  an attack. Loading str/001 as a story script (format poke at 0x4AACE0 "%03d/%03d") only gives a black screen.
- Program strings 0x4A9F40-0x4AA02F: unlock and card messages (see DECISIONS 27).
- Story characters at the start: Unit-01/00/02. Clearing those three routes (Auto Save ON, private card)
  unlocked Unit-03 (Toji). The private test card now holds that progress (Auto Save ON): routes from a fresh
  boot then autosave after stages ("Saving data..." pop-ups, a button continues).

## Window layouts: d/win/NNN (2026-12-22, tools/moneyfix.py)
- d/win/NNN/mod/NNN.rp2 = the window's layout (RenderWare-style chunks, 3ds max export). Node table: after
  "RootBox", a chunk whose payload starts with the node count, then 56 bytes a node: 3x3 matrix, translation
  (x, y, z) at +36, parent index at +48. x is stored negated (screen x = -x); y likewise (screen y = -y).
- Each node's "3dsmax User Properties" holds `tag=N`; nodes are in the order of those tags (+1 in 069, +2 in 051,
  i.e. after root/extra nodes; checked against the screen). The program finds sprites by tag (FUN_00296590).
- Positions are ALSO stored in the animations d/win/NNN/a01/NNN_00k.rp2 (2 or 6 keys per node): a moved node
  must be changed there too (moneyfix replaces every copy of the exact (x, y) float pair and checks the counts).
- Windows: 051 Battle Results (constructor 0x38bc20), 069 Shop & Gallery Funds bar (0x3890c0), 070 shop list
  (0x388420), 078 story select texts.

## Money displays (2026-12-22)
- Amounts are kept in units of 10,000 yen (万); shop prices in 10 million (千万). Shop price list = text
  (FUN_00388cd0, now writes "100,000M yen"). Funds bar (069) and Battle Results (051, five amounts: Funding
  Bonus, Eva Repairs, Collateral Damage, Total Funds Earned, R&D Funds on Hand) = picture digits from sheet 015
  (0-9 then 兆 億 万 円 cells; the unit sprites b+4, b+9, b+14, b+15 use those cells).
- Each amount: three digit objects of 4 slots (tags b..b+3, b+5..b+8, b+10..b+13). Funds-bar digit class: vtable
  0x4bd080, set = 0x374b70 (vtable at obj+36, count at +16); results class: vtable 0x4bd060, set = 0x375240
  (vtable at +20, count at +12). set(value, mode): mode 0 zero-padded, 1 blank-padded (0 = all hidden), 2
  blank-padded but shows "0". Sprite hide: entry->byte100 |= 1 and node->byte2 &= ~4.
- Split code (6 copies: 0x3892c8, 0x38c254, 0x38c520, 0x38c990, 0x38ce34, 0x38d134) now makes 3-digit groups
  of millions; elfpatch.money_groups wraps each set call (count 3 for the call, 4th slot hidden).

