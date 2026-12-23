# Progress

## 2026-12-20 - survey (done from the Claude app, before Claude Code started)
- Finished: disc layout read, main containers identified, script/text located and sized where possible, effort
  estimated. Everything found is in NOTES.md; the survey scripts are in tools/survey/.
- Not done yet: Redump check, full text dump, anything in PCSX2.
- Next step: milestone 1 in docs/PLAN.md (start with "First steps" in CLAUDE_CODE_PROMPT.md).

## 2026-12-21 - disc opened and surveyed (milestone 1, except Redump)
- Finished: chdman (official MAME 0.289, checksum checked) in tools/ext/mame; the .chd extracted to
  work/...(Japan).iso (a DVD image; CRC32 099E30AC). PACKALL.DAT (all game files) **fully decoded**: header
  keys, one-byte XOR, checksum, LZSS, directory - tools/packall.py, all 5,447 checksums verified; everything
  extracted to work/pack. Text and picture survey done (NOTES.md). Shared PS2 tools copied from Oh My Goddess.
- Learned: story script = plain Shift-JIS text files (~8,600 chars, 453 voiced lines, all with on-screen
  text); system text in prm/strparam.hpd and shopparam.hpd; much menu text and 83 loading/synopsis screens are
  pictures (PNG); the font has no half-width English letters (font work needed); DATA00.DAT is 3 GB of zeros;
  bundles inside PACKALL use the same format and duplicate some menu pictures. Detective Evangelion uses the
  same archive scheme (same header keys) - tools/packall.py may open its DATA01-03.
- Didn't work: Redump check - redump.org refused connections (http and https) from this PC today.
  tools/survey/isocat.py is too slow for big files.
- Next step: retry Redump; write the PACKALL rebuilder (recompute checksums, update bundles); then look at
  font.dat and get a first English line on screen in PCSX2 (set up captures/pcsx2, port 28143).
- User answered (2026-12-21): battle voices get subtitles, as unobtrusive as possible; ADV spellings. Repo
  name still open.

## 2026-12-21/22 - English in the game (unattended overnight run)
- Finished (each checked by screenshots in the private PCSX2 unless marked):
  - Font: proportional English letters, digits and full-width letters; story box wraps English by width.
  - Story: all 495 lines translated (script/BattleOrchestra_script.xlsx) and shown in the game; speaker
    name plates in English on the correct side; stage titles centred.
  - System text (138 strings), staff roll (readings partly guessed - see below), 42 shop items, shop
    prices ("2 000 00M yen" style, "Locked").
  - Menu pictures relettered: rules, options, team/unit stats, stage names, pause menu, results, Yes/No,
    difficulty, Eva names, battle banners (LAUNCH READY ... MISSION FAILED), WARNING events (checked in a
    battle: "The Eighth Angel, Sandalphon, attacks!"), shop stamps, main-menu help lines.
  - "Translation by shadwolf-labs" on the Push Start screen (checked).
  - Loading pictures: all 83 translated (helper agent, script/tr/loading.tsv) and relettered
    (tools/loading.py); previews checked, NOT yet seen in the game after the last layout changes.
  - Loading pictures: checked in the game (Story-mode synopsis and a battle tip page show in English).
  - Character-select portraits: BERSERK / BARDIEL / MOD. / Shamshel (tools/selectfix.py); not yet seen in the
    game (those characters are locked at the start).
  - Battle voice subtitles: our own drawing code (tools/voicesubs.py) + 451 translated lines
    (script/battle_voices.tsv). Checked in a Rumble battle: Shinji's "Everyone, let's go!" shows small,
    white, centred at the bottom, no damage to the game's picture. Shop menu, Story mode start and battles
    all still work with it.
- Learned: see NOTES.md (GS command list, swap routine, voice routine, VRAM map, loading pictures).
- Didn't work: hooking the frame submit (FUN_00216cc8 call in the swap routine) - in battle the list is
  flushed part-way through the frame, so the hook never ran; moved to just before the flip is appended.
- Also done 2026-12-22 (night 2): Practice-mode CPU State values Stand / Crouch / Jump / Attack / Auto
  (sheet 014, plain black letters the game tints) - checked in the game. Sound Library screens in English
  (checked; voice items locked, not played). Every workbook line has English. Redump still refuses
  connections. A memory-dump shortcut to reach the staff roll was stopped by the user - not used.
- Full Rumble battles checked (fresh boots): lose/win/Awakening lines subtitled, results screen and
  continue menu in English. Subtitles were landing on the WARNING ticker -> raised (DECISIONS 22); checked
  again: they now sit just above the ticker (Sandalphon event) with no overlap.
- Options and all memory-card messages checked in the game (format, create, save, overwrite, load,
  autoload at boot). Fixed: the slot name was still Japanese ("in 差込口1") -> "in slot 1"; the save's
  title in the PS2 browser is now English (checked on the private memory card).
- Endless mode checked (Kills counter, subtitles). Old test screenshots deleted (kept the folders that
  prove findings: t11 t12 t19 t25-t28 t31 t33 t35 t37-t39 t41 t42 t46-t48).
- 2026-12-22 (user OK for test shortcuts): Shinji's whole story route played in the emulator with 1-HP
  enemies (TEST_HP1 test build): all 6 stages, synopses, dialogue, battle lines, results screens, staff roll.
  Found and fixed: boxes between names in the staff roll (space glyph), shop pop-up 新商品入荷 and four
  other program messages still Japanese (DECISIONS 27-28).
- Rei's and Asuka's routes also played to the end (same shortcut): all in English except two name tags
  (typo in the original scripts, fixed and checked: DECISIONS 29). New battle line "Ten billion years too
  early!" seen in the game.
- All six story routes played to their staff roll in the emulator (Shinji, Rei, Asuka, then unlocked in
  turn Toji -> Kensuke -> Kaworu; test build with 1-HP enemies, Auto Save on the private card). Everything
  seen is in English. The private test card now holds an all-unlocked save.
- Unclear battle voices re-run through six Whisper models (DECISIONS 25): 455 of 473 clips now subtitled;
  the rest are breaths/grunts or the one shout no models agree on (ask_ex2_004).
- Release tooling prepared, not run (tools/release.py, DECISIONS 21).
- Next step: Shop purchases with the unlocked save (Sound Library voices, gallery); retry Redump; then, when
  the user says the game is done, release.
- For the user to decide (nothing blocks the work):
  - Staff roll name readings marked "reading guessed" in the workbook's notes.
  - Loading screens: 120 "Abandoned Zone 28" wording.
  - Wordless battle cries (おりゃ, ほっ) get no subtitle - say if you want "Hyah!"-style ones.

## 2026-12-22 (evening) - Unit-A / Unit-B, readable money
- Finished (user's answers: "Unit-Otsu, switch to Unit-A and Unit-B. Money format, should change to make more
  readable. Asukas banner is fine"):
  - 乙号機 / 甲号機 are now "Unit-B" / "Unit-A" everywhere (DECISIONS 30); the story-select tab reads "EVAB" in
    the game's lettering style. Checked in the game: tab and "Evangelion Unit-B" (captures/t59).
  - Money in millions with commas everywhere (DECISIONS 31): shop prices "100,000M yen", Funds bar
    "4,112,990M yen", Battle Results "30,000M yen", "-110M yen", "4,142,880M yen". Checked in the game
    (captures/t57, t58, t59, t60).
  - Asuka's banner kept (DECISIONS 32).
- Learned: window layouts (d/win/NNN) and how the picture digits work - NOTES.md "Window layouts" and
  "Money displays". Slot positions are stored in the layout AND in its animation files.
- Problem found: at 12:05 today something outside this session rewrote CLAUDE.md, CLAUDE_CODE_PROMPT.md,
  NOTES.md and docs/PLAN.md at the same moment. NOTES.md shrank to its first section (797 bytes). It has been
  rebuilt from this session's own edits (all of them replayed) and merged with the few new lines of the short
  version. CLAUDE.md, CLAUDE_CODE_PROMPT.md and PLAN.md were left as they are now.
- Normal test disc rebuilt after the checks (story enemies at normal HP again).
- Next step: Shop purchases with the unlocked save (Sound Library voices, gallery); retry Redump; release when
  the user says the game is done.

## 2026-12-22 (night) - release preparation
- Restore question answered: nothing was lost. CLAUDE.md, CLAUDE_CODE_PROMPT.md and PLAN.md differed from the
  session-start copies only in the chdman lines; NOTES.md was rebuilt from this session's history.
- Redump: the libretro copy of the Redump PS2 list matches our image exactly (SLPM-66763, reprint SLPM-66957).
- Sound Library: character names in English (workbook sheet "voice", DECISIONS 34) and its voices subtitled
  (DECISIONS 33): checked in the game, Toji's clips 01-03 (captures/t67, t68).
- Release files: README.md, .gitignore, screenshots/ (10), DECISIONS 35. tools/release.py v1.0 run: patch
  work/release/Evangelion.Battle.Orchestra.English.v1.0.xdelta (211.8 MB), checked by applying it to the
  Redump image: gives the test disc exactly (CRC32 13025E27, MD5 04da4608b65004de3aee28dc9fe165e5). A fresh
  rebuild gives the same disc.
- Found and fixed: the build read the English only from the spreadsheet (not published), so a copy from
  GitHub would have built a Japanese disc. The build now writes script/en/*.tsv (English only) and uses them
  when there is no spreadsheet (checked: same 781 lines). Stale duplicate lines removed from script/tr/shop.tsv.
- Learned: NOTES.md "Battle voice subtitles" (Sound Library voice routes).
- Next step (needs the user): say when the game is done; then git init/commit/push to
  https://github.com/shadwolf-labs/evabatorchestra-ps2-en and the v1.0 release (both need the user's OK).
  The repo would include, like Gunbuster PS2: tools, docs, NOTES, README, screenshots, script/en, script/tr
  and script/battle_voices.tsv (these two also hold Japanese text, as Gunbuster's script batches do) - not
  the workbook, discs, work/, captures/ or chdman. CLAUDE.md names folders on this PC; say if it should stay
  out of the public repo.
- 2026-12-22: user playing in the private PCSX2 (launched on the normal desktop). For that its PCSX2.ini now
  has HideMainWindowWhenRunning = false, SDL/XInput = true, OutputMuted = false. Before the next hidden test
  run set OutputMuted = true again (else test runs play sound on the speakers); close the user's window first
  (the build can't write test_j.iso while it is open).
- 2026-12-22 (late): story text typed ~3x slower than the Japanese (8 frames a letter for ~3x the letters):
  now 3 frames a letter (DECISIONS 36), checked in the game (t84). Release patch remade: applies to the
  Redump image and gives the new test disc (CRC32 11438A3A, MD5 440dd7496bb447f73f655014bd6f7a2f).
  The private PCSX2's Pad1 now has the user's XInput pad AND the keyboard keys (both lines per button;
  backup of the old ini in the session scratchpad); OutputMuted set back to false for the user - set true
  before hidden test runs.

## 2026-12-22 (night) - v1.0 released
- User: "release to github please". Pushed to https://github.com/shadwolf-labs/evabatorchestra-ps2-en (main)
  and published release v1.0 with the patch (SHA-256 checked against the upload) and README.txt.
- Before pushing: font path in script/pictures.json made relative (pics.py resolves it from the project
  folder), personal folder paths removed from CLAUDE.md and GLOSSARY.md, README notes the Windows fonts.
- Cleanup (user: "clean up any old unneeded files but keep the patched image"): deleted all test screenshot
  folders in captures/ (the ones cited above as proof are gone; README screenshots are in screenshots/),
  the 32 PCSX2 save states from test runs (all from old builds), and build leftovers/previews in work/
  (rebuilt by build.py). Kept: test_j.iso, the .chd and work/ original .iso, work/pack, PACKALL.DAT,
  SLPM_667.63, audio/battle, dis.txt, the Whisper results, work/release, the PCSX2 copy and memory card.
- Next step: none planned; fixes from play reports go into v1.1 (tools/release.py v1.1).
