# Design decisions

## Pacing across different actions

The creator approved Match #2 clip 09 preview 2. Waiting for the full plate gold fade interrupted the rhythm between tower hits. The start of the fade leaves the reward readable while keeping the sequence moving. Enemy pressure ends the micro-cuts. After danger passes, a straight cut can connect the outcome to a delayed reaction. See the editing guide for the full example.

This log records project-wide reasoning and open questions. See the [roadmap](Development%20Roadmap.md) for status and validation. Save individual match choices in the local `decisions.json`. When a decision changes, record what replaced it and why.

## 1. Preserve substance when evidence is incomplete

**Established editing preference.** Keep the setup, commitment, consequence and reaction of every player fight, including misses and failed escapes. Allow roughly 20 minutes for a rough cut and aim for about 15 minutes after review. A connected play may run past the budget. Protect early lane, complete thoughts and meaningful gameplay as specified in the [editing guidelines](League%20Editing%20Guidelines.md).

**Phase 3 policy.** When unsure, keep more and flag the passage. An extra minute in a rough cut is easier to review than a missing fight is to discover. Preserve the distinction between three questions.

1. Did the event happen? For example, was R cast or temporarily disabled?
2. How much does the event matter to the edit? A missed ultimate can still be entertaining.
3. What footage belongs with it? An isolated cast and the start of a long chase need different boundaries.

## 2. Give ultimate casts very high editorial importance

**Creator preference.** Give the R slot very high weighting. For most champions it signals action with an enemy. Even outside combat, an ultimate can make a fast wave clear, escape, objective steal or questionable play worth showing.

**Current default.** Give a confirmed conventional R cast **95/100**, equal to Flash. Either event alone can protect the surrounding footage, even at full health with no KDA change, visible enemy or other combat signal. A missed cast still counts. These numbers rank editorial importance. No rule for adding scores or applying a global cut threshold has been agreed.

| Event | Proposed importance out of 100 |
| --- | ---: |
| Player kill | 100 |
| Player death | 100 |
| Ultimate activation (R) | **95** |
| Flash activation | **95** |
| Assist | 90 |
| Major objective secured | 90 |
| Other summoner spell activation | 80 |
| Significant health loss | 80 |
| Enemy champion nearby | 55 |
| Multiple basic abilities in quick succession | 50 |
| Individual Q, W or E activation | 15 |
| CS increase | 10 |

### Initial protection windows

Times are seconds on either side of the activation in the source. Use these as initial coverage for isolated events. Extend earlier for setup and later for a connected outcome, speech or reaction. Clamp to available footage. Never shorten a longer protected sequence to fit these windows.

| Activation | Before | After |
| --- | ---: | ---: |
| R | 8 | 6 |
| Flash | 10 | 8 |
| Ignite | 8 | 10 |
| Ghost | 8 | 15 |
| Teleport | 5 | 12 |
| Cleanse | 8 | 8 |

Only R and Flash use the named windows today. The other named rows are proposals. Both summoner slots are tracked, with a generic eight-second lead and six-second tail for the non-Flash slot. A full-health Flash away from a gank is a key test because health and KDA can stay unchanged.

| R use | Footage to retain |
| --- | --- |
| Isolated cast | Initial eight-second lead-in and six-second follow-through. |
| Fight or re-engagement | Entire connected fight, including the approach and reaction. |
| Fast wave clear | Full clear, including the first attack and last minions. |
| Escape | Threat, commitment, escape and reaction. |
| Miss | Attempt and reaction, even without a hit or kill. |
| Objective steal or attempt | Setup, attempt, objective result and consequences. |

### Confirm a cast before protecting it

Check previous availability, the start of a cooldown countdown and a sustained icon change. Look for corroborating activity when the HUD is ambiguous. A single dim frame is insufficient. Death, insufficient mana, crowd control, an overlay or a temporary disable can make the icon unavailable. Treat uncertain activations as review candidates. Avoid counting every frame of a single countdown as another cast. Apply the same reasoning to Flash.

**Champion exceptions.** Set routine_r to true to treat a frequent R like a supporting basic ability with priority 15. This is a manual per-recording choice. The following champions are examples to review. No champion is automatically identified.

| Champion | Treatment to evaluate |
| --- | --- |
| Ambessa, Zeri | Keep conventional R weighting. Ambessa also dashes and uses basic abilities while farming. |
| Jayce, Nidalee, Elise | Form switches are frequent. Require more context before protecting every switch. |
| Udyr | Treat R as a stance and consider other combat evidence. |
| Karma | Empowerment can occur frequently. Check the ensuing ability and context. |
| Kassadin | Distinguish routine movement from engagement or escape. |
| Kog’Maw | Group repeated poke casts and look for connected action. |

The limited manual override is separate from the broader champion-specific interpretation deferred to Phase 3D.

## 3. Combine evidence before classifying gameplay

**Proposed behaviour.** Record the evidence, confidence, timestamps and recommended action alongside existing review information. Keep classification explainable. In particular, a high-weight R can warrant retention even if the clip cannot be classified as combat.

| Classification | Example evidence | Initial response |
| --- | --- | --- |
| Confirmed combat | KDA change, damage and enemy presence | Protect the play. |
| Probable combat | Flash, abilities and an enemy nearby | Protect the play. |
| Possible combat | Enemy presence and sudden movement | Flag for review and preserve if uncertain. |
| Confirmed objective | Tower destruction announcement and matching gold change | Protect the outcome and inspect the lead-in. |
| Probable farming | Repeated CS gains and ability use | Suggest boundaries for review only. |
| Probable downtime | Travel with reliable HUD coverage and no significant activity | Eligible for ordinary trimming after protection checks. |
| Uncertain | Missing, obscured or conflicting evidence | Retain for review. |

### Detector limits and counterexamples

- **CS.** Track increases in the counter. A change from 72 to 73, 75 and 78 over a few seconds suggests active farming. A later plateau suggests a possible endpoint. CS alone cannot distinguish lane minions from camps, reveal missed last hits or prove a wave is finished.
- **Gold.** Track current spendable gold. Cross-check farm, tower plates, objective rewards, kills, assists, purchases and recalls without purchases. Passive income, simultaneous purchases, sales and refunds complicate attribution.
- **Inventory.** Compare stable readings and exact visible frames with recipe costs after crediting owned parts. Cross-check actual gold changes. Hidden completed legendaries take priority over components. Otherwise show the component with the highest actual spend this visit. Follow the [purchase examples](League%20Editing%20Guidelines.md#purchase-pop-ups-after-major-cuts). Ignore slot changes, cooldown masks and undos. A purchase already shown gets neither icon nor sound. A second hidden purchase can still qualify.
- **Kill feed.** Detect changes and multikills, including a teammate finishing a nearby fight or action continuing after the player dies. Cross-check KDA, local threats, damage and objective timing. A distant kill alone should not protect a long unrelated stretch. Identifying everyone involved is harder than detecting a change.
- **Enemy health bars.** Use colour, shape, size and associated HUD features to distinguish visible enemy champions from other units. Look for trades, chases, dives, ganks, teamfights and pressure during pushes. Absence of a detected bar cannot prove safety. Skins, effects, camera position and occlusion can hide threats.
- **Basic abilities.** Track Q, W and E activation separately. A rapid combination is more interesting than one basic cast. Movement, dashing and farming can also trigger these signals. Use them to support other evidence.
- **Towers.** Track health changes, first hits and final hits. Confirm likely destruction with other evidence. A camera pan can make the bar disappear while the tower survives.

## 4. Protect connected sequences

**Connected play goals.** Link overlapping activity when there is evidence of a common play. Keep quiet intervals during setup, pursuit and spectating when the outcome is unresolved. Err toward a longer rough cut if linkage is unclear, and flag weak links so unrelated events do not turn into long chains.

- Match #1 Clip 08 supersedes the earlier uninterrupted Baron example. Protect the whole sequence in the rough pass. In the final keep the setup through the Katarina kill and combo together, shorten the approach to Baron and remove the wait after leaving the pit. Preserve the full death cue, announcement and recall remark.
- Farming → enemy gank → escape → reaction.
- Recall → purchase → Teleport → fight.
- Teamfight → death → spectating → reaction.
- Kill → wave clear → tower destruction → recall.
- Engagement → disengagement → re-engagement.

Protection and transition choice remain independent. A death or recall does not itself require a visual transition. Apply the established transition rules only if the edit actually skips qualifying reset time.

## 5. Suggest farming trims without applying them

**Original Phase 3C proposal, superseded by sections 8–10 for timing.** Combine CS, gold, ability use, health, enemy presence, nearby towers and commentary. Review candidate trims only after early-lane protection ends. Give short clears continuous coverage. The proposed **three-second** fast-clear threshold is a trial value for the creator’s “couple of seconds” preference.

For a longer quiet push, show the approach, first hits, last minions, move onto tower, first tower hits and result. If the tower survives, keep the player's final hit and departure. Use the same rhythm for camps and neutral objectives. Suggest straight cuts in repetitive middles only.

| Example game time | Suggested treatment |
| --- | --- |
| 12:00–12:02 | Keep the approach and first minions. |
| 12:06 | Review the repetitive middle of the clear. |
| 12:10–12:12 | Keep the last minion and first tower hit. |
| 12:20 | Review repetitive tower attacks. |
| 12:28–12:30 | Keep destruction and departure. |

Retain the continuous sequence when enemies intervene, the player takes damage, pressure affects a decision, meaningful commentary needs the time, a fight leads into the objective, or a wave leads into combat. A confirmed conventional ultimate used to clear a wave also protects that clear. When uncertain, preserve the footage and show the reviewer the surrounding context.

## 6. Implementation decisions after Match #2

The revised phase order prioritises preserving complete actions and finding silence before attempting individual attack cuts. The table above ranks editorial importance. The planner uses event-specific protection windows, not a sum of scores. Conventional R and configured Flash have priority 95. Other summoners get eight seconds before and six after. An observed enemy bar plus a nearby basic cast can protect a trade for seven seconds before and five after. Merge overlapping activity with gaps up to eight seconds. Feed events alone do not establish involvement. A nearby enemy or personal takedown can support extending protection after death.

Use stable changes in the existing two-sample-per-second HUD. The small digit masks in digits.json were calibrated from the creator's Match #2 HUD. Missing or ambiguous readings are unknown. Gold changes are advisory because net spend can include income, refunds or several purchases. The inventory and visibility rules still decide the icon.

CS can lag a kill, and missed last hits grant no CS. Expand only around existing automatic boundaries. Let a reviewer mark a wave end explicitly. Level changes give a conservative sound buffer. Neither detector establishes the exact end of a sound or wave.

A delayed first line beginning more than three and less than 24 seconds after a kill or assist gets a second of lead and tail in the automatic plan. The Match #2 kill-steal joke otherwise fell just beyond the protected fight. Keep this separate from the review suggestions so switching off prompts cannot lose the line.

Silence alone cannot establish travel, safety, humour or a finished reaction. Keep pacing prompts separate from selection. Require quiet mic samples and exclude protected ranges for travel. Use a separate explicit stem confirmation before proposing edit parameters. A reviewer must listen for transcription mistakes, incoming overlap, a trailing syllable and the next sentence.

## 7. Remaining questions

Validate different champions, HUD scales, spell haste, colour settings and late-game level displays. Measure missed fights and false positives on more recordings before tightening cuts. Keep tower hit timing, automatic judgement of uncontested farm, champion recognition and advanced fight interpretation deferred.

## 8. Editorial decisions after Match #2

The creator accepted the editorial review with revisions recorded in the [guidelines](League%20Editing%20Guidelines.md). The earlier 0.5–1 second wave lead gave routine approaches too much time. Start on the attack. A change of activity may need more context, pending review of the next edit. A hidden trinket swap or potion-only purchase communicates an inventory change even without major spending. Both qualify, while control wards alone remain excluded.

The full Baron sound conveys a match-wide result regardless of camera or team. For dragon and tower cues, participation, camera coverage or a nearby remark connects the result to the episode. Check the real audio tail. The follow-up extends mandatory protection to Elder and Soul and conditional protection to Herald, Grubs and inhibitors. The guidelines govern the full list.

## 9. Purchase fallback cost and safety

The creator values existing purchase accuracy above potion and trinket automation. Reuse six-slot readings for newly visible potions. Evaluate trinkets separately at likely shop joins. The creator deferred increases in existing potion stacks. No quantity OCR. Require evidence of a genuine hidden change. Skip uncertain extras and flag them for review. Compare regular icon identity, timing, sound and suppression with the baseline on unchanged eligible cuts. Test cooldowns, refills, visible purchases and mixed visits. The trinket comparison uses a separate sample vector from the same twice-per-second HUD pass. A visible change needs three votes per side and matching exact frames. A receiving shot shorter than 98 frames cannot finish the 1.62-second animation, so suppress the pair and flag the candidate.

## 10. Separating planning, audit and editorial judgement

An early invade can move the opening without moving the start of lane. Count the two-minute minimum and first reset from wave meeting. Keep ambiguous early reactions for review. Silent and exclamation-only deaths have advisory exit times even during early protection. A return to the same death screen stays plain. Requiring a detected respawn by the incoming frame favours a missed effect over an inappropriate transition.

The audit rechecks selected frames, including CSV plans that bypass automatic protection. It flags silent sections inside protected footage separately from proposed travel cuts. A confirmed objective sound may exceed the estimated banner window. Preserve the source interval with cue_ranges and inspect overrides. Keep uncertain remote cues in the rough cut. Sound recognition from the waveform and automatic camera interpretation remain open research.

CS and announcements are anchors for human review. Grouping reduces searching without authorising cuts between observations. The comparison tool converts draft seconds to source frames and reports local offsets. A missing required range is actionable even if the export passes technical QC. A complete range still needs listening for speech and effects. Use the approved editorial rules to assess examples, never the flawed historical cut itself.

## 11. Public regression checks

Keep the confirmed rules in expectations.json and maintain a separate synthetic candidate in test_public.py. Generating the candidate from those same rules would let a mistaken timing change update both sides of the test. Broad dummy clip bounds avoid copying private manifests. Only the checksum-verified local run validates real offsets.

The public suite uses synthetic frames and inventory observations. It can run without speech models, OCR weights or recorded samples. Keep the visible purchase check separate from the final omission of clip 13. A one-frame reaction loss, an unwanted effect or a duplicate icon should trigger review even when the MP4 itself is valid.

Ignore private outputs locally and check the Git index before pushing. Adding a public document or data file requires reviewing its contents and updating the allowed paths in check_public.py. The workflow reports the number of unexpected paths without echoing private filenames. It uploads no test artefacts. Path checks cannot detect sensitive content pasted into an allowed file.

## 12. Regression reporting

An expected hidden purchase needs evidence of both the join and the item. Previously the checker only reported matches it found, so a missing join looked like a clean comparison. Report one outcome per purchase rule. For a visible purchase, omitting the entire shop window cannot demonstrate that the renderer suppressed a duplicate icon. Keep this separate from the final omission of clip 13.

Convert times to source frames before applying tolerances. Preserve normal report generation for historical plans with known discrepancies. Use optional strict exit codes when a caller needs automated failure detection. Manual rows remain outstanding editorial work even when the process exits successfully.

## 13. Game data and visual evidence

**Original proposal.** See [the Phase B decisions](#22-phase-b-recorder-and-registration) for the agreed collection scope and registration review. The existing editor uses a saved video and Riot's patch-specific Data Dragon item catalogue. The [Live Client Data API](https://developer.riotgames.com/docs/lol#game-client-api_live-client-data-api) could supply independent observations during future matches. No recorder is required for the existing workflow.

If approved, trial a read-only local recorder alongside OBS. Save a private JSONL file linked to the recording, retaining only required fields. Exclude player identifiers, raw responses and logs from Git and CI. Record game time, local monotonic capture time, event IDs where available and gaps in collection. Estimate the mapping to video time from multiple shared landmarks near the start, middle and end. Measure offset, drift and uncertainty before converting observations to source frames. Mark unreliable intervals and fall back to the video.

The first trial should compare observations without altering the plan. A score increase can narrow the search for a last hit. It cannot establish when the attack began or when the gold faded. Inventory snapshots can support item identification but may miss an undo between samples. Check the actual outgoing and incoming frames for visibility. Preserve visual checks for camera context, close escapes and ability timing, and listen for reactions and cue endings. Never treat absent events as permission to cut.

Use game data to cross-check video-only detection where the fields are reliable. Evaluate a combined detector against independent labels to avoid counting its own inputs as proof. See the [validation plan](Development%20Roadmap.md#validation-across-matches).

## 14. Settings, data models and timeline ownership

**Proposed boundaries.** Separate measurable editorial preferences, detector thresholds and HUD geometry. Keep situational judgement in the guidelines. Document units, allowed ranges, defaults, evidence for each threshold and how a match override takes precedence. Start with the existing 16:9 layout. Test scaling and anchor alignment before introducing more profiles. When alignment is uncertain, show the affected regions for review and preserve ambiguous footage.

Introduce typed records incrementally for observations, events, speech, shots, purchases and settings. Validate JSON at boundaries and add static checks as modules become typed. Preserve existing settings, CSV precedence and decision history. Test old files and malformed inputs before changing formats.

Today the pipeline assembles shots and writes a report. A CSV override can cause transitions and purchases to be recalculated. A future versioned render plan could preserve source identity, frame rate, frame ranges, stable shot IDs, effects, replays, captions, audio changes and approval state. Link each retained shot and omitted gap to supporting evidence, uncertainty and manual reasons. Keep a generated suggestion distinct from a creator-approved decision.

Before adopting the format, reload a saved plan without running detection. Compare frame boundaries, joins, purchases, audio timing and rendered samples with the original. Change one effect and verify unrelated shots stay unchanged. Reject incompatible source files and unsupported schema versions clearly.

## 15. Learning from reviews

**Proposed workflow.** Keep routine calculations in tested scripts. Direct Codex review towards conflicting evidence, jokes, ambiguous fights and creative choices. Compare review effort and missed issues before reducing any inspection. Preserve the full final watch and listen.

Record recurring feedback locally with match, clip, source and edit times, issue, requested change, context and approval. Promote a general rule only after creator confirmation. Use approved Match #2 previews 06 and 09 as the first pacing examples. Measure attack-to-entry timing, kill-to-exit holds, plate payouts, fight buildup, reaction pauses and travel separately. A whole-video average hides the difference between fast farming cuts and continuous fights.

Compare additional supplied references only where a decision remains unclear. Validate selective replay and subtitle work against clip 14, including both champions at landing and uninterrupted live audio. Extend audio checks for silent or duplicated stems, clipping, level changes and sync. Keep the combined, mic and game tracks. A dedicated Discord track is useful if voice chat is recorded.

## 16. Technology choices to revisit only with evidence

| Choice | Recommendation and reason to reconsider |
| --- | --- |
| Python | Retain 3.12. The cancelled 3.15 trial could not resolve ONNX Runtime for Faster-Whisper and the scikit-image build for EasyOCR failed. Recheck compatibility in mid-2027 and aim to migrate before mid-2028 if the full stack passes. These are proposed review dates. |
| OCR | Keep EasyOCR and specialised templates. Benchmark PaddleOCR on identical labelled HUD crops only if OCR remains a bottleneck. Compare exact readings, false detections, misses, runtime, memory and installation cost. |
| Rendering | Retain Python and FFmpeg. Reconsider Remotion only if complex recurring graphics justify a second runtime. Avoid automatic effects based solely on kill count. |
| Project layout | Retain permanent match folders, existing scripts and the HTML review workflow. Defer a folder rewrite, graphical preset editor and multiple styles until a concrete workflow needs them. |
| Custom training and autonomy | Collect diverse labelled failures before considering a custom model. Keep human review of creative decisions and separate authorisation for publishing. |

## 17. HUD and telemetry audit

**Evidence at `f4bb669`.** The audit inspected the implementation and cached observations after verifying all 15 Match #1 and 38 Match #2 checksum entries. Both recordings feature Ambessa. There was no fresh extraction, full audiovisual review, test of an alternative layout or live API session. The measurements below describe reading availability. Accuracy requires independent labels.

| Cached observation | Match #1 | Match #2 |
| --- | ---: | ---: |
| KDA layout recognised / total half-second samples | 3,453 / 3,794 | 3,321 / 3,337 |
| First to last recognised sample, source seconds | 160.5–1,886.5 | 0–1,660 |
| Internal gaps in layout recognition | 0 | 0 |
| Clock observations agreeing on game-zero offset | 14 at +160 s | 13 at −30 s |

Among Match #2's 3,321 samples with a readable KDA layout, CS and level each returned 3,321 readings, gold returned 3,315 and 3,309 samples contained at least one recognised item. A nonempty inventory does not establish that every slot was identified correctly. The negative clock offset illustrates why the recording and game cannot be assumed to start together.

### Geometry and detection risks

| Location | Current behaviour | Consequence and recommendation |
| --- | --- | --- |
| `analyze.py`, `hud.py`, `timeline.py` | Accept 16:9 at nominal 60 fps. Normalise HUD input to 1920 × 1080. At 2 Hz stack three 640-pixel-wide crops into 640 × 444. Battlefield and overview proxies use 960 × 540 and 320 × 180. | Resolution normalisation already exists. HUD scale, placement and occlusion can still move individual elements outside their regions. Start with one validated profile and labelled regions before automatic positioning. |
| `hud.measure`, `timeline.exact_slots`, `items.inventories` | Proxy inventory starts at (441, 235). The lower crop starts at (640, 780) and follows 32 stacked rows. Normalised inventory origin is therefore (1081, 983), size 136 × 65. | Both definitions currently agree. Derive them from one rectangle to avoid future drift. Preserve exact outgoing and incoming frame checks. |
| `hud.measure`, `gameplay.casts`, `gameplay.interpret`, `planner.detect`, `timeline.main` | KDA visibility gates banner candidates, casts, CS and level changes, health events and trade evidence. Below 35% visibility the plan is rejected. The last valid sample informs the end estimate. | Obscuring the scoreboard can silence otherwise readable regions. Validate regions independently while retaining a gameplay-state check for menus and loading screens. |
| `hud.health`, `planner.detect` | An unreadable green strip can return zero. Match #2 at 220.5, 221 and 221.5 seconds reads 52%, 0%, 54%. The isolated zero did not trigger a death. | Inspect the frame before assigning a cause. In a later change distinguish unknown health from a confirmed empty bar and test both death and respawn logic. |
| `planner.detect` | Match #2 at 195 seconds records one assist event for a KDA change from 1/1/0 to 1/1/2. | Preserve the counter delta in future observations. Individual event times cannot be recovered from that change alone. |

Representative defaults to preserve include KDA brightness above 142, one second of stability, an objective candidate above 550 qualifying pixels with four-second separation, regular item similarity of at least 0.64, trinket similarity of at least 0.60 with a 0.15 margin and a damage threshold of 11 percentage points. Keep visual thresholds, temporal confirmation and editorial protection windows separate. Do not claim the defaults are optimal across layouts.

### Telemetry feasibility and precision

The [Riot Live Client Data API](https://developer.riotgames.com/docs/lol#game-client-api_live-client-data-api) documents game time, event IDs and timestamps, scores, health, gold, death and respawn state, items, champion and summoner identities and ability levels. Verify actual payloads, event coverage and latency in a future trial. Ability identity does not establish a cast or cooldown history. Verify objective types, steals and multikills before relying on them. Retain visual checks for casts, recalls, camera context and purchase visibility, and audio review for cue endings.

Start with video-only and observational comparison modes. A possible trial samples changing state at 2–4 Hz, polls the event list at 1–2 Hz and records stable configuration on change. Measure overhead and deduplicate events. Check timing on independent landmarks and split the mapping across pauses or reconnects. Suggested initial error tolerances are ±2 seconds for review searches, ±1 second for general protection, ±0.5 seconds for death or shop checks and ±0.25 seconds for farming investigation. These are proposals, not measured performance or approved cut tolerances.

At 60 fps the existing 2 Hz proxies sample every 30 frames. For future Phase 3C review, use CS and gold as search anchors, inspect candidate windows around 15 fps, then check attack starts, impacts and gold fades at source frame rate. Avoid full-match 60 fps analysis unless benchmarks justify it. Keep uncertain evidence visible for review and never infer safe cuts from missing data.

## 18. Shared HUD profile and detector defaults

The creator approved the first Phase A refactor with unchanged behaviour. The defaults below reproduce the video-only pipeline at `d7c3411`. They have no new accuracy claims. The sole supported layout remains standard 16:9 at 60 fps with 2 Hz analysis. There are no per-match geometry or threshold overrides. Existing match choices such as game zero, Flash slot, routine R and patch retain their precedence.

[HudProfile](LeagueTools/hud_geometry.py) uses integer pixel rectangles with the right and bottom edges excluded. Its three stack crops must fit the normalised frame, have even coordinates and dimensions for chroma alignment, share a width and avoid overlap. A detector region must fit within one crop. The inventory is defined once in normalised source pixels. The proxy translation accounts for all preceding stack rows. Calibration draws through the last included pixel on a copy. Exact checks still resize the source with OpenCV and the proxy still uses FFmpeg. Those resamplers need not produce identical colours.

| Input and location | Inherited evidence rule | Failure case and downstream handling |
| --- | --- | --- |
| 640 × 444 stack, scoreboard and clock | Grayscale above 142 separates KDA glyphs. A difference above 22 starts a new candidate. Wait at least one second for stability. Clock OCR enlarges 84 × 30 by 4 from 210 s every 120 s. | A hidden scoreboard still gates other events and visibility below 35% stops planning. Unclear clock consensus requires manual game zero. |
| Health and recall strips in the lower HUD | Count green or teal rows per column, bridge health gaps up to 20 px and fit 8 s or 4 s recall channels. Damage needs a drop of at least 0.11 over four prior samples. | An obscured bar can still read zero. Six empty samples can indicate death. Review reset transitions and ambiguous drops. |
| Announcement band | More than 550 gold pixels with at least four seconds between candidates limits repeat OCR. | Missed or truncated announcements need manual cue ranges. |
| Stacked CS, gold, level and six spell regions | Compare digit masks against the existing template bank. A ready icon and a decreasing countdown distinguish activation from a static cost. | Ambiguous digits remain missing. Review missed casts, levels above 14 and any spend discrepancy. |
| 136 × 65 inventory, local item and trinket tiles | Texture screens empty tiles. Regular similarity must reach 0.64. Trinkets require 0.60 and a margin of 0.15. Check the retained frames around a gap. | Cooldowns can obscure icons. Retain history checks and review purchases, swaps and undos before export. |
| 960 × 540 field and 320 × 180 overview | Red bars need dark rails and badge evidence. Feed changes compare portrait samples. The overview supplies motion, saturation and scene candidates. | Distant action or camera changes can mislead. Inspect the source before deciding a cut. |

[Detector settings](LeagueTools/detectors.py) group the remaining channel, pixel, sample and time thresholds by reader. Colour channels are 8-bit, differences use signed arithmetic where required, and health and channel fill use fractions from zero to one. Editorial weights, protection windows and icon display durations stay with the planner and renderer. The preparation cache uses the generated graph. Analysis keys include the profile, transform implementation and relevant settings. This conservatively rebuilds some unaffected readings on geometry changes. Temporal event confirmation and planning run again on each invocation.

## 19. Independent HUD region validity

The creator approved preserving full-HUD behaviour while removing the dependency on a readable scoreboard. The two-anchor rule is an engineering default. Starting at the existing three-second lead before game zero, a readable KDA layout still qualifies immediately. Only when that layout is missing, check the lower HUD for positive health, a positive recognised level and readable gold, including zero. Two agreeing signals reduce the risk from an isolated green strip or stray digit on a menu. Gold and health can cover levels above the template bank. Gold and level can remain readable while dead. With only one signal, the sample cannot establish gameplay.

The first three fields of `samples.json` remain health, recall fill and actual KDA layout visibility. Only successful fallbacks append a fourth field with boolean `health`, `level` and `gold` evidence. Existing three-field rows remain readable. Re-extraction is needed to recover evidence absent from old samples. The HUD cache now tracks the digit templates, digit reader, settings and region logic.

Each detector still requires its own evidence. KDA OCR needs a visible score layout. CS and level need matching consecutive readings. Casts and trades still need positive health, and objective candidates need the existing banner pixels. Death and respawn checks require all six empty samples to have gameplay support so a blank screen cannot supply that interval. An obscured health strip can still read zero when other evidence is present. Distinguishing unknown health from zero remains separate work.

The 35% minimum and 5.5-second end allowance now use supported gameplay samples. This supersedes the KDA-only gate in sections 17 and 18. Calibration keeps the raw KDA fraction, adds gameplay coverage and flags fallback use. The clock still needs OCR consensus or a manual game zero. Keep review of delayed scores and game endings, especially when a static overlay could resemble a HUD.

## 20. Typed HUD observations and unknown health

The creator approved typed observations and a separate unreadable health state with parity on readable health. This first typed boundary covers the half-second HUD samples and their fallback evidence. [HudObservation and AnchorEvidence](LeagueTools/regions.py) are immutable. The JSON layout from section 19 stays intact, with `null` allowed in the health field. Validate finite health and recall fractions in [0, 1], KDA flags and consistent fallback evidence on input. Errors identify the row index. Old numeric zeros retain their previous meaning because cached arrays lack the pixels needed for reclassification.

The existing green-fill calculation and rounding remain in use for readable positive fractions. A detached start, a trace that rounds down to zero or missing evidence produces unknown. When no fill is detected, look for a hollow zero followed by a separated slash in the seven-row strip. This allows a red damage animation at the start of a death. A uniformly dark bar alone cannot confirm zero. The brightness cutoff above 160 and first bright column range 127–134 within the strip are engineering defaults based on the standard Match #2 proxy. They may miss a different font, scale or compressed label.

At source 221 s the Match #2 proxy still contains green starting at column 84 of the strip. The previous detector returned zero between 52% and 54%. The new detector leaves the sample unknown. There is no interpolation or inference about what obscured the start.

Unknown health breaks a six-sample empty interval and restarts the damage comparison window. It cannot establish positive health for a cast, trade or travel prompt. Recall confirmation needs a readable starting value and observed regeneration. Independent score events remain available. A readable level and gold can still establish gameplay. Calibration and join review expose uncertainty without adding automatic cuts. Event, shot and purchase formats remain unchanged.

## 21. Video-only benchmarks

The creator approved a repeatable baseline with existing editing behaviour preserved. [benchmark.py](LeagueTools/benchmark.py) runs separately from the editor. Both cached plan replays use the fixture README inputs and endpoints. The report fingerprints events, protected intervals and cuts independently. Cache agreement measures repeatability. Only reviewed labels support an accuracy claim.

Match #2 includes paired HUD and battlefield proxies. Their compact playback timeline omits gaps. Map each pair to the original half-second index, restart feed image comparisons at discontinuities and insert fresh readings into a copy of the full chronology. Cached observations fill gaps. Score OCR, clock and speech remain cached. This lets the normal detector and planner evaluate temporal evidence without joining unrelated excerpts.

The first benchmark run counted already visible portraits as new at 150, 300, 395 and 1,400 s. At the first frame after each gap, use the cached feed onset if a portrait is visible and initialise the existing spacing rule from preceding cached events. The report lists these boundaries in `feed_context_s`. They cannot independently validate feed onset. The quiet feed window lies inside a continuous run.

The two CS and gold sets each require at least 11 of 12 exact readings per counter. An abstention counts as a miss. Both sets informed earlier fixes. The Match #2 README and earlier Phase 3A checks supply the event anchors and quiet examples. The same two matches and one champion are insufficient for held-out accuracy.

The event windows in `benchmark.WINDOWS` use recording seconds and include both endpoints. Casts retain the existing ±1.5 s tolerance. The ±1 s tolerance for damage, deaths, kills, levels and enemy visibility is a benchmark default for the approximate fixture anchors. The quiet feed check covers 600–614 s. The initial benchmark incorrectly treated this as a negative enemy example too. The fixture explicitly records an airborne enemy at 610 s. Its visibility alone does not establish local combat.

Unlabelled time contributes no positives or negatives. [Event scoring](LeagueTools/benchmark_metrics.py) maximises one-to-one matches within tolerance, then minimises total absolute timing error. Duplicate detections count as extras. Report precision, recall, signed errors and mean absolute error separately by detector. Undefined rates stay null. A prediction outside a labelled window cannot establish a false positive in unlabelled time.

Measure elapsed wall time for the first pass and repeated passes. Require identical outputs before summarising repeats. Exclude checksum verification, JSON input loading, imports and report generation from stage timings. Record input bytes and the benchmark process peak resident memory where available. Historical full runs show the earlier cost of cold and warm analysis and segment reuse, with different plans and tool versions. Keep those figures separate from current measurements. Fresh end-to-end launcher and render comparisons need an isolated full recording workflow.

## 22. Phase B recorder and registration

### Creator decisions

- **Manual startup (A).** Launch once before playing, independently of OBS. The creator usually records each match separately and sometimes starts late. Earlier observations can establish context but cannot create footage or justify a purchase icon. Keep the existing drag-and-drop workflow. This supersedes the proposed OBS hybrid. Defer OBS integration and Windows autostart.
- **Extended collection (B).** Include selected fields for future editing research beyond current detector inputs. Historical snapshots are difficult to recover after play. Candidates include resources, combat stats, runes, ability ranks, ward score, map and mode, objective history and relevant champion, item, level and death state for other players. Verify availability, editing value and cost before retaining each field. Save only allowlisted observations locally. Exclude identifiers, raw responses and private logs from shared material. Never persist player identifiers or raw responses.
- **Practice first (A).** Use controlled examples to expose missed events and measure overhead before normal games. The rates and timing targets in [section 17](#17-hud-and-telemetry-audit) remain proposals. Keep the recorder read-only with no live coaching. Use observations only for post-game comparison in Phase B.

### Registration review before B1

[Riot's general policies](https://developer.riotgames.com/policies/general) require product registration and audit, including review of changes. [League's registration guidance](https://developer.riotgames.com/docs/lol#registration) explicitly covers products serving players even without official APIs. The [Game Client API](https://developer.riotgames.com/docs/lol#game-client-api) exposes Live Client Data locally. Riot describes the League Client API separately. Local access and product registration are separate questions.

**Existing editor.** The creator confirmed that the personal application for League Vids shows **Approved** in the Riot Developer Portal. The submitted description disclosed the public GitHub source, local editing of recorded footage and use of Data Dragon item metadata and artwork. The editor uses no personal API key. The README and newly generated review pages carry Riot's disclaimer.

**Open questions.** The creator will ask [Riot Developer Relations](https://support-developer.riotgames.com/hc/en-us/requests/new) to confirm whether the personal registration covers the publicly available editor. The submitted description omitted the proposed private Live Client Data recorder because it has yet to be built. Before B1, clarify whether testing it falls under the existing registration, requires an amendment or needs a separate application. Keep real telemetry, recordings and private reports out of Git and CI.

**CV.** Describe completed work and individual contributions without distributing the recorder. A synthetic demonstration, architecture diagram and scoped Phase A results can illustrate the work. Label Phase B as planned until implemented and verified.

## 23. Full-workflow benchmark and recommendations

The [Package 1 results](Development%20Roadmap.md#package-1-full-workflow-benchmark) establish a comparison point for the video-only launcher at `0f40d55`. The following recommendations await creator approval. Timing observations apply to one Ambessa match on this machine. There was no speed threshold.

### Measurement scope

The tester used Windows, Python 3.12, a Ryzen 5 5600G, a Radeon RX 6650 XT and FFmpeg's `h264_amf` encoder. The first plan used empty application caches after checksum verification. Windows file caching stayed enabled. Each export reused analysis. The first final and draft each started with an empty render cache for that mode. Adding the separate first plan and first final yields about 14 min 41 s including two source checks. This estimate excludes manual review and mastering.

Process sampling every second recorded about 1,879 CPU core-seconds for fresh planning and 1,738 for the first final. The peak summed working set was 922 MB. Shared pages can count twice and short processes can escape sampling. Disk sampling every five seconds peaked at 13.48 GB including copied tools, models, previous outputs and temporary replacements. The 6.74 GB source was separate. GPU sampling started partway through the first final and saw the video codec engine reach 99%. Overall GPU utilisation remains unmeasured.

### Reliability first

All measured cache and export checks passed. The audit also identified cases outside that coverage. In particular, the planner compares the first score against zero. A recording that begins at 2/1/3 could create events for earlier action. A large opening score could instead fail the score-jump check. Reproduce both cases before setting any baseline rule. An initial score change captured during a real opening fight must retain protection.

Keep a complete review available if generation fails. Record the exact media identity, checks performed and sampling coverage alongside QC. Match #2's original QC describes audio before separate mastering. A later remux or mastering pass needs fresh verification of the delivered file. Preserve the full editorial watch and listen.

The measured shop adjustment was −2.9999 dB and the Pickaxe disappeared in the sampled suppression comparison. The same PCM comparison showed about 0.35 dB more gain on the underlying mix with the cue path active. See [the subsequent limiter investigation and approved correction](#25-package-2b-review-and-quality-control).

### Performance experiments in priority order

1. **Separate audio and video preparation.** Preparation took 135.213 s and transcription 129.410 s, together 70.5% of fresh planning wall time. HUD extraction took 34.179 s, gameplay scanning 23.052 s and clock OCR 19.417 s. Changing only the transcription track missed all seven analysis caches. Retain video proxies, clock, HUD, gameplay and inventory when their inputs are unchanged. Refresh the selected audio, transcript and audio-dependent signals. Verify the new audio against the source and compare visual measurements with a clean run.
2. **Test lighter previews and shared audio.** Draft and final used the same hardware bitrate settings and produced 2.16 GB and 2.31 GB MP4s respectively. Trial 3–4 Mbps for draft and 6–8 Mbps for review while retaining the current 16 Mbps final target. These are experimental values. Check HUD legibility, movement and sync. All 23 draft WAV keys and the exported audio hash matched the final. Sharing compatible PCM could avoid duplicating about 215 MB here. Releasing one mode must preserve audio needed by another.
3. **Reduce repeated work safely.** Identification took 4.541–48.100 s. Cached plans took 5.95–7.19 s after subtracting identification from wall time. Investigate reuse within a verified session while retaining full content checks for registration, changed files and final delivery. Preserve the rule that changed bytes identify a new recording. Once audio is independent, compare sequential preparation with limited concurrency and measure CPU and memory contention.
4. **Measure assembly and encoding separately.** Reusing every segment cut elapsed time by 67%, yet the repeat still took 165.707 s including 84.951 s of QC. Evaluate a [versioned render plan](#14-settings-data-models-and-timeline-ownership) and reuse a complete export only when its source, effective settings, assets, output identity and verification still match. A one-second trim rebuilt a 163-second shot. Trial smaller source-aligned segments only after measuring overhead, compression, continuity and frame accuracy. Keep full final QC and make any proposed mastering settings explicit and reproducible.

Retain the current Python and FFmpeg workflow and selective segment caching. Repeat affected scenarios with a fresh independent tester after each approved change. Preserve exact output parity for unchanged behaviour and define separate quality criteria for intentional encoding or mix changes.

## 24. Package 2A input and timeline validation

The creator chose one automatic rebuild of damaged generated analysis and severity-based validation. Stop on missing evidence needed to process the edit safely. Warn on unknown settings, an unusually quiet transcription track or extra audio beyond the picture. Never infer silence from missing samples. Preserve the manual CSV's control over selection and keep purchase suppression and review warnings active.

- **Before analysis.** Identify the recording first so validation uses the right match directory. Check the source streams and effective settings together, including local assets, decision ranges, stem gains and both sides of microphone bridges. Keep negative game and wave origins available for late starts. Record the preflight time separately from identification. Recheck file sizes and timestamps after analysis to catch inputs edited during a run.
- **Prepared media.** Expect the nearest whole 2 Hz sample count with half samples rounded up. Decode each newly prepared proxy through the end and verify its dimensions, rate and count. On a matching cache signature and file stamps, check metadata and decode the first and final frames. This avoids another full decode on each revision. A change confined to the middle of a file with unchanged size and timestamp can escape that fast check. Rebuild the shared preparation stage once on invalid cached media. Clear its success marker before work and restore it only after verification.
- **Sound.** The implementation allows 100 ms for stream alignment, codec packets and resampling. Check the extracted 16 kHz mono PCM length against the selected track and actual file data. Accept a partial final analysis window. Limit padding during export and check each 48 kHz stereo PCM segment against its exact frame count. A damaged cached WAV can be regenerated separately. Stream durations alone cannot establish speech content or microphone assignment.
- **Cut boundaries.** Apply the renderer's nearest-frame conversion at 60 fps. Allow 0.00005 s for the four-decimal CSV representation at the recording end, while enforcing the final frame limit. The end frame is exclusive. Check ordering before shot assembly so a later row cannot silently replay footage. Selected join previews are assembled from the validated timeline and may intentionally repeat context.

The preflight and preparation changes can invalidate earlier analysis and render cache entries on the first run. Package 2B still owns review generation consistency and QC identity. No detector thresholds or editorial priorities change here.

## 25. Package 2B review and quality control

The creator selected **B for all three decisions**. See [the roadmap](Development%20Roadmap.md#package-2b-review-and-quality-control) for verification and [the tools guide](League%20Tools%20Guide.md#verifying-an-export) for commands.

| Decision | Agreed choice B | Rationale |
| --- | --- | --- |
| Review retention | Keep the latest and previous successful reviews. | One rollback point allows comparison with bounded storage. Keeping only the latest loses that comparison. Keeping every revision would accumulate generated images. Archive the initial Match #3 proposal separately. |
| QC presentation | Provide a dedicated `QC.html` alongside machine-readable JSON. | The HTML makes coverage and warnings easier to inspect than console and JSON alone. Keeping it separate from `Review.html` avoids confusing a proposed timeline with the result of a specific export. |
| Modified videos | Flag an outdated report when checking file identity. Offer standalone QC on demand. | A flag alone leaves no convenient way to verify a mastered file. Automatically repeating QC after every change would add processing during revisions. Package 1 measured 76–85 seconds for final QC. |

### Implementation context

**Review consistency.** `revisions.py` validates the staged plan, CSV, review documents, join times, local references, images, calibration, audit and pacing reports before publication. Each revision has a unique folder and checksum manifest. An atomic replacement of the root `Review.html` selects the complete set and links to the previous revision. Keep settings, manual CSVs, decisions and reusable analysis outside rotation. Modified revisions and folders with user additions are left alone. Complete legacy reviews can become the previous revision. Older loose files are preserved but can be stale.

**Export identity.** `quality.inspect` returns evidence to `qc.py`. The report binds the MP4 name, SHA-256, byte size, mode, review revision, exported shots, settings and inspection time. A join reel uses the parent analysis and records the subset actually rendered. Stage reports before installing the checked MP4. Use local hard links or backup copies to restore previous files on a replacement error. Multiple file replacements cannot form one atomic operation. After a hard stop, verify the on-disk bytes before using a report. Verification refreshes the HTML from JSON and flags mismatches or missing fingerprints. Rechecking a separately named mastered file preserves the original report. Only an explicit matching timeline reference enables shot comparisons after mastering.

**Reporting.** Distinguish **passed**, **warning**, **failed**, **unverified** and **not applicable** for each check. Include scope, usable and expected sample counts where known, measurements, source and edit times where available, and a recommended manual check. For example, missing expected isolated mic evidence is unverified. A recording with only a mixed track has no applicable isolated mic comparison. Keep intentional black frames or silence visible with editorial context. Sampled alignment cannot establish sync throughout the source.

**Shop cue finding.** Automatic levelling in the cue path's FFmpeg limiter explains the Package 1 gain. Six Match #2 passages without active peak reduction measured +0.354575 dB against the no-cue bed, matching `20 × log10(1 / 0.96)`. The gain was present even before the sound. The experimental `level=0` removed the lift. On a loud fight the limiter still reduced peaks, so the RMS differences against the unprocessed bed were +0.161 dB and −0.194 dB respectively. Across seven passages and a boosted stress case, multiplying the current floating-point result by 0.96 reproduced the experimental output within 0.00000006. The two ceiling values were 1.0 and 0.96. Both cue delays measured exactly 120 ms.

**Approved correction.** The creator approved setting `level=0` in the shop limiter only. Keep the cue input gain, delay and limiter threshold unchanged. This preserves cue-to-game balance and removes the shot-wide lift. Lowering `shop_db` alone cannot correct the underlying gain. The regression test compares the same tone with the cue path disabled and enabled using a silent cue. It checks the pre-encode background level within 0.01 dB and the exact sample count. Continue checking decoded AAC peaks separately because encoding can introduce overshoots.

## 26. Package 2C opening score and uncertain action

The creator sometimes starts recording after gameplay begins and selected **B for both decisions**. After reviewing [2C.1](Development%20Roadmap.md#package-2c-late-start-recordings), the creator approved 2C.2–2C.5 including automatic recognition retries.

**Why this changed.** Comparing the first score against zero created historical kill, death and assist events. A false death could unlock early cuts and suppress recall transitions. Starting above five in any counter could reject every later reading. A stable picture also gave incorrect OCR at Match #2 source 400. Of 157 samples, 104 read `211/2` and 53 correctly read `2/1/2`. Waiting for a picture change delayed the first valid result until 478.5.

| Decision | Approved choice B | Reason |
| --- | --- | --- |
| Opening KDA | Establish a stable, validated initial reading automatically. | A single OCR error can distort later comparisons. Routine manual score entry would add work. Evaluate the existing stability check before adding new thresholds. |
| Uncertain openings | Conservatively protect potentially meaningful action and flag it for review. | A first score alone cannot date a kill. Health, enemy activity, abilities and commentary can support retention without inventing an event or imposing a fixed opening length. |

**Implementation defaults.** These are engineering choices, not creator timing preferences.

- Sample visible KDA at 2 Hz for up to ten visible seconds, then every five seconds and on visual changes or stable-state captures until confirmed. Require matching valid totals on distinct samples. Ignore malformed readings and restart the candidate on a different valid total. Store the first matching time and confirmation time separately. The same recogniser handles ordinary changes. New HUD cache keys include the score logic.
- Only subsequent nondecreasing changes of at most five per field generate events. A jump of two assists still has only one observed timestamp. Without confirmation on a fresh scan, rely on independent evidence and flag review. Legacy change-only caches allow a provisional first visual state. A quick repeated correction can supersede an isolated nonzero read without supporting glyph change. Repeated systematic OCR errors and rapid merged changes remain possible.
- Preserve negative game and wave origins. A supported empty bar across the first six samples indicates an existing death screen. Ignore delayed death increments until observed alive. Unknown health stays unknown. The first genuine post-wave reset still controls the opening rule.
- Connect overlapping evidence to source zero for uncertain late openings. Strong combat signals contribute seven seconds before and five after. Basic abilities, enemy and feed cues contribute two seconds on each side. Include existing speech windows. Extend normal protection through that connected action, with no fixed opening duration. Respect explicit boundaries and manual cuts. Report the evidence, timing and suggested review range even with a CSV.

## 27. Package 3A preparation and analysis signals

The creator selected both design choices after the Package 3 walkthrough. See the [Match #2 comparison](Development%20Roadmap.md#package-3a-independent-preparation) and [operating guide](League%20Tools%20Guide.md).

| Decision | Creator selection | Rationale and trade-off |
| --- | --- | --- |
| 1 · Initial preparation | **A** — separate video and audio commands on every cache miss for the relevant branch. | One strategy handles fresh runs and revisions and supports later scheduling experiments. Opening the source separately may cost time on fresh runs. Measure that cost against the previous combined command. The adaptive combined-first-run option was declined. |
| 2 · Signal storage | **B** — cache visual measurements and audio loudness independently, then assemble the existing `signals.json`. | A track switch can reuse motion, saturation and scene detection. The extra cache files require alignment checks. Recalculating the entire signal table on each track change was declined. |

**Starting point.** [Package 1](#23-full-workflow-benchmark-and-recommendations) measured 135.213 seconds preparing media and 129.410 seconds transcribing. A track switch missed all seven analysis caches and took 324.432 seconds. The main expected benefit is faster revisions. Initial speedup remains unproven.

**Cache ownership.** `analyze.prepare_media` verifies the recording identity and runs two sequential FFmpeg commands on a fresh plan. `prepare_video` keys the shared decode by source digest, graph and implementation. It owns `scan.avi`, `field.avi`, `hud.mkv` and `hud-filter.json`. `prepare_audio` keys the mono 16 kHz `voice.wav` and `speech_track.json` by digest, track and implementation. Each branch checks its own files on reuse and gets one rebuild on damage. Direct `timeline.py` use retains full validation of both. An old combined marker cannot establish independent cache validity.

**Alignment.** `scan.scan_signals` caches indexed visual measurements and RMS separately. Both must contain exactly the expected number of consecutive half-second samples starting at zero. A partial final audio window is allowed. The combined stage checks the legacy `[motion, saturation, RMS, scene change]` rows against the two inputs. This preserves the planner interface and rounding. The launcher calls preparation and signal assembly in process and retains standalone commands.

**Track identity.** Both measured WAVs have the same byte length. Speech and loudness keys explicitly include the selected track alongside the file version. Transcription also depends on the models and vocabulary. The current WAV and transcript are replaced on each switch. Returning to a previous track costs another transcription but avoids retaining multiple copies. Export still defaults to track 1. Shared render audio and concurrent writes to `cache.json` remain separate proposals.

## 28. Package 3B preview encoding

The creator approved **B for both decisions** in the [lighter preview plan](Development%20Roadmap.md#package-3b-lighter-previews). [Package 1](#23-full-workflow-benchmark-and-recommendations) measured a 2.16 GB draft and 2.31 GB final on Match #2. Both previously used the final profile.

| Decision | Creator choice | Reasoning |
| --- | --- | --- |
| 1 · Preview compression | **B** · Prioritise quality at 4 Mbps draft and 8 Mbps review. | Leave room for small HUD details and fast motion. Compare the lower 3 and 6 Mbps alternatives on excerpts. Adaptive encoding is deferred. |
| 2 · Encoder coverage | **B** · Tune AMD hardware and the software fallback separately. | Keep lighter previews available on machines without AMF. Start with the proposed x264 CRF values below and validate them independently. |

| Mode | Existing dimensions and rate | AMD H.264 target | libx264 CRF |
| --- | --- | ---: | ---: |
| Draft for pacing | 960×540 at 30 fps | 4 Mbps, 6 Mbps maximum | 25 |
| Review for timing and effects | 1280×720 at 60 fps | 8 Mbps, 12 Mbps maximum | 21 |
| Final unchanged | Source dimensions at 60 fps | 16 Mbps, 24 Mbps maximum | 18 |

**Evidence.** Nine Match #2 excerpts covered 43 seconds per profile. All 90 video encodes preserved the expected frame counts. Against lossless filtered references, frame-weighted SSIM rose from 0.933 to 0.939 at 4 versus 3 Mbps and from 0.947 to 0.953 at 8 versus 6 Mbps. The old 16 Mbps profiles scored 0.950 and 0.961. Keep the higher preview targets for motion and HUD detail, with the final profile's 1.5× peak ratio. Sampled score, gold and purchase details remained legible. Crowded fights showed the most visible softening.

**Software fallback.** CRF 25 and 21 reduced excerpt bytes by 58% and 32% versus CRF 18. The softer draft is suitable for pacing. Use review for detailed checks. CRF does not guarantee a file size. Preserve balanced AMF, veryfast x264, AAC at 256 kbps, the mix, transitions, icons and cue timing.

**Cache behaviour.** Keep the profiles in `LeagueTools/encoding_profiles.py`. Only the resolved video options enter the video key. Changing one profile leaves compatible WAVs and other modes reusable. Both video and WAV keys include the hash of `render.py`, so upgrading can trigger a one-time rebuild of both. Keep cross-mode PCM reuse for Package 3C.

## 29. Package 3C shared render audio

[Package 3C](Development%20Roadmap.md#package-3c-shared-render-audio) replaces the per-mode WAV behaviour in §28. The creator chose automatic ownership tracking (B), structural checks plus checksums (B) and rebuilding disposable legacy WAVs on demand (A). Completed edits and analysis remain in place.

**Scope.** Each full edit or join-preview folder has its own PCM store. Its draft, review and final exports can share a shot when the recording digest, source frames, effective tracks, mix, fades, bridges, applicable cue content and gain, PCM format and processing version agree. Visual effects, artwork and encoding profiles stay outside the audio key. Each export assembles the shots in order and encodes AAC once.

**Identity.** The generated filter graph includes only bridges that overlap the shot, including its rounding allowance. Hash the cue contents once when a shot uses it. Include the mix module digest and bump `PCM_RECIPE_VERSION` when changing extraction or encoding semantics outside the graph. The video key still includes the renderer digest, so installing 3C can also rebuild video once.

**Integrity.** Before assembly, check stereo 48 kHz 16-bit PCM, 800 samples per source frame, the last physical sample and a SHA-256 sidecar covering the entire WAV. A separate validation pass keeps damaged data out of the mix. Generate replacements in temporary storage and replace each complete file atomically. An interrupted pair fails validation if its checksum no longer matches.

**Ownership.** One export at a time holds the output cache lock. After QC, atomically replace a checksummed `audio/references.json` containing each mode's keys. A release records an empty set for that mode. Remove only known segments with no remaining owner. Missing or invalid ownership data defers deletion until successful exports re-establish all three modes. Unclaimed files can remain after interruptions or lost metadata. The disposable folder can be removed after approval.

## 30. Package 3D recording identification

The creator approved **B for both decisions** in [Package 3D](Development%20Roadmap.md#package-3d-recording-identification). Full recording identification accounted for about 70% of cached planning time in 3A and took 4.3–11.2 s in 3C. Repeated planning can avoid this read while the recording remains protected.

**B · Protected identity reuse.** Open the canonical recording before computing its full SHA-256. On fixed local Windows NTFS volumes, a read handle shares only reads. Handles on the containing directories deny deletion and renaming while allowing ordinary file operations. Compare the volume, file ID, size and creation and write times of the held file and the path before reuse. Path, size and modification time alone cannot prove unchanged content. A conflicting writer stops identification. The session releases its handles on exit or interruption.

**B · Optional session command.** [Interactive editing](League%20Tools%20Guide.md#repeated-edits-in-one-session) keeps one recording open. Each command runs normal validation and reads current settings, decisions and cuts. The speech and clock workers receive the prepared folder, eliminating the inherited hash and path environment variables. Drag and drop, one-off commands and session restarts still perform full identification. One-off operations also retain the handle through processing. Releasing it immediately after registration let a same-size overwrite with restored timestamps bypass the old checks. The permanent SQLite registry assigns numbers by content and preserves existing reservations and explicit number conflicts.

**Safety and fallback.** A final command always rehashes the source before planning and rendering. Check source identity before publishing the review and before MP4 certification. If continuous protection is unavailable, repeat the full hash at each of these boundaries and record the reason. A mismatch stops processing. These checks require a stable recording. On unprotected storage they cannot exclude a transient change restored between checks. Output MP4 verification remains separate. The render source check changes the renderer file signature, so existing video segments rebuild on first use after the upgrade. Shared audio keys are unchanged.

## 31. Package 3E limited concurrency

**Keep planning sequential.** The creator approved a private trial and required at least 20% less elapsed time to the first usable review before considering integration. For each fresh pair, divide the seconds saved by that pair's sequential time. The [three measured reductions](Development%20Roadmap.md#package-3e-limited-concurrency) had a median of 13.47%. The creator chose option A after reviewing the results, closing Package 3E without integration or another trial.

**What the trial tested.** The prototype validated the selected WAV first, then ran FFmpeg and transcription together with the same effective settings. The parent alone invalidated and published cache entries, validating outputs before marking success. It held source protection until both workers stopped. A sequential retry could rebuild interrupted work. Cached revisions, track switches and exports were outside this trial.

**Where the saving went.** Sequential transcription took 109–130 s. During overlap it took 196–197 s while FFmpeg finished in 137–138 s. The parent then spent about 28 s validating and publishing after the slower worker finished. The two overlapping stage timers include shared waiting time and cannot be added. The combined stage lasted 224–225 s. Higher CPU demand and unchanged editorial results favour retaining the simpler production path. If a further trial is requested, measure a bounded CPU budget and earlier video validation separately. Preserve full validation and source protection.
