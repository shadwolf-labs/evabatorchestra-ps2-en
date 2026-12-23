# Battle Orchestra (PS2) English fan translation - starting brief

I want an English fan translation of **Shin Seiki Evangelion - Battle Orchestra (Japan)** (PS2). Read CLAUDE.md
and NOTES.md first - the first survey was only partial because the image is a .chd.

## Where things are
- `Shin Seiki Evangelion - Battle Orchestra (Japan).chd` in this folder (296,954,456 bytes). Read-only.

## How I want it done (same as my earlier PS2 translations: Gunbuster, Oh My Goddess, Yamato PS2, Harlock)
- Translate all text: dialogue, choices, menus, system/memory-card messages, and graphics with Japanese text.
- Subtitle all voiced speech that has no on-screen text (movies, voices), not songs; no theme-song title card.
  Don't move subtitles; black box behind ours if they overlap the game's text. Staff credits in movies: English
  on a black box.
- Spoken lines in doubt: several Whisper models incl. anime-trained ones, consensus; limits in CLAUDE.md.
- "Translation by shadwolf-labs" on the title screen. Must work on a real PS2.
- Reviews: at most two scenes per viewing, jumps/states per scene, cutscenes first; feedback in REVIEW_LOG.md.
- Release when I say it's done: xdelta patch against the Redump image, README with title-screen screenshots, v1.0.

## First steps
1. chdman is already on the PC (%USERPROFILE%\Downloads\mame0205b_64bit\chdman.exe): `chdman extractcd` to an image
   (work\orig\, not next to the .chd), and check that image against Redump.
2. Survey the disc (files, archives, compression, where the text is, story-mode voices, movies) and write NOTES.md.
3. Get the first English line on screen; propose milestones before translating at scale.
