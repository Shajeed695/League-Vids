# League Vids handoff

## Start here

Read [League Editing Guidelines.md](League%20Editing%20Guidelines.md) for creative decisions and [League Tools Guide.md](League%20Tools%20Guide.md) for the current commands. The guidelines describe the desired edit. The scripts automate part of that guidance. Follow the creator's latest instructions when the two differ.

**Current scope** � The automation update has been tested with temporary exports and a plan on cached Ambessa analysis. The Ambessa match is finished. Leave its files intact. No new full video has been commissioned.

## Working environment

- Windows PowerShell, repository root `C:\Users\Shajeed\Videos\League Vids`. Run `git status -sb` and inspect local changes before editing. The remote is [Shajeed695/League-Vids](https://github.com/Shajeed695/League-Vids), branch `main`. Check the current revision with `git log -1`.
- Use `.\.league-env\Scripts\python.exe` (Python 3.12), FFmpeg and FFprobe. The scripts use local models and a patch-specific item catalog under `Models`. A fresh clone will lack these, the environment and the media. Inspect what is present before running anything.
- Keep `Raw Footage`, `References`, `Sound effects`, `Edits`, `Models` and `.league-env` out of Git. Preserve originals. The only requested video deliverable is MP4. No Shotcut project. Never publish a video without a separate request.
- Only use added audio supplied by the creator for editing. Ignore generated assets in historical edit folders. Check for `Sound effects/shop.wav`. If absent, keep eligible icons silent and report the missing cue. Check which assets are actually available each session.

## Workflow for a future edit

1. Identify the requested recording and inspect the tracks, HUD, first wave and end of gameplay. Ambessa has one mixed track. The newer OBS test uses track 1 combined, 2 microphone, 3 game and 4 reserved. Verify this before using the default speech track. Check each new file. The current renderer uses the first audio stream and expects 16:9 at 60 fps.
2. Prefer the guide's **plan-only** command for the first pass. Even this writes analysis and replaces review files. The drag-and-drop launcher runs through export. Outputs are under `Edits/League/<recording stem>/`. Copy any review files or MP4 worth preserving before rerunning. Keep manual cut lists separate from `suggested.csv`.
3. Review `Review.md`, `plan.json`, `speech.json`, `settings.json` and the source footage. Compare the skipped material with both sides of every join. Check every fight, including engagements with no kill or large health drop. Use the guidelines for opening protection, objectives, purchases and speech. Keep uncertain passages and give the creator both source and edit timestamps with context.
4. Apply corrections using a separate CSV or an authorised change to the settings. CSV times are source seconds. A CSV bypasses automatic selection, including fight protection, but the renderer still decides transitions and pop-ups. Review those decisions before exporting. Check reset evidence and speech warnings in the report.
5. Check the rendered file's streams, timing and last frames. Watch and listen all the way through for a final editorial review. Distinguish technical verification, sampled review and a full watch in the delivery message.

## Automation and remaining judgment

- The default rough target is 1,200 seconds. Old settings retain their targets. Check the actual duration and preserve full plays even when they run longer.
- Speech windows protect detected words and possible continuations. Review warnings at fixed limits and manual cuts. Listen for missed words, delayed reactions and incomplete thoughts. Never delete rambling on transcript evidence alone.
- Half-second pullbacks and focus effects alternate on inferred reset skips. Inspect the outgoing footage for false recalls and death-screen errors. Ordinary gaps use straight cuts. Compare pacing against the reference.
- Objective announcements protect nearby action. Review the omitted ranges for farming, last hits, threats and fights the HUD missed. Retain uncertain sequences.
- Check inventory changes separately. Verify actual spend, cooldowns, visible purchases, undos and game patch.

## Regression examples and checks

- Reference file is `References/bausffs reference video.mp4`. See the timestamp table in the guidelines. Its facecam and branded opening are not required.
- Existing test output is `Edits/League/ambessa adc game 1/Match.mp4` (15:01). The older refined edit is a different file. Test export 05:07 and raw 10:40–10:53 show the delayed Zilean explanation. Test export 06:12 and 07:43 cut into unfinished speech. Use these as listening checks.
- Raw Ambessa starts the first wave around 03:40 (game clock 01:00). Preserve the level-three Fiddlesticks gank around raw 05:30 and the bot bush, Katarina kill, Baron and recall around raw 22:20–23:38. No KDA-only test proves that the entire setup survived.
- For future code changes, run `.\.league-env\Scripts\python.exe -m unittest discover -s LeagueTools` and check a plan against real footage. Tests include a temporary synthetic export. Run them only when testing is part of the task. Technical tests do not evaluate sentence meaning or taste.
