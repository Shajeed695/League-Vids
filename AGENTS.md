# League Vids handoff

## Start here

**Editorial decisions after Match #2** — The creator approved the previous review with revisions to wave entry and purchase icons, and added objective audio protection. Follow the guidelines and [review notes](#editorial-review-notes). Trial a slightly longer lead only where changing activities benefits from context. Ask for feedback after the next edit.

Read [League Editing Guidelines.md](League%20Editing%20Guidelines.md) for creative decisions and [League Tools Guide.md](League%20Tools%20Guide.md) for the current commands. The guidelines describe the desired edit. The scripts automate part of that guidance. Follow the creator's latest instructions when the two differ.

For development tasks, read the [Development Roadmap](Development%20Roadmap.md) for priorities, status and validation plans, then [Design Decisions](Design%20Decisions.md) for the reasoning, proposed values and exceptions. Resume from these documents after compaction or in a fresh session. Check the latest creator instructions and repository state before acting.

**Resume at [Package 3B](Development%20Roadmap.md#package-3b-lighter-previews).** The creator chose [B for both decisions](Design%20Decisions.md#28-package-3b-preview-encoding). Trial 4 Mbps draft and 8 Mbps review on AMD hardware and mode-specific software fallback settings. No benchmark or implementation has started. When asked to proceed, first measure current Match #2 exports in isolation. Preserve final encoding, audio and QC. Report results before 3C. This package is separate from the shipped editorial Phase 3B.

**[Package 3A](Development%20Roadmap.md#package-3a-independent-preparation) completed in `2e19ca6` and pushed through `da46e97`.** The [independent preparation and signal caches](Design%20Decisions.md#27-package-3a-preparation-and-analysis-signals) cut track changes to 140–144 s on Match #2. Preserve the existing planner table and export audio selection. Keep comparison evidence private under `Edits/P3A-*`.

**[Package 2C](Development%20Roadmap.md#package-2c-late-start-recordings) completed in `1096094` and pushed through `f85008b`.** Both [opening choices](Design%20Decisions.md#26-package-2c-opening-score-and-uncertain-action) and automatic KDA retries passed independent checks. Check the opening panel in Review.html and `calibration.json` for an uncertain score, ongoing action or an existing death screen. Preserve manual overrides.

**[Package 2B and the shop limiter correction](Development%20Roadmap.md#package-2b-review-and-quality-control)** shipped through `8c79360`. Preserve `level=0`, the 0.96 ceiling and the 120 ms cue delay.

**Separate workstreams.** Phase B is the optional Riot recorder. Keep B1 on hold pending Riot clarification and creator approval. Preserve the [Match #3 intervention baseline](Development%20Roadmap.md#match-3-editorial-intervention-baseline) independently of review rotation when the next edit is requested.

**Current scope** — Phases 1 and 2 shipped in `ef5de11`. Phase 3A gameplay protection and Phase 3B pacing and audio assistance shipped in `bd0d046`. Match #1 and Match #2 have finished edits. Preserve both local regression collections. See the roadmap for validation status. The post-Match #2 update adds calibration, cut audits, purchase fallbacks and confirmed regression timelines. Phase 3C assists review only. Exact farming cuts, potion stack recognition and Phase 3D remain deferred. No Match #3 edit is requested yet.

Keep the roadmap current when priorities, approval or test results change. Record design rationale, exceptions and superseded values in the decision log. Distinguish creator preferences from suggested defaults. A roadmap entry alone does not authorise implementation. Keep individual match choices in that match's local `decisions.json`.

**Engineering handoff** — Phase A centralises geometry in `LeagueTools/hud_geometry.py` and detector defaults in `LeagueTools/detectors.py`. Use [typed HUD observations](Design%20Decisions.md#20-typed-hud-observations-and-unknown-health) from `regions.observations`. Check `.in_game` for gameplay support, `.kda` for score visibility and `.health is None` for unreadable health. Never treat unknown as zero. Preserve video-only editing and keep future telemetry private. No further detector changes, live collection or new match edit are authorised by this handoff.

## Working environment

- Commit each completed implementation or documentation update locally after the relevant checks. Keep commits focused and exclude unrelated work. Pushing requires a separate request.
- Windows PowerShell, repository root `C:\Users\Shajeed\Videos\League Vids`. Run `git status -sb` and inspect local changes before editing. The remote is [Shajeed695/League-Vids](https://github.com/Shajeed695/League-Vids), branch `main`. Check the current revision with `git log -1`.
- Use `.\.league-env\Scripts\python.exe` (Python 3.12), FFmpeg and FFprobe. The scripts use local models and a patch-specific item catalog under `Models`. A fresh clone will lack these, the environment and the media. Inspect what is present before running anything.
- Keep `Raw Footage`, `References`, `Sound effects`, `Edits`, `Models` and `.league-env` out of Git. Preserve originals. The only requested video deliverable is MP4. No Shotcut project. Never publish a video without a separate request.
- Only use added audio supplied by the creator for editing. Ignore generated assets in historical edit folders. Check for `Sound effects/shop.wav`. If absent, keep eligible icons silent and report the missing cue. Check which assets are actually available each session.

## Match numbers

Use one permanent number per recording. Match #1 is Ambessa. Use `Regression/Match #N/` for clips from one match and `Edits/League/Match #N/Match #N.mp4` for its edit. Use that same number for any other single-match folder. Encode the space and hash as %20%23 in Markdown links.

Keep `matches.sqlite3` in the project root even after deleting footage. This local index is created on first use. Back it up when moving computers. The launcher prints the assigned number. Ordinary OBS filenames get the next number, starting at 2. Identical file contents keep the same number across renames. Changed bytes count as a different recording. An explicit filename such as `Match #2.mp4` requests that number and conflicts are rejected. Register the recording before creating its clip folder. Existing numbered folders reserve their numbers.

## Workflow for a future edit

1. Identify the requested recording and inspect the tracks, HUD, first wave and end of gameplay. Both matches feature Ambessa. Match #1 has one mixed track. Match #2 uses track 1 combined, 2 microphone, 3 game and 4 reserved. Verify this before using the default speech track. Check each new file. The renderer defaults to the first audio stream. Use the optional stem mix only after verifying track assignments. It expects 16:9 at 60 fps.
2. Prefer the guide's **plan-only** command for the first pass. Even this writes analysis and rotates reviews. The drag-and-drop launcher runs through export. Outputs are under `Edits/League/Match #N/`. Use the root `Review.html` to find the active plan and previous successful review under `review-revisions/<id>/`. Legacy loose reports may be stale. Archive the first Match #3 proposal separately before corrections. Keep manual cut lists and any MP4 worth preserving outside rotation.
3. Check the calibration sheet and warnings in `Review.html` before trusting the plan. Confirm champion, R, summoner spells, patch, wave meeting and audio by inspection. Review `audit.json`, `calibration.json`, `Review.html`, `joins.json`, `decisions.json`, `Review.md`, `plan.json`, `speech.json`, `settings.json` and the source footage. Compare the skipped material with both sides of every join. Check every fight, including engagements with no kill or large health drop. Use the guidelines for opening protection, objectives, purchases and speech. Keep uncertain passages and give the creator both source and edit timestamps with context.
4. Preserve explicit edit choices and their reasons in decisions.json. Apply corrections using a separate CSV or an authorised change to the settings. CSV times are source seconds. A CSV bypasses automatic selection, including fight protection, but the renderer still decides transitions and pop-ups. Review those decisions before exporting. Check reset evidence and speech warnings in the report.
5. Read the relevant QC report and benchmarks.jsonl. [Verify the MP4](League%20Tools%20Guide.md#verifying-an-export) against its report and recheck after mastering. Check the rendered file's streams, timing and last frames. Use --mode review --joins for focused previews. Keep the final at full resolution. Release disposable caches after approval. Watch and listen all the way through for a final editorial review. Distinguish technical verification, sampled review and a full watch in the delivery message.

## Automation and remaining judgment

- The default rough target is 1,200 seconds. Old settings retain their targets. Check the actual duration and preserve full plays even when they run longer.
- Speech windows protect detected words and possible continuations. Review warnings at fixed limits and manual cuts. Listen for missed words, delayed reactions and incomplete thoughts. Never delete rambling on transcript evidence alone.
- Half-second pullbacks and focus effects alternate on inferred reset skips. Inspect the outgoing footage for false recalls and death-screen errors. Ordinary gaps use straight cuts. Compare pacing against the reference.
- Objective announcements protect nearby action. Review the omitted ranges for farming, last hits, threats and fights the HUD missed. Retain uncertain sequences.
- Check inventory changes separately. Verify actual spend, cooldowns, visible purchases, undos and game patch.

- Inspect `gameplay.json`, the events in `plan.json` and the pacing panel in Review.html. Confirm Flash slot, R behaviour and track assignments for each match. Look for missed activation countdowns and cuts through farm or level sounds. Never infer safety from an empty detector result. Pacing and gold checks need human review. Apply approved microphone choices through the existing mix settings only after listening to isolated stems.
- Keep timing and storage notes alongside benchmarks in the local match folder. Describe unavailable usage metrics honestly.

## Model allocation

Use these creator-approved defaults when the models and reasoning controls are available. The primary agent owns the plan, acceptance criteria and final review.

| Responsibility | Preferred model | Reasoning |
| --- | --- | --- |
| Planning, architecture, algorithm design and complex debugging | Primary agent (GPT-6.3 Astra) | High |
| Editorial judgement and computer vision strategy | Primary agent | Medium to high |
| Implementation from an agreed design | GPT-6.2 Sol | Medium |
| Routine fixes and refactoring | GPT-6.2 Sol | Low to medium |
| Independent tests and retests | Fresh GPT-6.1 Sol | Medium |
| Documentation, authorised Git operations and housekeeping | Primary agent | Low |
| Final quality review | Primary agent | As needed |

Keep routine documentation, Git and housekeeping work with the primary agent. Handle tiny code changes directly when delegation would cost more effort than it saves. For larger changes, give the implementer a focused brief with the relevant files, constraints and expected results. Bring difficult failures back to the primary agent for diagnosis. If a preferred model is unavailable, choose a suitable available model and preserve tester independence. The testing rules below apply regardless of who implements a change.

## Independent testing

- Before testing code or scripts, define pass criteria from the creator's intended outcome. Specify inputs, observable results, relevant tolerances and a counterexample. For example, a long travel skip must stay plain while an eligible death-screen skip gets a transition. Check the rendered effect when testing the renderer.
- Delegate each test round, including retests after fixes, to a fresh agent with no inherited conversation using the allocation above. Provide requirements, criteria, files, commands and constraints. Invite additional edge cases. Keep test outputs temporary and preserve existing edits.
- The tester runs checks independently and reports pass, fail or unverified for each criterion with evidence and reproduction steps. Report defects without changing the implementation or weakening criteria. A successful command alone cannot establish editorial correctness.
- The implementing agent reviews findings, fixes failures and requests fresh verification. Disclose unavailable independent testing, blocked checks and any remaining audiovisual review. Never count an unverified criterion as passed.
- After a failure, fix it and retest with a new agent using the same success criteria. If it fails again, try up to two more fix and retest rounds. Then isolate or disable the unreliable behaviour, continue other work and list each unresolved script, failed criterion and practical fallback in the final report. Preserve evidence for the next session.

## Regression examples and checks

- For video-only benchmarks use the [benchmark command](League%20Tools%20Guide.md#video-only-benchmark). Keep reports private. Distinguish cached plan replay, fresh indexed readings and labelled accuracy. Do not interpret the compact proxy as a continuous match.
- Reference file is `References/bausffs reference video.mp4`. See the timestamp table in the guidelines. Its facecam and branded opening are not required.
- Use [Match #1](Regression/Match%20%231/README.md) (eight excerpts) and [Match #2](Regression/Match%20%232/README.md) (14 excerpts) for independent checks. Keep Regression outside Git and preserve it during cleanup. Check each collection's SHA256SUMS before relying on it. The original Match #1 recording and edits are gone.
- The MP4s are continuous, unedited excerpts. Use the original source frame offsets in clips.json and the cached full-match JSON for planner tests. Match #2 also includes separate audio tracks and exact HUD and battlefield samples. Follow its README for timing and sync checks. Test fresh full-match extraction and complete renders on a full recording when needed.
- Check first wave at 03:40, Fiddlesticks around 05:30, the first reaction ending on “that was just ego” near 10:42 and the three retained sections of the Katarina and Baron play in 08-baron. See the collection README for other join checks.
- For future code changes, run `.\.league-env\Scripts\python.exe -m unittest discover -s LeagueTools` and check a plan against real footage. Tests include a temporary synthetic export. Run them only when testing is part of the task. Technical tests do not evaluate sentence meaning or taste.

### Confirmed edit timelines

Run `LeagueTools/regression.py` using the tools guide. Match #1 clips 01–08 in `LeagueTools/expectations.json` have creator-confirmed editorial decisions. Match #2 clips 01–13 are also confirmed. Omit all of 13 in the final edit because the allied tower push is routine and the mic fragments add no context. While dead, always keep ongoing teamfights through resolution and the final push through the game result. Keep its visible shop example for separate testing. Clip 14 tests the earlier fight. Follow the local README. Neither previous replay preview meets all revised requirements. For future edits, start zooming out before impact so both champions are fully visible at landing. Omit profanity from subtitles while keeping live audio intact. In 10 keep the turret announcement and exit before the Herald vote. In 11 use local 3–13 and 16.8–21.4. In 12 exit at 16.7 before the follow-up. Keep 07 continuous for rune commentary and 08 through both exclamations and the absurd damage reaction. Use the approved 09 preview 2 as the reference for moving from wave and tower micro-cuts to continuous enemy interaction and a reaction. Let the last auto register, cut on the start of the gold fade and trim the pause between Comet and the reaction. Protect both plates including the earlier payout at local 15.5. Keep both level sounds and breathing room in 04. Leave humming audible in 05 unless it conflicts with incoming audio from an L-cut or another necessary mix adjustment. Use 06 preview 2 as the farming example. Keep the first two kills together to preserve the start of Q2 and breathing room after the first kill. Keep the full Exhaust and Ignite reaction through local 00:24 even though ASR missed Ignite. In 03, cut after the recall cancellation groan. The 00:24 return is for the hidden Pickaxe test only. Resume later in a real edit.

**Match #1 notes.** Clip 07 starts on Tryndamere at local 00:04 for the joke. Clip 08 uses three sections as described below. The cached Match #1 rough replay misses the Hydra build explanation in 05 (770.96–776.42). It also misses part of Clip 07’s requested continuous range (923.817–941.183). Review omitted footage. Creator corrections supersede older fixture README notes. In 04 keep the repeated stun exclamations and ego remark only. In 05 hide the Hydra purchase with a recall transition, icon and cue. In 06 protect the quiet line through local 00:08 and cut the pause before “All right”. End after “misplayed”. Verify exact words by ear on the mixed track. Clip times are local to each excerpt. Clip 02 starts at 00:07 to retain the level-three prediction and payoff. Clip 03 keeps about one second of natural breathing room after “too expensive”, then cuts before “But” around local 00:31.60, superseding the older 381-second target. Verify by ear. Quiet speech can indicate rambling for this creator. Never classify or cut from volume alone. Detailed rambling detection is deferred. Inspect every review and manual entry. Have the creator confirm individual timing tolerances and any mic treatments before treating them as definitive.

Use source frame numbers linked to clips.json. Record acceptable timing ranges where several cuts could work. For example, the Match #2 push should preserve each last hit while shortening waits between attacks. Have a fresh tester compare the generated edit against those expectations and report discrepancies with source and edit timestamps. Historical rough and final CSVs include known mistakes, so never use them as the expected result without review.

## Editorial review notes

The [editing guidelines](League%20Editing%20Guidelines.md) contain the agreed priorities, examples, timing ranges and exceptions. Apply these manually where automation falls short. Keep historical edits intact. No automatic deletion of speech, farming or travel based on audit warnings.

### Checks for the next edit

- Measure two minutes from actual wave meeting even after an invade. Set wave_meet in source seconds when the observed meeting differs from game_zero + 60. The planner estimates nine seconds after the first post-wave reset plus ongoing speech. Check the actual reaction and unresolved action. With no detected reset the planner protects the whole game. Compare Match #2 01-early and 02-summoners and Match #1 03-first-reset. Only post-wave resets count. Trim death screens even during early protection.
- For Match #1 Clip 08, keep local 00:07–00:46 continuous through the Katarina kill, combo line and Q2. Jump to Q1 around 01:01.4 through the pit exit around 01:04.5. Jump to the full Baron death cue near 01:08 and hold through the recall remark and pause. Both joins stay plain. Preserve mixed audio. Review safe travel inside protected ranges. The earlier Match #2 plan had zero travel prompts. Check the separate audit for silent stretches. An airborne enemy at source 610 in 07-travel alone cannot establish involvement. At source 972 in 11-joke stay through safety, shorten the wait and return about one second before speech at 980.82. The plan retains through 984.36.
- Listen to 08-reaction (death 656, speech near 661.36) and 12-vayne (death around 1046, grouped speech near 1048.90). End at the first substantive thought. Use the verified mic for dispensable immediate follow-ups. A death transition now needs a detected respawn by the incoming frame. Verify internal cuts stay plain and only the actual return gets an effect.
- Compare 09-push with Baus 02:39, 06:12, 07:16 and 07:47 for first-attack entry. Check the rhythm at 02:30–02:38, 07:41–07:52, 08:40–08:45 and 10:59–11:09. Record examples of mixed actions such as tower into wave with edit timestamps for creator feedback. No fixed extra lead yet. Check 04-wave, 06-tower-wave and 10-level at source 403, 526.5 and 944. CS misses uncredited kills and the level 1–14 buffer cannot verify sound endings.
- Listen through Baron, Elder and Soul cues for either team. Protect regular dragon, tower, Herald, Grub and inhibitor cues when involved, watching the objective or commenting nearby. Search omitted sections too. Enter missed cues or extended audio tails in cue_ranges. Rerun and check all audit flags, especially after CSV overrides.
- Compare 03-shop and 13-visible-shop. Review hidden potion purchases, free trinket swaps, boots, equal spend and short gaps manually. Check patch, sales, undos and actual recipe spend. All positive gap lengths qualify. Check candidate icons suppressed below 98 incoming frames. Ignore extra potion stacks. Prioritise legendary, component or boots, trinket, then potion. Keep extra potion and trinket detection low priority and isolated from regular purchases. Flag genuine ties.
- The end estimate is 5.5 seconds after the last supported gameplay sample. Check the bottom HUD fallback warning, result, final reaction and privacy manually. Match #2 retained 0.83 seconds of black for a laugh.
