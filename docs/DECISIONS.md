# Decisions

User decisions of 2026-12-20 are in docs/PLAN.md ("Decisions made by the user"). Decisions taken
while working unattended go here, each with how to reverse it.

## 2026-12-21
1. chdman taken from the official MAME 0.289 Windows package (only chdman.exe kept, in tools/ext/mame; the
   rest deleted). Reverse: delete the folder.
2. The extracted image lives in work/ (C: drive, 3.6 GB): the CHD was extracted to it and the .chd left as is.
   Reverse: delete work/*.iso and extract again (25 seconds).
3. tools/ps2/mipsdis.py: file offset now settable with ELF_FOFF (default unchanged). Reverse: restore from
   ..\..\Oh My Goddess PS2\tools\ps2.
4. Following the user's "ADV spellings" (2026-12-21) and the one-name-per-thing rule: the select portrait
   d/tex/select/014.png "Shamshiel" is relettered to ADV "Shamshel" too (the other English names in the art
   already match ADV). Reverse: keep the original 014.png.
5. English letters: Cabin Condensed Bold (SIL OFL, already used in our other PS2 projects), 30 px in the
   game's 32x32 cells, proportional widths, space = 8 units. Reverse: change TTF/FONT_SIZE in tools/elfpatch.py.
6. Code cave for our program changes: FUN_001f0170 (libtiff LogLuvDecode32, used only for a TIFF format the
   game never loads). Reverse: drop the patches in tools/elfpatch.py.
7. Story box auto-wrap after 23-25 characters switched off (limits 997-999); tools/script.py wraps English
   by pixel width instead. Reverse: remove that loop in elfpatch.apply.
8. Spaces in story text are written as '`' (the script reader drops real spaces); shown as an 8-unit blank.
9. Speaker name plates: each English name is drawn proportionally and cut into 32-wide glyphs stored in the
   unused user-defined Shift-JIS area (0xF040...); the script's speaker tags and the program's name table
   (8 used names) are changed to match, so the plates stay on the correct side. Reverse: leave the speaker
   tags Japanese (tools/script.py) and drop NAMES in tools/elfpatch.py.
10. Full-width Latin letters (Ａ-Ｚ, ａ-ｚ) now look like our English letters with proportional width in every
   text routine (so leftover full-width English in data reads naturally). Reverse: drop `fw` in build.py and
   the fa/fb/cc_dbl stubs.
11. Bundles (d/pack/*.dat) holding a changed file are rebuilt automatically by tools/build.py.
12. Story translation (all 495 lines, script/BattleOrchestra_script.xlsx): ADV names (Wondergirl for
   Asuka's ファースト, Unit-Otsu for 乙号機 - see GLOSSARY), Toji's Kansai dialect as casual dropped-g
   English (as ADV did), Keel's 左様 = "Indeed.", 量産型 = "Mass Production Evangelions".
13. Menu/HUD pictures (d/win/tex/*.png) are relettered by tools/pics.py from script/pictures.json: Japanese
   erased, English drawn in a style matched to the art (fonts: Times Bold for the game's serif labels,
   Impact for the stamp, Cabin Condensed for small text). Choices: shop units "000B"/"00M"/"0M" + " yen"
   (the program's 兆/億/千万/円 strings), 未購入 = "Locked", 開発費 = "Funds", event banners LAUNCH READY /
   LAUNCH! / POWER LIMIT / PERFECT WIN / MISSION CLEAR / MISSION FAILED, 乙号機 = "Evangelion Unit-Otsu",
   staged stage names ("Submerged City (Dusk)"). Reverse: remove the sheet from pictures.json.
14. The main-menu help lines (005) are drawn as two sprites per line and two lines share the "できます。"
   end piece: those two lines carry their whole sentence in the first piece and the shared piece is blank.
15. "Translation by shadwolf-labs" sits on the Push Start screen under the copyright line (001: both lines in
   one sprite of fixed size; copyright written "© GAINAX·khara/Project Eva. © BROCCOLI"). The logo itself is
   only in the opening movie and is left untouched. Reverse: drop 001 from pictures.json.
16. Loading pictures (83: tips, unit pages, story synopses) relettered by tools/loading.py from
   script/tr/loading.tsv (translated 2026-12-22). Hexagon labels on 044-047 lettered in English (AT FIELD,
   BACK STEP, ITEM GRAB, DOUBLE JUMP); their duplicate first text line dropped. Terms: 覚醒 = Awakening,
   特徴 = Traits, シンクロ(覚醒)ゲージ = Synch (Awakening) gauge, 必殺技 = special move, 人類補完委員会 =
   Human Instrumentality Committee, チルドレン = the Children. Reverse: drop loading.apply in build.py.
17. Battle voice subtitles (user's decision 2026-12-21, "as unobtrusive as possible"): white letters with a
   thin dark outline, no box, ~19 px high, centred at the bottom inside the TV-safe area, one or two lines,
   shown for the clip's length (+0.6 s; at least 1.5 s + reading time). Drawn by our own code (tools/
   voicesubs.py) just before each frame is shown; font kept in the Z buffer's last pages. Reverse: remove
   voicesubs.apply from build.py.
18. Battle voice lines (script/battle_voices.tsv, 451 of 473 subtitled): transcribed with Whisper large-v3 +
   anime-whisper, kotoba on the 312 clips where those two differed, large-v2/v3 again on padded copies of
   clips that came back empty; consensus by a helper. Lines that repeat a story line reuse the story's
   English. No subtitle for roars, grunts and wordless cries (22 clips, incl. 6 unclear - see progress.md).
   Reverse: empty the english column of a row.
19. Character-select portraits relettered (tools/selectfix.py): 暴走 -> BERSERK, 寄生 + バルディエル ->
   BARDIEL, 改 -> MOD., Shamshiel -> Shamshel. Reverse: drop selectfix.apply in build.py
   (or BUILD_SKIP=select).
20. Subtitle data packed tighter to stay inside the 64 KB we take from the game's memory pool (letters as
   1 byte, only the used rows of the font uploaded) instead of taking more memory. Block now 49 KB.
21. Release tooling prepared (not run): tools/release.py + tools/vcdiff.py copied from Oh My Goddess PS2 and
   pointed at this game. The source checksums in it are those of our .chd-extracted image (MD5
   0edadae2c047c717c33b9745236ae270, SHA-1 a5b05b58d86a2039dce49d0b6171e8a16706419e, 3,575,480,320 bytes),
   still to be confirmed against Redump. Reverse: delete the two files.
22. Battle subtitles sit a little higher (lowest row 384 instead of 412 of 448): at 412 they landed on the
   game's bottom texts - the WARNING ticker ("The Sixteenth Angel, Armisael, attacks!", rows ~399-412) and
   the Practice-mode Damage/Combo counters (~393-425). A fixed position clear of them follows "don't move
   subtitles" and avoids a black box. Reverse: BOTTOM in tools/voicesubs.py.
23. Memory card slot names (put in for %m in the save messages): 差込口１ -> "slot 1", 差込口１―Ａ ->
   "slot 1-A" (multitap), program strings 0x4AA028 / 0x4AA038. Reverse: drop that loop in elfpatch.py.
24. Save title in the PS2 memory card browser: "Ｅｖａｎｇｅｌｉｏｎ / Ｂａｔｔｌｅ Ｏｒｃｈｅｓｔｒａ"
   (full-width, as the browser needs Shift-JIS; the full "Neon Genesis Evangelion" does not fit the 34
   characters). The game builds it at run time (FUN_0033f0d0) - patched to copy one prepared title; the
   icon.sys file on the disc is changed to match. Save data itself is unchanged, so saves from the Japanese
   game still load. Reverse: drop that block in elfpatch.py and build_icon in build.py.
25. Unclear battle clips (user 2026-12-22: "throw multiple whisper models at any unclear spoken audio"): 25 clips
   re-run, louder (loudnorm) with 1 s of silence around them, through large-v2, large-v3, large-v3-turbo, medium,
   anime-whisper and kotoba, one after another (work/unclear_results.txt). Consensus taken: 4 clips that had
   no text now have lines (ask_win_002, mst_50_002, mst_50_005, rei_other_005), kns_58_008 and mst_60_005
   completed. top_ex_003 "Plasma Beam!" and top_ex2_007 "Plasma..." kept as all six models hear them, though
   Gunbuster's glossary has Buster Beam / Inazuma Kick. Still no subtitle: ask_ex2_004 (no agreement:
   エースティック / エーステ / よっしゃい), snj_17_005 and rei_lose_002 (breaths). Reverse: script/battle_voices.tsv.
26. Staff roll test: TEST_HP1=1 python tools/build.py gives every story enemy 1 HP (the developers' own
   commented-out <btlmaxhp hp=1,1,1> line) - test disc only; a normal build leaves the scripts alone.
27. Program messages left in Japanese (found via the staff-roll run): unlock pop-ups "Unit-03 can now be used.",
   "Unit-04 can now be used.", "A new unit has been added\nto Story Mode.", shop pop-up 新商品入荷 = "New item!"
   (16-byte field), delete-data card message "...Deletion cancelled." Reverse: that loop in elfpatch.py.
28. Staff roll spaces: the staff-roll renderer draws the space stand-in '`' as a glyph (it showed as a box
   between first and last names) -> the font now has a blank '`' glyph of space width. Reverse: english_glyphs.
29. Speaker tags written without a colon in the original scripts (アスカ「…………」 and レイ「…………」 in 001/004,
   002/003, 003/003) showed the Japanese name on the plate -> tools/script.py also swaps a name directly
   followed by 「. Checked in the game (Asuka route stage 3).
30. 乙号機 / 甲号機 (user 2026-12-22: "Unit-Otsu, switch to Unit-A and Unit-B"): "Unit-B" / "Unit-A" everywhere
   (workbook, script/tr/*.tsv, battle_voices.tsv, pictures.json "Evangelion Unit-B", loading pictures). The
   story-select tab art "EVA乙" is relettered "EVAB" in the game's slanted outlined style (tools/selectfix.py,
   TABS/B_SIZE/B_SHEAR/B_ROT, sheet d/win/tex/016). Reverse: the same files, and drop apply_tabs.
31. Money (user 2026-12-22: "Money format, should change to make more readable"): every amount is now shown in
   millions with thousands commas, as "4,112,990M yen". Amounts seen so far are whole multiples of 10 million
   yen (shop prices are even stored in 10-million units), so nothing is lost; a part under 1M would be dropped.
   - Shop price list (text): FUN_00388cd0 rewritten in place (elfpatch.py "shop money"), "100,000M yen".
   - Funds bar (d/win/069) and Battle Results (d/win/051, five amounts), picture digits: the program splits the
     amount into 3-digit groups and runs each digit object with 3 digits (elfpatch.money_groups); the slots
     are moved together in the layout and its animation files (tools/moneyfix.py); the 兆/億/万 pictures on
     sheet 015 are now ",", ",", "M" (pictures.json). The game's own show/hide of those pictures gives the
     right commas. Reverse: drop money_groups and the shop block in elfpatch.py, moneyfix in build.py, and
     the three picture entries (were 000B / 00M / 0K).
32. Asuka's story-select banner "SORYU ASUKA LANGLEY" (the game's own English art) is kept - user 2026-12-22:
   "Asukas banner is fine".
33. Sound Library voices are subtitled like battle voices (same lines, script/battle_voices.tsv): the library
   plays them through another routine, hooked twice more in tools/voicesubs.py (voice2/voice3). Reverse:
   delete the voice2/voice3 code and their put() lines in voicesubs.apply.
34. Sound Library character names (voiceparam.hpd) translated: Shinji, Rei, Asuka, Misato, Toji, Kensuke,
   Kaworu, Gendo, Keel, "Noriko & Kazumi" (workbook sheet "voice"). Reverse: empty the english cells.
35. Release files prepared: README.md (Gunbuster PS2 style), .gitignore (also leaves out the .chd and
   tools/ext/ = MAME's chdman, which is not ours to publish), screenshots/ (10 pictures from the checks).
   tools/asr.py no longer names a personal folder (Whisper folder from WHISPER_DIR).
36. Story text types faster (user 2026-12-22: "the subtitle speed is really slow"): the game waits 8 frames
   after each letter (about 7 a second); English lines have ~3x the letters of the Japanese, so they took ~3x
   as long. Now 2 (3 frames per letter, ~20 a second): "The Sixth Angel, Gaghiel" types in 1.2 s instead of
   3.5 s, the time the Japanese line takes (captures/t77, t84). Newline/page waits unchanged. Reverse: the
   TYPE_DELAY patch in elfpatch.py (env TYPE_DELAY=8 restores the game's speed).
