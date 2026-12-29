# League Vids handoff

## Start here

Read [League Editing Guidelines.md](League%20Editing%20Guidelines.md) for creative decisions and [League Tools Guide.md](League%20Tools%20Guide.md) for the current commands. The guidelines describe the desired edit. The scripts automate part of that guidance. Follow the creator's latest instructions when the two differ.

For development tasks, read the [Development Roadmap](Development%20Roadmap.md) for priorities, status and validation plans, then [Design Decisions](Design%20Decisions.md) for the reasoning, proposed values and exceptions. Resume from these documents after compaction or in a fresh session. Check the latest creator instructions and repository state before acting.

**Current scope** — Phases 1 and 2 shipped in `ef5de11`. Match #1 and Match #2 have finished edits. Preserve the Match #1 regression collection and the existing Match #2 files. The creator requested Phase 3A gameplay protection and Phase 3B pacing and audio assistance. See the roadmap for validation status. Phase 3C precision farming and Phase 3D advanced interpretation remain deferred. No Match #3 edit is requested yet.

Keep the roadmap current when priorities, approval or test results change. Record design rationale, exceptions and superseded values in the decision log. Distinguish creator preferences from suggested defaults. A roadmap entry alone does not authorise implementation. Keep individual match choices in that match's local `decisions.json`.

## Working environment

- Windows PowerShell, repository root `C:\Users\Shajeed\Videos\League Vids`. Run `git status -sb` and inspect local changes before editing. The remote is [Shajeed695/League-Vids](https://github.com/Shajeed695/League-Vids), branch `main`. Check the current revision with `git log -1`.
- Use `.\.league-env\Scripts\python.exe` (Python 3.12), FFmpeg and FFprobe. The scripts use local models and a patch-specific item catalog under `Models`. A fresh clone will lack these, the environment and the media. Inspect what is present before running anything.
- Keep `Raw Footage`, `References`, `Sound effects`, `Edits`, `Models` and `.league-env` out of Git. Preserve originals. The only requested video deliverable is MP4. No Shotcut project. Never publish a video without a separate request.
- Only use added audio supplied by the creator for editing. Ignore generated assets in historical edit folders. Check for `Sound effects/shop.wav`. If absent, keep eligible icons silent and report the missing cue. Check which assets are actually available each session.

## Match numbers

Use one permanent number per recording. Match #1 is Ambessa. Use `Regression/Match #N/` for clips from one match and `Edits/League/Match #N/Match #N.mp4` for its edit. Use that same number for any other single-match folder. Encode the space and hash as %20%23 in Markdown links.

Keep `matches.sqlite3` in the project root even after deleting footage. This local index is created on first use. Back it up when moving computers. The launcher prints the assigned number. Ordinary OBS filenames get the next number, starting at 2. Identical file contents keep the same number across renames. Changed bytes count as a different recording. An explicit filename such as `Match #2.mp4` requests that number and conflicts are rejected. Register the recording before creating its clip folder. Existing numbered folders reserve their numbers.

## Workflow for a future edit

1. Identify the requested recording and inspect the tracks, HUD, first wave and end of gameplay. Ambessa has one mixed track. The newer OBS test uses track 1 combined, 2 microphone, 3 game and 4 reserved. Verify this before using the default speech track. Check each new file. The renderer defaults to the first audio stream. Use the optional stem mix only after verifying track assignments. It expects 16:9 at 60 fps.
2. Prefer the guide's **plan-only** command for the first pass. Even this writes analysis and replaces review files. The drag-and-drop launcher runs through export. Outputs are under `Edits/League/Match #N/`. Copy any review files or MP4 worth preserving before rerunning. Keep manual cut lists separate from `suggested.csv`.
3. Review `Review.html`, `joins.json`, `decisions.json`, `Review.md`, `plan.json`, `speech.json`, `settings.json` and the source footage. Compare the skipped material with both sides of every join. Check every fight, including engagements with no kill or large health drop. Use the guidelines for opening protection, objectives, purchases and speech. Keep uncertain passages and give the creator both source and edit timestamps with context.
4. Preserve explicit edit choices and their reasons in decisions.json. Apply corrections using a separate CSV or an authorised change to the settings. CSV times are source seconds. A CSV bypasses automatic selection, including fight protection, but the renderer still decides transitions and pop-ups. Review those decisions before exporting. Check reset evidence and speech warnings in the report.
5. Read the relevant QC report and benchmarks.jsonl. Check the rendered file's streams, timing and last frames. Use --mode review --joins for focused previews. Keep the final at full resolution. Release disposable caches after approval. Watch and listen all the way through for a final editorial review. Distinguish technical verification, sampled review and a full watch in the delivery message.

## Automation and remaining judgment

- The default rough target is 1,200 seconds. Old settings retain their targets. Check the actual duration and preserve full plays even when they run longer.
- Speech windows protect detected words and possible continuations. Review warnings at fixed limits and manual cuts. Listen for missed words, delayed reactions and incomplete thoughts. Never delete rambling on transcript evidence alone.
- Half-second pullbacks and focus effects alternate on inferred reset skips. Inspect the outgoing footage for false recalls and death-screen errors. Ordinary gaps use straight cuts. Compare pacing against the reference.
- Objective announcements protect nearby action. Review the omitted ranges for farming, last hits, threats and fights the HUD missed. Retain uncertain sequences.
- Check inventory changes separately. Verify actual spend, cooldowns, visible purchases, undos and game patch.

- Inspect `gameplay.json`, the events in `plan.json` and the pacing panel in Review.html. Confirm Flash slot, R behaviour and track assignments for each match. Look for missed activation countdowns and cuts through farm or level sounds. Never infer safety from an empty detector result. Pacing and gold checks need human review. Apply approved microphone choices through the existing mix settings only after listening to isolated stems.
- Keep timing and storage notes alongside benchmarks in the local match folder. Describe unavailable usage metrics honestly.

## Independent testing

- Before testing code or scripts, define pass criteria from the creator's intended outcome. Specify inputs, observable results, relevant tolerances and a counterexample. For example, a long travel skip must stay plain while an eligible death-screen skip gets a transition. Check the rendered effect when testing the renderer.
- Delegate each test round, including retests after fixes, to a fresh agent with no inherited conversation. Prefer an older, lighter coding model such as `gpt-6.1-sol` when available. Provide requirements, criteria, files, commands and constraints. Invite additional edge cases. Keep test outputs temporary and preserve existing edits.
- The tester runs checks independently and reports pass, fail or unverified for each criterion with evidence and reproduction steps. Report defects without changing the implementation or weakening criteria. A successful command alone cannot establish editorial correctness.
- The implementing agent reviews findings, fixes failures and requests fresh verification. Disclose unavailable independent testing, blocked checks and any remaining audiovisual review. Never count an unverified criterion as passed.
- After a failure, fix it and retest with a new agent using the same success criteria. If it fails again, try up to two more fix and retest rounds. Then isolate or disable the unreliable behaviour, continue other work and list each unresolved script, failed criterion and practical fallback in the final report. Preserve evidence for the next session.

## Regression examples and checks

- Reference file is `References/bausffs reference video.mp4`. See the timestamp table in the guidelines. Its facecam and branded opening are not required.
- Use [the local Match #1 regression collection](Regression/Match%20%231/README.md) for independent checks. Keep Regression outside Git and preserve it during cleanup. The original recording and both Ambessa edit folders are gone. Check SHA256SUMS before relying on the fixtures.
- The eight excerpts use original source frame offsets in clips.json. Use the cached full-match JSON for planner tests. Do not treat excerpts as complete games. Test fresh extraction and complete renders on a new full recording when needed.
- Check first wave at 03:40, Fiddlesticks around 05:30, the delayed Zilean explanation at 10:40-10:53 and the uninterrupted bot bush through Katarina, Baron and recall at 22:20-23:38. See the collection README for other join checks.
- For future code changes, run `.\.league-env\Scripts\python.exe -m unittest discover -s LeagueTools` and check a plan against real footage. Tests include a temporary synthetic export. Run them only when testing is part of the task. Technical tests do not evaluate sentence meaning or taste.
