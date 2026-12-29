# League Vids handoff

## Start here

**Next editorial discussion** — Read [Open editing decisions](#open-editing-decisions) before revising the guidelines or planning Match #3. The creator broadly agrees with many suggestions but wants to discuss some in more detail. No individual proposal below has been confirmed by that general agreement.

Read [League Editing Guidelines.md](League%20Editing%20Guidelines.md) for creative decisions and [League Tools Guide.md](League%20Tools%20Guide.md) for the current commands. The guidelines describe the desired edit. The scripts automate part of that guidance. Follow the creator's latest instructions when the two differ.

For development tasks, read the [Development Roadmap](Development%20Roadmap.md) for priorities, status and validation plans, then [Design Decisions](Design%20Decisions.md) for the reasoning, proposed values and exceptions. Resume from these documents after compaction or in a fresh session. Check the latest creator instructions and repository state before acting.

**Current scope** — Phases 1 and 2 shipped in `ef5de11`. Phase 3A gameplay protection and Phase 3B pacing and audio assistance shipped in `bd0d046`. Match #1 and Match #2 have finished edits. Preserve both local regression collections. See the roadmap for validation status. Phase 3C precision farming and Phase 3D advanced interpretation remain deferred. No Match #3 edit is requested yet.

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

1. Identify the requested recording and inspect the tracks, HUD, first wave and end of gameplay. Both matches feature Ambessa. Match #1 has one mixed track. Match #2 uses track 1 combined, 2 microphone, 3 game and 4 reserved. Verify this before using the default speech track. Check each new file. The renderer defaults to the first audio stream. Use the optional stem mix only after verifying track assignments. It expects 16:9 at 60 fps.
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
- Use [Match #1](Regression/Match%20%231/README.md) (eight excerpts) and [Match #2](Regression/Match%20%232/README.md) (13 excerpts) for independent checks. Keep Regression outside Git and preserve it during cleanup. Check each collection's SHA256SUMS before relying on it. The original Match #1 recording and edits are gone.
- The MP4s are continuous, unedited excerpts. Use the original source frame offsets in clips.json and the cached full-match JSON for planner tests. Match #2 also includes separate audio tracks and exact HUD and battlefield samples. Follow its README for timing and sync checks. Test fresh full-match extraction and complete renders on a full recording when needed.
- Check first wave at 03:40, Fiddlesticks around 05:30, the delayed Zilean explanation at 10:40-10:53 and the uninterrupted bot bush through Katarina, Baron and recall at 22:20-23:38. See the collection README for other join checks.
- For future code changes, run `.\.league-env\Scripts\python.exe -m unittest discover -s LeagueTools` and check a plan against real footage. Tests include a temporary synthetic export. Run them only when testing is part of the task. Technical tests do not evaluate sentence meaning or taste.

### Proposed improvement — expected edit timelines

The READMEs describe what to check. A future improvement would give each excerpt a creator-reviewed timeline specifying which ranges to retain or remove, when to mute or bridge the mic, and which joins should use a transition or a straight cut. This proposal is pending approval.

Use source frame numbers linked to clips.json. Record acceptable timing ranges where several cuts could work. For example, the Match #2 push should preserve each last hit while shortening waits between attacks. Have a fresh tester compare the generated edit against those expectations and report discrepancies with source and edit timestamps. Historical rough and final CSVs include known mistakes, so never use them as the expected result without review.

## Open editing decisions

**Discussion notes only.** The creator asked to preserve the review for next time. Continue following the latest explicit instructions and [editing guidelines](League%20Editing%20Guidelines.md). The suggestions, timing ranges and priority order below are candidates for discussion. This handoff does not authorise changes to creative rules, scripts, regression expectations or past edits.

Start with the early-game cutoff, uninterrupted plays, death reactions and transitions. Then discuss farming rhythm, travel thresholds and the priority order. Use the concrete examples below so the creator can accept, amend or reject individual suggestions without repeating the previous conversation. Record which questions remain open. Times labelled **edit** refer to the old exported videos. **Source** times are seconds from the original recording. Reference times are player timestamps in the supplied Baus video.

### 1. When does early protection expire?

**Current rule.** Start when waves meet around 01:00 in game, or a few seconds before earlier action. Preserve positioning and calls that explain the action. Default to continuous early footage. Most early trims remove 1–2 seconds, with a few seconds at most. Avoid stacking trims. A cancelled recall does not count. Wait for the first completed recall or death, the associated reaction and any unresolved play.

**Conflict.** A death at 01:30 with the reaction over at 01:40 satisfies the reset rule while lane has barely begun. An invade at 00:10 starts the planner's protection clock early. In `planner.py`, the minimum is 120 seconds from the selected opening, which can include pre-lane footage. The tools guide describes two minutes of lane. The default reaction estimate is nine seconds after the first reset, extended through a current speech phrase. It can miss a later reaction. Without a detected reset the planner protects the whole game.

**Proposal to discuss.** Require both two minutes of actual laning (roughly 03:00 in game) and completion of the first reset and reaction, whichever finishes later. Decide whether a pre-lane death counts, whether the observed wave meeting overrides a different clock time, and how to handle an exceptionally late first reset. Check Match #2 `01-early` and `02-summoners` and Match #1 `03-first-reset`. Changing the minimum would need a planner change and an early-invade counterexample.

### 2. Which plays must remain uninterrupted?

**Conflict.** Keep all fights and connected plays continuously, yet routinely shorten silent walking. Example for discussion — a mid kill followed by eight silent seconds walking to an uncontested dragon. Should the relationship between the kill and objective be preserved while shortening the journey?

| Situation | Proposed treatment to discuss |
| --- | --- |
| Chase, escape, stalking, flank, bush setup or likely re-engage | Stay continuous while the outcome is uncertain. |
| Rotating into an ongoing fight | Keep the approach if arrival timing, a call or positioning explains the result. |
| Kill followed by safe travel to an uncontested objective | Show departure and arrival, shorten the empty middle. |
| Moving to Baron while opponents could contest | Keep the movement if the danger or race matters. |
| Returning from shop or rotating to a quiet lane | Cut the uneventful walk, arrive before setup. |

**Existing explicit exception.** Keep Match #1 source 1340–1418 uninterrupted from bot bush through Katarina chase, kill, Baron and recall. The old edit around 10:30 lost the kill. Preserve this specific example even if a more flexible rule is adopted elsewhere.

**When is a fight over?** Consider whether enemies have died, disengaged or lost the ability to threaten the player, whether pursuit and preparations to re-engage have stopped, whether another play is developing, and whether the viewer has seen the consequences. Avoid a fixed damage-free timeout. A camera pan, silence or disappearance of an enemy bar cannot settle this alone.

**Match #2 example.** Edit 11:15–11:29, source kill 972, `11-joke`. Stay through safety around edit 11:24, remove the idle wait, return about one second before the kill-steal joke, then make the larger recall cut. Speech starts around source 980.82. The rough plan retains through 984.36. The final editor still needs to shorten the safe gap.

### 3. What counts as participation or a meaningful interaction?

The creator wants every player fight, including mistakes and unsuccessful chases. Clarify where routine lane interaction becomes a fight. Discuss the following proposed distinctions before dropping borderline footage.

- Always retain all-ins, ganks, chases, escapes, failed engages, attempted kills and meaningful multi-hit trades, including plays with no kill or significant health drop.
- Keep significant damage even without retaliation and interesting dodges or outplays. Decide how to handle a single Ziggs Q, one auto then immediate retreat, a routine dodge, or a threatening cast that makes an enemy back away.
- For teammate combat elsewhere on screen, consider whether it explains the player's next decision, commentary or an unresolved fight after death. Match #2 `07-travel` has a real airborne enemy at source 610. Seeing a bar alone does not establish participation.
- R and Flash carry very high editorial importance. Preserve misses and failed attempts for review. Discuss when excess footage around an isolated cast can be trimmed in the final pass. The automatic windows (R 8 seconds before and 6 after, Flash 10 before and 8 after) can merge with nearby activity and retain long stretches.

### 4. Death reactions, breathing room and speech

**Conflict.** The creator wants the first substantive death reaction, normally followed by a cut. The speech guideline asks for roughly a second of natural sound and a complete thought. A follow-up sentence may begin immediately. Waiting for the next pause can inadvertently keep a long unwanted explanation.

- Match #2 edit 07:44, `08-reaction`, source death 656. Keep both “What?” beats and the remark about absurd damage. Leave before “I feel like…”. The first longer transcript segment begins near 661.36. Verify the real last word by ear.
- Match #2 edit 11:50, `12-vayne`, source death around 1046. “Really?” does not count as the reaction. Keep “Vayne is a hilarious champion man” and leave before the follow-up analysis. The transcript near 1048.90 groups words from both thoughts.
- **Proposed tie-break.** When the next sentence is dispensable and begins immediately, end the mic after the reaction, leave roughly 0.5–1 second of game sound, then transition. Discuss permission to mute the beginning of an outgoing follow-up. Existing permission explicitly covers unimportant fragments on entry. For mixed audio, choose a clean boundary by ear. Never mute the gameplay to remove speech.
- Preserve short pauses and trim most silence longer than about three seconds between death, exclamations and a reaction. Keep a major fight until its outcome is clear. Decide how much time to leave when there is no reaction and whether a delayed punchline or strategically important follow-up warrants an exception.
- The pacing script identifies candidate utterances using transcript length and timing. It cannot determine meaning. A one-word call could matter and a longer phrase could still be filler. Check the mic for missing words and hallucinated text. Match #1 source 640–656 shows why a pause after “but like…” can belong to a complete explanation.

**Proposed commentary priorities.** Preserve jokes, predictions, callbacks, genuine reactions and important explanations. Keep build reasoning, matchup discussion and strategic observations when informative or entertaining. Consider removing low-value repetition, filler, obvious observations or abandoned thoughts, even a grammatically complete sentence. Keep repetition that conveys deliberate humour or frustration. For uncertain passages, retain for review and provide the creator with source and edit timestamps, surrounding context and the proposed cut.

### 5. Transitions within a death screen

**Conflict.** A pause of more than three seconds between exclamations and the actual reaction can qualify as a death-screen skip. The renderer could add an effect there and another when gameplay resumes. Discuss whether the destination must show a genuine return to gameplay.

**Proposed distinction.** Use a straight cut between two points on the same death screen, for speech pauses, and for ordinary travel, farming and tower trims. Use a restrained transition for a confirmed death screen or completed recall leading back into gameplay. Keep uncertain resets plain. Compare the reference at 02:52.5, 06:09.5, 06:57.3 and 08:20.7. Purchases have separate eligibility.

**Implementation detail.** `planner.reset_skip` and `timeline.assemble` currently require a gap over three seconds and reset evidence. Incoming shots shorter than one second stay plain. A detected respawn can occur after the incoming shot starts. Recall evidence can precede the outgoing boundary by up to 12 seconds. If the proposal is approved, test the same death with one internal silence trim and a later return to play. Only the latter should get the half-second pullback or focus effect.

### 6. Uncontested farming, tower hits and commentary

**Definition to settle.** An opponent farming at the other end of lane may be visible without interacting. Consider allowing compression when the opponent has no meaningful influence on the player's immediate decisions. Keep zoning, threatening a trade, avoiding danger, baiting or setting up a gank. Stop micro-cuts as soon as pressure matters. Review this manually. Missing enemy detections cannot prove safety.

**Conflicting rhythms.** Older guidance suggests showing the start and end of a longer wave. Later feedback asks for each remaining killing attack after the burst. Match #2 edit 08:04, `09-push`, is the concrete example. Keep W and the rapid cannon autos together, jump to each remaining killing auto or ability, then show the first, second and last tower hits. Keep rapid hits together. Discuss when the broader start-and-end approach still applies to long pushes, camps or neutral objectives.

**Speech conflict.** A ten-second explanation may run over farming that would otherwise take four seconds. Proposed order — preserve important commentary, bridge the isolated mic over a natural picture change if possible, use micro-cuts in the available gaps, and keep the farming continuous if shortening it would damage the explanation. Check for overlapping or repeated speech and keep game audio with the picture.

**Trial timings only.** Compare at normal speed with Baus reference 02:30–02:38, 07:41–07:52, 08:40–08:45 and 10:59–11:09. Validate the rhythm before adopting any numbers or using them as Phase 3C acceptance criteria.

| Moment | Proposed starting range |
| --- | --- |
| Before first wave damage | 0.5–1.0 seconds |
| Before an individual killing attack | 0.2–0.4 seconds, including enough wind-up to read the attack |
| After an individual last hit | 0.15–0.3 seconds |
| Consecutive attacks to keep together | About 0.75 seconds apart or closer |
| Fast clear to leave continuous | About three seconds or less |
| After the final minion | 0.75–1.25 seconds, allowing important sound to finish |
| Before tower contact | 0.3–0.5 seconds |
| After tower destruction | 1–2 seconds |

**Known limits.** Match #2 edit 05:24 and 06:30 left minions alive (source 403 and 526.5). At edit 11:03, source 944, the cut interrupted a level-up sound. See `04-wave`, `06-tower-wave` and `10-level`. CS gains miss uncredited kills and cannot prove wave completion. The level detector covers levels 1–14 and buffers a HUD change without measuring the actual sound ending. Listen and check the final minion visually.

### 7. Silent walking thresholds

Discuss the minimum useful time saving for a safe, silent trip after early protection. Proposed ranges refer to the length of the uneventful stretch, including the parts that might be kept for orientation.

| Duration | Proposed default |
| --- | --- |
| Under 2 seconds | Keep |
| 2 to under 4 seconds | Editor discretion |
| 4 to 8 seconds | Usually shorten |
| Over 8 seconds | Almost always shorten |

Show enough departure and arrival to explain the destination. Apply the safety and connection checks above first. The Match #2 Phase 3 plan produced **zero travel prompts** because protected ranges filled the budget. Review silent walking inside long retained sequences manually. Discuss whether future automation should flag protected stretches for inspection while preserving their rough-cut coverage.

### 8. Purchase pop-up edge cases

**Established rules.** Compare the last retained inventory with the first after a major cut and inspect the omitted shop visit. Suppress purchases already shown during a reaction, undos, slot moves and cooldown artefacts. A second hidden purchase can still qualify. Show one hidden completed legendary ahead of components. Otherwise compare actual spend during this visit after crediting owned parts. Keep the approved slide, icon and supplied shop cue. See Match #2 `03-shop` and `13-visible-shop`.

| Unresolved case | Proposed treatment |
| --- | --- |
| Two completed legendaries | Higher actual spend this visit |
| Components with equal spend | More significant build component. Ask how to break a genuine tie. |
| Boots plus a component | Compare actual spend |
| Boots alone | Show boots |
| Only control wards or potions | No pop-up |
| Free trinket swap | No pop-up |
| Hidden significant purchase in a short gap | Consider showing it. Define significant and settle the minimum gap. |

The current scripts only check gaps longer than three seconds. The legendary heuristic uses a non-boot item costing at least 2,000 with no further upgrade. Verify patch, recipe, visible purchases, sales and refunds manually. Gold checks compare net change with one selected recipe, so other purchases or income can explain a discrepancy.

### 9. Ending the episode

The opening is specified more precisely than the ending. Discuss keeping the decisive fight, Nexus result and immediate reaction, with entertaining or informative client commentary when useful. Proposed defaults would remove routine results screens and navigation, keep black frames only for an important final reaction, and omit an outro or end card unless supplied or requested. Clarify whether available artwork alone authorises its use. Match #2 kept 0.83 seconds of black for a laugh. The automatic end estimate is 5.5 seconds beyond the last readable KDA. Check the real reaction, desktop and private information manually.

### 10. Proposed priority order and handoff after discussion

**Candidate tie-break order, highest first.** Discuss exceptions, especially the first death during early protection, uninterrupted objective sequences, immediate follow-up speech and a meaningful explanation over a slow wave.

1. Explicit creator instructions for the particular video.
2. Fights, meaningful gameplay, setup and outcomes.
3. Important commentary, humour and reactions.
4. Early-game protection.
5. Wave completion, objective outcomes and important game sounds.
6. Natural speech and audiovisual continuity.
7. Removal of unnecessary death screens, walking and downtime.
8. Farming and tower micro-cuts.
9. Transitions, purchase pop-ups and presentation.
10. Approximate duration targets.

**Proposed distinction between stages.** The rough cut should err toward retaining potential substance even above the soft 20-minute target. The final pass should aim for roughly 15 minutes and could shorten redundant time within protected sequences where the agreed rules allow. A protected window alone cannot settle whether every second belongs in the final edit. Keep explicit continuous examples intact.

Once decisions are agreed, consolidate approved creative rules in [League Editing Guidelines.md](League%20Editing%20Guidelines.md). Cross-reference them from the other documents. Keep automation behaviour and limitations in [League Tools Guide.md](League%20Tools%20Guide.md), rationale and superseded choices in [Design Decisions.md](Design%20Decisions.md), and implementation status and validation in [Development Roadmap.md](Development%20Roadmap.md). Use approved examples for the proposed regression timelines above. Keep unresolved proposals distinct from test requirements.
