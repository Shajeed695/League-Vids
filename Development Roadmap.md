# Development roadmap

**Current position** — Phases 3A and 3B shipped. Phase 3C provides review prompts only. Phase A now includes [shared HUD geometry and detector settings](Design%20Decisions.md#18-shared-hud-profile-and-detector-defaults), [independent HUD region validity](Design%20Decisions.md#19-independent-hud-region-validity), [typed HUD observations with unknown health](Design%20Decisions.md#20-typed-hud-observations-and-unknown-health) and [video-only regression benchmarks](Design%20Decisions.md#21-video-only-benchmarks). Live API behaviour remains unverified.

**Video-only work** — [Package 1](#package-1-full-workflow-benchmark) is complete. [Package 2A](#package-2a-input-and-timeline-validation) shipped in `55aa2db`. [Package 2B](#package-2b-review-and-quality-control) and the approved shop limiter correction shipped through `8c79360`. [Package 2C](#package-2c-late-start-recordings) is complete in `1096094`. [Package 3A](#package-3a-independent-preparation) shipped through `da46e97`. [Package 3B](#package-3b-lighter-previews) shipped through `65462e3`. [Package 3C](#package-3c-shared-render-audio) shipped through `1decfe9`. [Package 3D](#package-3d-recording-identification) shipped through `7aafcda`. [Package 3E](#package-3e-limited-concurrency) finished its private benchmark below the 20% target. Planning remains sequential.

The goal is to preserve more meaningful gameplay while reducing time spent searching through raw footage. Extra local processing may be worthwhile if it reduces manual searching and repeated AI inspection. Measure both costs. Keep the full editorial watch-through.

Read [Design Decisions](Design%20Decisions.md) for current and proposed weights, timing, champion exceptions and examples. The [editing guidelines](League%20Editing%20Guidelines.md) define the desired result. The [tools guide](League%20Tools%20Guide.md) describes what runs today.

## Recommended development order

These engineering phases are separate from the numbered editorial phases and the historical post-Match #2 implementation table. Phase A is complete. The creator chose the Phase B design. B1 has not started. Implementation and live collection still require separate approval.

| Order | Work | Decision or evidence needed to proceed |
| --- | --- | --- |
| A · Foundations | Shared geometry, detector configuration, independent region validity, typed HUD observations with unknown health and video-only regression benchmarks implemented. | Expand independent labels and full-workflow performance checks on held-out matches. |
| B · Optional recorder | Manual launcher, extended privacy-filtered observations and a controlled practice trial first. | Clarify recorder coverage with Riot, then verify recording reliability, synchronisation and unchanged edits. |
| C · Validation and combined detection | Collect varied footage, calibrate thresholds, test more layouts and reconcile conflicting evidence. | Compare video-only, telemetry-only where possible and combined results against independent labels. Enable assistance only for proven signals with a video-only fallback. |
| D · Precision and maintainability | Investigate selective high-frequency analysis, farming suggestions, per-shot explanations, versioned rendering plans, refactoring, selective replays and captions. | Compare against approved examples and verify saved-plan render parity. Automatic Phase 3C cuts and advanced Phase 3D interpretation remain deferred. |

### Phase A first change and acceptance criteria

1. Define the existing standard 16:9 profile once. Derive FFmpeg crops, proxy slices, exact-frame inventory checks and calibration overlays from the same geometry. Keep detector thresholds separate from editorial choices. Preserve existing values, units, comparisons and sample rates.
2. Use labelled synthetic frames to verify coordinate transforms, including the first and last included pixels. Reject invalid regions. Move a test inventory region and confirm that both analysis paths follow it. Check that changing a profile or threshold invalidates affected caches.
3. Compare old and new code on identical checksum-verified samples. Require identical default crops, readings, event times, purchase decisions and plan boundaries. Run public tests and lint, then independently verify the real-plan comparison. Keep any threshold tuning or new state semantics in a separate change.

**Independent verification against `d7c3411` passed.** The tester verified all 15 Match #1 and 38 Match #2 checksum entries. The public path check, Ruff and 55 unit tests passed without skips. Labelled frames matched across 23 regions and 13 invalid cases were rejected. Moving the inventory changed both readers and the calibration outline together. Repeating each configuration produced a cache hit after the initial miss, after moving the inventory and after changing KDA brightness from 142 to 143 in the test.

| Comparison on the same inputs | Result |
| --- | --- |
| Middle frame from each of 22 excerpts, plus inventory from the first, middle and last frames | Identical FFmpeg stacks and 66 exact inventory crops |
| 647 paired HUD and field samples from Match #2 | Identical readings and byte-identical clock, KDA OCR, banner OCR and inventory inputs |
| 713 inventory and trinket observations, 38 historical joins and two shop examples with exact frames | Identical classifications and 40 purchase decisions |
| Cached full-match planning with each revision, ending at 1,892 s and 1,665.5 s respectively | Identical event lists, protected intervals and cut boundaries. Match #1 had 85 events and 21 ranges. Match #2 had 681 events and 18 ranges. |

The comparison measures parity with the previous implementation. Historical joins remain examples with known editorial mistakes. The tester used cached OCR for planning and did not run fresh full-match extraction, a complete match render or an audiovisual review. The unit suite includes synthetic exports.

### Phase A independent region validity

Independent comparison against `0bbe228` used both checksum-verified collections. All 647 paired Match #2 HUD and battlefield readings and the complete HUD measurement output matched with the HUD intact. Cached full-match plans retained identical events, protected intervals and boundaries for both matches (85 events and 21 ranges, then 681 events and 18 ranges).

The tester masked KDA alone and then the full scoreboard strip on copies of the 647 HUD samples. Both variants retained gameplay support on all 647 samples, preserved inventory pixels and produced no KDA readings. Visible CS events survived the first mask. The second mask produced no invented CS. The non-CS gameplay events matched in both comparisons on the sample sequence. These excerpts are discontinuous, so event parity on that sequence does not establish event accuracy in a full match.

All 58 unit tests, Ruff and the public path check passed. Tests included the 35% boundary, explicit end override, calibration warnings and rejection of blank, uniform and health-only screens. The two-anchor default still needs validation on other champions, real menus and overlays. No fresh full-match extraction, real match render or audiovisual review was performed.

### Phase A typed HUD observations and unknown health

Independent comparison against `f231249` used both checksum-verified regression collections. Replaying the legacy arrays preserved all events, protected intervals and plan boundaries on both matches. All 647 Match #2 fixture frames retained their health readings (514 positive and 133 zero), including with KDA masked. The digit and spell readings, inventory bytes and KDA candidate images also matched.

Fresh measurement of the existing Match #2 full HUD proxy changed 17 of 3,337 health readings from zero to unknown. The sole change during supported gameplay was at 221 s. The other 16 were at 1,660.5–1,668 s after the last readable KDA. The recomputed events and plan matched with the new readings and cached supporting inputs. This check reused the proxy and existing OCR. No new match edit or full audiovisual review was performed.

All ten sustained death intervals and their health-based death and respawn times matched, including the red animation at 1,045 s. All 65 unit tests, Ruff and the public path check passed. The 27 independent checks covered legacy and malformed samples, hidden KDA, blank and covered strips, damage history, cast and recall evidence, calibration counts and join review with missing health. A partial obstruction can still leave a plausible short fill at the left edge. The detector retains the existing first-segment measurement in that case. Check additional HUD styles and real overlays before generalising.

### Phase A video-only benchmark baseline

Run the [benchmark command](League%20Tools%20Guide.md#video-only-benchmark) with both verified regression collections. The saved local run used Windows, Python 3.12.10, OpenCV 5.1.0 with 12 threads and NumPy 2.5.5. The repeat column is the median of two additional passes. Timings are observations on this machine, with no performance threshold.

| Operation | First pass | Repeat median |
| --- | ---: | ---: |
| Match #1 cached event detection and planning | 26.4 ms | 26.0 ms |
| Match #2 cached event detection and planning | 92.5 ms | 90.8 ms |
| Match #2 decode and read 647 paired HUD and battlefield samples | 4.370 s | 4.059 s |

The two proxy inputs totalled 145,455,307 bytes. Throughput was 159.4 pairs per second on repeat. Peak benchmark process memory was 86,159,360 bytes. These measurements exclude raw video preparation, transcription, full OCR and export. The historical Match #2 log separately records earlier analysis runs of 320.539 s with cache misses and 21.009 s with hits. Its two different final edits reused 0 of 17 and 6 of 23 segments respectively for both audio and video. Do not use these historical runs as a current speed comparison.

CS and gold each matched 12/12 in A and 12/12 in B without abstentions. All 15 reviewed event anchors matched at the recorded times. There were no extra events of the scored types within their respective windows and no feed event during 600–614 s. This checks known cases on one recording. Match #1 has no equivalent paired counter labels. See [scoring scope and corrections](Design%20Decisions.md#21-video-only-benchmarks).

After correcting the benchmark's feed boundary handling and enemy label, a fresh tester verified both manifests, all 647 indexed readings and exact event, cut and protection parity against `25d282e` for both cached plans and the refreshed Match #2 plan. The tester checked one-to-one matching against 300 small exhaustive cases, malformed inputs and abstentions. All 78 unit tests, Ruff and the public path check passed. The benchmark left the editor and its existing local data unchanged.

### Package 1 full-workflow benchmark

**Complete at `0f40d55`.** An independent tester verified the original Match #2 recording and all 53 regression manifest entries, then ran the launcher 11 times in isolation. All 21 technical checks passed. This extends the Phase A measurements to a full recording, including transcription, export and QC. Keep the raw reports private.

The source was 1,668.617 s of 1080p60 footage with four stereo tracks. Automatic planning used the isolated mic on track 2. Export tests used the historical 23-shot `final.csv` and combined audio on track 1. The three revisions were cumulative. Wall time includes startup and polling. QC is included in wall time. Hits count reused video and audio segments separately, each out of 23.

| Run in execution order | Wall (s) | Identification (s) | QC (s) | Video hits | Audio hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fresh automatic plan | 375.368 | 15.367 | — | — | — |
| Same plan, cached | 55.293 | 48.100 | — | — | — |
| First final, cached analysis | 505.935 | 4.584 | 76.272 | 0 | 0 |
| Identical final | 165.707 | 13.880 | 84.951 | 23 | 23 |
| First draft, cached analysis | 303.997 | 14.020 | 37.363 | 0 | 0 |
| Trim first shot by one second | 252.891 | 36.658 | 71.738 | 22 | 22 |
| Lower shop cue by 3 dB | 202.662 | 13.706 | 75.588 | 23 | 12 |
| Suppress Pickaxe at source 262 s | 175.140 | 14.731 | 71.502 | 22 | 22 |
| Switch transcription to track 1, automatic plan | 324.432 | 14.636 | — | — | — |
| Track 1 cached repeat 1 | 19.590 | 13.751 | — | — | — |
| Track 1 cached repeat 2 | 10.493 | 4.541 | — | — | — |

The track 2 plan reproduced all 18 shots, 681 events and protected intervals. Both track 1 repeats matched their own baseline. The two final exports had identical encoded video and audio stream hashes and QC reports. They contained 67,084 frames at 1080p60 over 1,118.067 s. The 540p30 draft had 33,542 frames. Each trimmed revision had 67,024 frames. All six exports met the 35 ms duration tolerance and AAC stereo 48 kHz checks.

QC flagged the quiet opening, closing black and a full-scale decoded audio peak. The delivered edit had a separate mastering pass. This benchmark used the pre-master mix and targeted icon and cue checks. It did not include a full watch or establish editorial accuracy on unseen footage. See [measurement limits and design rationale](Design%20Decisions.md#23-full-workflow-benchmark-and-recommendations).

### Package 2A input and timeline validation

The creator approved both Option B choices. The launcher validates inputs before analysis, retries damaged cached preparation once and stops on a failed rebuild. Warnings preserve reviewable cases such as quiet but complete audio. Both manual and automatic timelines must be chronological and valid at 60 fps. See the [validation guide](League%20Tools%20Guide.md#validation-and-recovery) and [design rationale](Design%20Decisions.md#24-package-2a-input-and-timeline-validation).

Independent checks passed all 93 tests, lint and the public path check. Truncating each of the three generated proxies or the speech WAV caused a single rebuild followed by a cache hit. Tests preserved adjacent cuts, manual priority, intentional silence and negative game origins. Synthetic default, stem and microphone bridge exports retained all 195 frames and 3.250 s of audio. A 70 ms shortfall passed and a 750 ms shortfall failed. A proxy with a one-second start offset failed both fresh and cached checks.

The video-only benchmark verified both manifests (53 entries). All 647 indexed Match #2 sample pairs matched the cached readings, and both matches retained the same event, cut and protection hashes. The 15 labelled event anchors still matched. This covers the existing examples only.

An independent isolated run on the full Match #2 recording reproduced the Package 1 automatic and manual plans exactly, including events, protected ranges and review priorities. All seven stages hit on the cached repeat. An overlapping CSV failed before preparation and preserved the contents and modification times of all 53 existing test outputs checked, excluding the append-only benchmark log.

| Match #2 plan only | Wall s | Identification s | Preflight s | Preparation s | Shots | Frames |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fresh automatic | 404.488 | 5.165 | 0.353 | 172.961 | 18 | 75,353 |
| Cached automatic | 19.417 | 14.096 | 0.203 | 0.313 | 18 | 75,353 |
| Cached manual CSV | 11.867 | 4.635 | 0.206 | 0.327 | 23 | 67,084 |

The full run used an isolated code copy. The final integrity module added a zero-start check and overflow handling. Rechecking the prepared Match #2 media with that module took 28.932 s for a full proxy decode and 0.297 s for the cached check. These standalone timings overlap the work measured within preparation. Source identification varied and other tests ran concurrently, so the difference from Package 1 wall time cannot isolate validation cost. No new full-match export or audiovisual review was performed.

### Package 2B review and quality control

**Implemented in `e54d67a`.** The creator chose B for all three decisions. See [the decision log](Design%20Decisions.md#25-package-2b-review-and-quality-control) for rationale and [the guide](League%20Tools%20Guide.md#verifying-an-export) for verification commands.

| Order | Scope | Independent acceptance checks |
| --- | --- | --- |
| 2B.1 | Generate each review in a temporary location, validate all files and references, then activate the complete revision. Keep the latest and previous successful revisions accessible through the existing review entry point. | Interrupt generation and activation separately. Confirm the last complete review still opens. Generate fewer joins and check every image and link. Preserve manual inputs and the separately archived Match #3 baseline. |
| 2B.2 | Bind QC to the exact MP4 and review revision. Detect changes on verification and support a standalone recheck without rendering. | Replace a file at the same path, change only audio and simulate a failed MP4 replacement. No stale report may certify a different file. Recheck a mastered copy and verify its bytes remain unchanged. |
| 2B.3 | Produce dedicated HTML and JSON QC reports with per-check results, coverage, timestamps and reasons. Keep draft, review, final and join previews distinguishable. | Test missing isolated mic evidence, a genuine single-track source, intentional silence, missing reference audio and corrupt media. Verify both reports agree and failures preserve prior valid output. |
| 2B.4 | Investigate the measured shop cue gain independently. Report results before seeking approval for any audio change. | Compare identical passages with no cue, current cue processing and automatic limiter levelling disabled. Measure and listen through quiet speech, loud fights, commentary over purchases and repeated purchases. Check peaks and cue timing. |

**Independent retest.** All 106 tests, Ruff and the public path check passed. The first round exposed inconsistent Windows paths in test fixtures, a lint issue and a partial QC update when HTML replacement failed after JSON replacement. The corrected publisher backs up existing files and restores the previous MP4 and reports on replacement errors. After a hard stop use `--verify` to check the installed bytes.

**Match #2.** Independent checks using cached analysis and the original source reproduced both Package 1 plans and join data. The automatic version has 18 shots and 17 joins. The manual version has 23 shots and 22 joins. Rotating back to 17 joins preserved the 22-join review and all referenced files. An invalid CSV left the active review untouched. A six-second 30 fps draft contained 180 frames and matched its QC hash and revision. A separate 60 fps review preview matched the Pickaxe icon, the cue at 3.12 s with zero sampled offset and both isolated mic samples.

**Mastered copy.** Standalone QC inspected all 67,084 frames in the existing 1080p60 edit. The command took 84.8 s, including 77.4 s of inspection and 1.555 s to identify the 2.31 GB MP4. Original and copy hashes were unchanged. QC flagged the intentional 0.833 s of closing black. With no matching export reference or temporary mix, mic, alignment, icon and cue comparisons remained unverified. These tests used cached inputs and short renders. They did not repeat fresh extraction, a full encode or a full editorial watch.

**Approved audio follow-up.** Disabled automatic levelling only in the [shop limiter](Design%20Decisions.md#25-package-2b-review-and-quality-control). All 107 tests and the project lint and public path checks passed. Restoring the old filter in an isolated test reproduced the +0.355 dB lift. With the correction, the synthetic cue started at sample 5,760 (120 ms) and a −3 dB adjustment measured −3.001 dB.

On the Match #2 Pickaxe return, the post-cue background matched the no-cue version within 0.001 dB in both PCM and decoded AAC. The six-second review retained all 360 frames, identical decoded video, cue timing and both mic samples. The cached automatic cuts and protected intervals matched Package 1. A separate loud fight peaked at 0.960 in PCM and 0.968 after AAC decoding, below full scale. Listening covered the old and new preview. No historical edits were remixed. Detector work, automatic mastering and performance redesign remain separate.

### Package 2C late-start recordings

Completed in `1096094` after the creator approved [both B choices](Design%20Decisions.md#26-package-2c-opening-score-and-uncertain-action) and automatic retries. This is independent of the Riot recorder.

**2C.1 investigation.** At Match #2 source 325 the historical 1/1/2 caused three false events. Initial continuous protection fell from 99.5 to 26.1 seconds and four transitions became two. At 980 the existing 6/4/3 blocked 14 later scoreboard events. Health independently recovered six deaths. At 400 a malformed reading delayed valid OCR by 78.5 seconds. Private evidence remains under `Edits/P2C1-hud`, `P2C1-plan` and `P2C1-synth`.

**2C.2–2C.4 implementation.** Confirm the opening score on distinct frames before interpreting changes. Protect connected action and speech, distinguish an existing death screen from a genuine new reset and show the opening assessment in calibration and source-linked review. See the [tools guide](League%20Tools%20Guide.md#calibration-and-cut-audit).

**2C.5 independent verification.** All 124 unit tests, CI Ruff and the public path check passed. All 17 synthetic cases matched intended events, protection, cuts and joins at both duration targets. Confirmed, uncertain and manual review pages had working source references and decodable footage. Browser interaction was not exercised.

- Twelve Match #2 cases at eleven origins, including a masked opening, matched the 2C.1 controls for protected ranges, kept frames and transitions. Fresh OCR on isolated 2 Hz HUD excerpts was combined with shifted cached analysis. At 400 the first valid reading at 4.5 seconds was confirmed at 6 after 13 attempts. At 980 all three later kills, five assists and six deaths returned. At 670 the existing death screen produced no new death and respawn remained at 676. Starting at 148.5 left only one pre-kill sample. The plan kept the action and prompted review through local 20.5 without claiming a kill timestamp.
- Across twelve isolated extractions with warm libraries, disabling opening reads took 8.69 seconds total and enabling them took 11.65 seconds. One pass per condition under concurrent load cannot establish a full-match overhead.
- Both regression manifests passed (53 files). Cached events, cuts and protection matched the prior revision exactly for both matches. The refreshed 647 paired Match #2 samples preserved the plan. All 23 manual CSV frame ranges matched. The five-second Pickaxe review rendered 300 frames with matching audio duration, zero measured alignment offset and the 120 ms cue delay. Isolated mic comparison was unavailable for that preview. No full launcher rerun, full render or editorial watch was performed.
- Private checks are under `Edits/P2C-real`, `Edits/P2C-suite` and `Edits/P2C-reg`. Keep both existing edits and the known historical editorial discrepancies. Match #3 can provide a new validation case without deliberately starting late. Rapid score changes can still merge and matching OCR errors can still mislead. Review very short recordings for insufficient clock samples.

### Package 3A independent preparation

The creator selected [A for preparation and B for signals](Design%20Decisions.md#27-package-3a-preparation-and-analysis-signals). Independent testers ran the same six plan-only calls in isolated workspaces before and after the split, starting from `380b2ce`. Both used the same Match #2 recording, models, settings and historical manual inputs. Wall times include startup, identification and review. Setup, evidence collection and media comparisons are excluded. Preparation after the change sums both branches.

| Run in order | Wall before (s) | Wall after (s) | Preparation before → after (s) | Identification after (s) | Speech after (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fresh microphone, track 2 | 384.276 | 392.119 | 162.263 → 167.309 | 14.320 | 127.026 |
| Cached track 2 | 21.493 | 20.026 | 0.451 → 0.439 | 14.384 | 0.003 |
| Switch to combined, track 1 | 378.823 | 140.408 | 161.511 → 2.849 | 13.840 | 118.434 |
| Cached track 1 | 21.016 | 19.823 | 0.448 → 0.429 | 13.924 | 0.004 |
| Return to track 2 | 396.553 | 143.987 | 163.070 → 2.751 | 14.839 | 121.251 |
| Historical manual CSV, track 2 | 25.079 | 21.224 | 0.890 → 0.402 | 14.114 | 0.004 |

**Findings.** Track switches fell by 62.9% and 63.7%. Previously all seven stages missed. Now six of ten hit on each switch. Only audio preparation, transcription, loudness and signal assembly rerun. Both repeats and the manual run hit all ten. The new signal caches added 282,827 bytes to the fresh plan. The fresh match folder grew from 937,944,213 to 938,227,891 bytes.

**Equivalence.** All six full plans, signals, speech, words and retries matched their corresponding baselines exactly. Both selected WAVs matched independent source extractions. All three proxies matched across 3,337 decoded frames each and kept their timestamps through both switches. Track 2 produced 18 shots and 75,353 frames, track 1 produced 20 shots and 75,744 frames, and the manual plan preserved all 23 shots and 67,084 frames. All had 681 events. A separate clean track 1 run took 396.111 s and matched the switched plan, audio and signals. The original registry, edits, recording and regression files retained their sizes and timestamps.

**Limits.** Fresh track 2 took 7.843 s longer, including 5.046 s more in preparation and 5.319 s more in transcription. Separate audio extraction took 2.114 s. One paired run per scenario cannot establish a repeatable fresh or cached speed difference. Windows file caches remained active. Storage stalls and peak resource use were unmeasured. No new full-match export or audiovisual review was performed.

**Recovery and regression.** All 126 unit tests, Ruff and the public path check passed. A one-second synthetic fixture gave FFprobe too few HUD samples to verify 2 fps. The independent retest used three seconds with the same checks. Eleven additional checks covered independent WAV and proxy repair, failed rebuilds with no success marker, legacy markers, malformed or shifted readings and a partial final audio window. Both regression manifests passed (53 files). Cached events, cuts and protected ranges stayed identical for both matches, including refreshed Match #2 planning from 647 sample pairs. Existing editorial review cases remain open.

**Recommendation.** Keep the split. Both track changes met the proposed three-minute target. Fresh planning remained above five minutes and cached repeats above 15 seconds. Transcription dominates switches. Identification used about 70% of cached wall time, supporting a later verified reuse trial in 3D. Preserve source checks. Evaluate lighter previews separately in 3B after creator approval.

### Package 3B lighter previews

**Complete in `8d97c6b`.** The creator chose [B for both decisions](Design%20Decisions.md#28-package-3b-preview-encoding). The same historical 23-shot Match #2 CSV, settings and decisions were used for ten baseline runs at `371b25d` and six verification runs. Analysis was cached. Cold means empty render cache for that mode. All full exports used AMD H.264. Sizes are decimal.

| Mode | MP4 before → after | Render cache before → after | Measured video Mbps after | Pipeline seconds before cold / repeat | Pipeline seconds after cold / repeat | QC seconds after cold / repeat |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Draft | 2,163 → 631 MB | 2,342 → 809 MB | 4.25 | 460 / 185 | 185 / 48 | 24 / 18 |
| Review | 2,306 → 1,198 MB | 2,484 → 1,376 MB | 8.31 | 407 / 242 | 265 / 160 | 48 / 40 |
| Final | 2,312 → 2,312 MB | 2,490 → 2,490 MB | 16.28 | 426 / 260 | 506 / 174 | 70 / 127 |

**Interpretation.** Draft saved 70.8% and review 48.0%. Review cleared 1.2 GB by only 2.09 MB. These are single-match results. The table uses the repeated preview baseline after restart. Earlier draft and review pipeline times were 392 / 239 and 446 / 320 seconds respectively. QC is included in pipeline time. Two baseline repeat wall times were unavailable. System responsiveness varied even for byte-identical final exports. Avoid a speed claim.

**Verification.** All 128 tests, Ruff and public checks passed. All 90 excerpt encodes retained the expected frames. Full exports preserved all cuts and effects, 33,542 draft frames and 67,084 review and final frames. Audio and video durations matched at 1,118.067 seconds within 35 ms. Encoded AAC was identical, as was the full final MP4. QC confirmed all 11 icons and cues. Existing warnings for initial silence, ending black and full-scale decoded audio persisted. Visual checks were sampled. No full editorial watch or full-match software encode.

**Join reels.** Four 18-second reels covered joins 1, 2 and 4 in both preview modes using real AMF and x264 after a simulated AMF probe failure. The plain cut, Pickaxe pullback and Long Sword focus matched the plan. All four had identical decoded audio. Isolated microphone QC passed on full exports and was unavailable on the short reels.

**Cache baseline.** Cold exports reused zero segments. Each repeat reused all 23 video and 23 WAV segments. Changing one profile rebuilt only affected video. The same 23 WAVs occupied 214.67 MB in each mode. Sharing could save about 429 MB with all three caches present. Keep the original and rerun measurements, trial report, independent comparisons and join checks private under `Edits/P3B-*`.

### Package 3C shared render audio

**Complete in `5c60362`.** The [shared PCM cache](Design%20Decisions.md#29-package-3c-shared-render-audio) implements the approved B, B, A choices. Match #2 used the same 23-shot manual timeline as 3B. Six serial exports started with an empty render cache and reused existing analysis. Allow at least 60 seconds between full exports.

| Mode | 3B pipeline first / repeat (s) | 3C pipeline first / repeat (s) | 3C PCM first / repeat (s) | First audio use |
| --- | ---: | ---: | ---: | --- |
| Draft | 185.43 / 48.07 | 228.64 / 96.09 | 4.27 / 0.46 | 23 new |
| Review | 265.34 / 159.70 | 333.31 / 178.78 | 0.29 / 0.29 | 23 shared |
| Final | 506.00 / 174.32 | 496.41 / 214.99 | 0.40 / 0.30 | 23 shared |

**Storage.** WAVs fell from 644,011,782 to 214,670,594 bytes. The full cache across three modes fell from 4,675,659,609 to 4,246,325,503 bytes including metadata, saving 429.33 MB (9.2%). Each repeat reused all 23 video and audio segments. A single mode alone gets no duplication savings.

**Timing.** Isolated 3B generation took 4.68 s, warm validation 0.007 s and assembly about 0.11 s. The 3C draft spent 3.92 s generating audio. Review and final spent zero time regenerating it. PCM totals include validation and assembly, excluding AAC and QC. Full checksums add a read on hits. Five of six pipeline times increased. QC ranged from 38 to 80 s and system responsiveness varied, so these runs establish storage savings and avoided work without demonstrating an overall speedup.

**Verification.** All six MP4s were byte-identical to their 3B counterparts, including encoded audio. Frame counts, timeline, 11 icons, 11 cues, isolated microphone and sync checks passed. Initial silence, ending black and decoded peak warnings were unchanged. Four AMF and x264 join reels retained identical video streams and decoded audio. Short-reel isolated microphone checks were unavailable. No full editorial watch or full-match x264 export. All 129 unit tests, 16 supplemental checks, Ruff and public checks passed. Cases included changed cuts, bridges, gains, artwork, cue replacement, damaged audio, failed publication, missing references, legacy caches and overlapping releases. Preserve private evidence under `Edits/P3C-before`, `Edits/P3C-checks` and `Edits/P3C-after`.

**Recommendation.** Keep shared audio. Before considering 3D, weigh the measured 4.3–11.2 s source identification cost against the risk of stale recording identity. Retain full verification on registration, uncertainty, changes and final delivery.

### Package 3D recording identification

**Complete in `cccca98`.** The creator chose [B for both decisions](Design%20Decisions.md#30-package-3d-recording-identification). Use the [optional session](League%20Tools%20Guide.md#repeated-edits-in-one-session) for repeated revisions. Keep one-off commands for single operations. Both paths protect the recording through processing on supported Windows storage.

**Match #2 planning.** Wall times include application startup for each one-off command. Session commands are measured from submission until the next prompt. The session opened in 5.138 s including full verification. All ten analysis stages hit on each plan.

| Cached operation | 3C one-off (s) | 3D already open (s) |
| --- | ---: | ---: |
| Automatic, two runs | 9.518 / 8.952 | 4.264 / 3.951 |
| Original manual CSV | 11.680 | 5.634 |
| Same CSV with revised entry | 11.500 | 5.553 |

The four plans took 41.65 s separately and 24.54 s together including opening, saving 17.11 s (41%). Each protected identification took about 0.003 s including registration against 4.46–4.71 s for full identification. The four-plan session skipped three full SHA-256 reads after allowing for opening, about 20.23 GB of logical hashing work. OS caching remained enabled. Physical disk traffic and stall causes were unmeasured.

**Comparability.** The first valid automatic baseline stalled at 58.84 s wall with 16.69 s in preflight and 31.42 s validating cached video. Its plan matched. Use the two clean repeats for timing. An earlier archive with changed line endings invalidated the code cache and was stopped. The replacement retained the original 3C file bytes. Identification was faster than 3A and within 3C's range. These small samples support repeat use without guaranteeing timing on another recording.

**Equivalence.** Automatic and manual shots, events and protected ranges matched 3C. Editing the same CSV changed the first frame from 240 to 246 and kept every other shot. Draft and review reels for joins 1, 2 and 4 each lasted 18 seconds and matched 3C's encoded H.264 and AAC streams. Both passed QC without warnings. The earlier direct-render check had no microphone track setting. The session supplied track 2 and passed sampled microphone checks, accounting for the change in preview QC.

**Final export.** The session rehashed all 6,741,734,681 bytes in 4.56 s before the final command. The 23-shot final took 521.46 s against 496.41 s in 3C. Both started with no cached final video. The 3C run already had shared WAVs and 3D generated all 23. No final speedup established. The MP4 and encoded AAC were byte-identical to 3C. All 67,084 frames at 1080p60, audio sync and 11 icon and cue pairs passed. End black, initial silence and full-scale decoded audio warnings remained. Technical verification only, without a full watch or listen.

**Independent checks.** Windows allowed FFmpeg, FFprobe and child reads and blocked writes, replacement and parent renames. Tests covered existing writers, interruption and restart, restored timestamps, conflicting numbers, fallback, final mismatch, input reload and isolated speech and OCR workers. Both regression manifests passed (53 files). Cached cuts, events and protection matched 3C on both matches. Historical editorial discrepancies remain open. The benchmark snapshot preceded the one-off handle lifetime fix. A fresh tester confirmed the fix, passed all 139 unit tests, Ruff and the public path check, and repeated six real plans on the committed code. Automatic, original manual and revised manual plans matched on both paths. Session commands took 4.26, 5.77 and 5.68 s against 9.02, 10.79 and 10.68 s for separate launches. Each one-off hashed the source once. The full export was not repeated after the fix.

**Recommendation.** Keep sessions optional. A single operation still incurs full identification. Keep evidence private under `Edits/P3D-*`.

### Package 3E limited concurrency

**Closed by creator decision (option A).** Keep the production editor sequential and end the concurrency trials. The private prototype saved **13.47%** at the median, below the creator's [20% requirement](Design%20Decisions.md#31-package-3e-limited-concurrency). The launcher and production code are unchanged.

Each Match #2 plan used track 2, identical settings and models, automatic decisions, a separate registry and empty analysis caches. Runs were serial with at least 60 seconds between them. Wall time includes startup, full source identification and planning through process exit. Each run produced a usable review without cache hits. The OS file cache was left alone.

| Pair | First run | Sequential | Prototype | Time saved | Reduction |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Sequential | 340.47 s | 301.22 s | 39.25 s | 11.53% |
| 2 | Prototype | 349.32 s | 302.25 s | 47.07 s | 13.47% |
| 3 | Sequential | 364.34 s | 310.23 s | 54.11 s | 14.85% |

**Resource use.** The prototype spent roughly two minutes per run at or above 95% system CPU, compared with zero such samples in the measured baseline intervals. Peak committed memory for the process tree stayed near 2.17 GB. The 99th percentile delay of a 100 ms scheduling probe rose from about 16 ms to 17–18 ms. This cannot establish desktop responsiveness. System counters started about 40 s into the first baseline. Disk latency spiked in the second prototype and third baseline. All runs are included. The first pair also missed the target without comparable observed spikes.

**Independent checks.** All six plans matched exactly across 18 shots, 75,353 frames, 681 events and 19 protected ranges. Transcripts, words, retries and gameplay matched. The private copy passed 139 unit tests. Disposable tests covered failure of either worker, failure to launch the second worker, simulated interruption, source protection through cleanup, invalid audio, cache invalidation and sequential retry. No review appeared on failure. Physical console interruption and forced termination fallback remain unverified. This trial covered planning only. Keep code and evidence private under `Edits/P3E-*`.

### Longer term performance goals

Suggested performance goals for evaluation are fresh planning under five minutes, cached planning consistently under 15 seconds, a track change under three minutes and a draft below 700 MB on Match #2. These are estimates for discussion, not measured results or creator requirements.

Longer term, evaluate versioned render plans, reuse of verified complete exports, smaller video segments and reproducible audio finishing. For future timing comparisons, record storage stalls, response times and competing transfers where measurable. Flag affected runs and repeat under comparable conditions before attributing a slowdown to the editor.

### Match #3 editorial intervention baseline

**First comparison complete. Creator feedback received.** Match #3 was the first Smolder edit. The untouched video-only proposal and subsequent manual revisions are preserved privately outside review rotation. The automatic plan took 554.45 s and contained 14 shots. The review candidate contains 33 shots. It retained 79,079 of the original 89,500 proposed frames, restoring 9,403 frames and omitting 10,421. This measures overlap with a provisional edit. It cannot establish detector accuracy or creator approval.

The creator requested revisions as clips only. Review the ten excerpts for farming rhythm, jungle clears, speech endings and returns to action. Keep their local decisions separate from the original comparison. Wait for approval before applying these choices to a full edit or reporting final overlap.

Prioritise review of missed setup, continuation while dead, three detected level-ups omitted during selection, repeated transcription errors and component credit in purchase ranking. Keep the source, benchmark, intervention log and QC evidence private. The independent technical check passed. Audio was reviewed in blocks and picture review was sampled. A continuous audiovisual watch, approval and comparison against the approved timeline remain open. The elapsed editing window includes concurrent work and cannot establish active minutes by task. Apply the following procedure to any further revisions.

1. **Preserve the first proposal.** Before tuning or correcting the timeline, save the revision, settings, automatic plan, suggested CSV and review reports privately. Record duration, shot count and join count. Keep calibration corrections separate so their effect on the proposed cuts can be traced.
2. **Log each intervention.** Keep individual choices and reasons in the match's local `decisions.json`. In the local review notes, link each distinct issue to its source and edit times, how it was found, proposed correction and final outcome. Identify Codex corrections and creator feedback separately. Count one issue once across revisions, even when fixing it moves both sides of a join. Record dismissed warnings separately from accepted changes.
3. **Measure review effort.** Track active time spent searching footage, checking joins, making corrections and watching the final export. Report creator review time when available. Separate machine processing, storage stalls, waiting and unattended time. Avoid double-counting overlapping activity and mark unavailable timings as unknown.
4. **Compare the first and approved timelines.** Report unchanged, moved, added and removed boundaries at source-frame precision, total duration change and footage restored or omitted. Count missed gameplay events, clipped commentary or objective cues, pacing changes, transition errors and purchase corrections. Distinguish detector misses from detected events lost during selection and creative preferences. Include examples with source and edit timestamps.
5. **Review with the creator.** Have a fresh tester check the resulting timeline against confirmed decisions. Record checks that remain unverified, complete the full watch and listen, and ask for feedback on pacing and the longer lead when changing activities. Use this match as a baseline for future comparisons. One match cannot establish general editorial accuracy.

### Phase B implementation plan

**Registration status.** The creator confirmed that the Riot Developer Portal shows **Approved** for the existing video-only editor's personal application. The creator will ask Riot whether this covers the public GitHub repository and whether the proposed private recorder needs an amendment or separate registration. Keep B1 on hold pending clarification and creator approval. See [registration and scope](Design%20Decisions.md#22-phase-b-recorder-and-registration).

| Stage | Deliverable and checks |
| --- | --- |
| B1 · Investigate | In a controlled practice game, verify which Live Client Data API fields are events, sampled state or unavailable. Measure update cadence and latency. Exercise purchases, undos, cancelled recalls, deaths and farming. Review findings before finalising the schema. |
| B2 · Record | Start `League Recorder.cmd` manually once per session. Detect consecutive games, write separate private JSONL files, deduplicate events and preserve gaps across interruptions. Test recovery and overhead in practice before normal matches. |
| B3 · Associate | Match sessions to recordings using timing and shared gameplay evidence. Use the existing recording registry for permanent numbers. Test late starts, unmatched games and ambiguous candidates. Ask for confirmation when uncertain. |
| B4 · Synchronise | Estimate offset and drift from shared landmarks. Split across pauses and reconnects. Measure error on separate landmarks near the start, middle and end. Flag unreliable intervals and exclude events outside the recording. |
| B5 · Compare | Report agreements, conflicts and one-sided observations against independent labels. Measure gaps, timing error, CPU, memory, storage and OBS frame loss with and without collection. Verify identical video-only events, protections, cuts, joins and purchases with valid, absent or damaged telemetry. |

Use fresh independent testers for each implementation round. Keep comparisons private and separate from the editor. Combined detection remains in Phase C.

### Remaining audit work

Expand the findings into a configuration inventory as each detector moves. Record its input dimensions, coordinate system, thresholds, units, rationale, failure example and fallback. Trace each observation through planning, review and rendering.

- Extend the [configuration inventory](Design%20Decisions.md#18-shared-hud-profile-and-detector-defaults) with independently labelled accuracy and failure examples. Check resolution, HUD scale, aspect ratio, patch and champion-specific assumptions separately.
- For each proposed game field, document whether it is an event, a sampled value or unavailable. Check clock, KDA, deaths and respawns, inventory, gold, CS, levels, spells, objectives and game end. Verify actual payloads before claiming coverage. See [design decisions](Design%20Decisions.md#13-game-data-and-visual-evidence).
- The initial pipeline audit covered planning, timeline assembly, rendering, QC, pacing and review. Reproduce suspected failures independently. Trace duplicated editorial rules and repeated decoding before refactoring. Keep independent audit checks capable of catching planning mistakes.

### Validation across matches

Both current collections feature Ambessa. Keep them as regression examples. A suggested first sample is four to six more recordings covering familiar and unfamiliar champions, unusual ultimates or resources, different roles, patches, lengths and HUD settings. Use controlled practice footage for HUD scale, sales, undos, cooldowns and cancelled recalls. Include another champion before expanding 3C. Split calibration and evaluation by whole match so neighbouring frames cannot leak between sets.

| Question | Proposed measurement |
| --- | --- |
| Which events are missed or invented? | Label positives and quiet counterexamples independently. Set a matching tolerance per event in advance. Match observations one-to-one and report sample counts, false positives, misses, precision, recall and timing error by detector and match. |
| Does game data help? | Compare video alone and combined evidence on the same held-out recordings. Check a manually labelled sample, including disagreements. Test absent data, delayed samples, pauses, clock drift and reconnects. Require unchanged video-only behaviour when the extra file is missing. |
| Does a change improve an edit? | Count clipped reactions, lost plays, duplicate icons and unnecessary warnings. Record accepted corrections, review time and examples with source and edit timestamps. Keep the full watch-through. |
| What does it cost? | Compare cold and warm full-match time, peak memory, storage and render reuse on the same hardware. Profile redundant work before trying GPU acceleration. Report model usage only when measurable. |

### Reproducibility and project presentation

After the audit, prioritise a repeatable clean Windows setup with model checks, a small public end-to-end demonstration using synthetic or explicitly cleared inputs, and benchmark summaries with limitations. Keep the lightweight Ubuntu checks. Separate editor portability from CI coverage. Consider a CI badge and a release package once the documented install and demonstration are repeatable. A full GUI and additional launchers are lower priority.

For a portfolio, document the creator's design decisions, validation and implementation contributions accurately, including AI assistance. Use a reproducible failure and its fix to explain a trade-off. A small independently implemented and tested component would provide direct evidence of programming ability.

## Regression timeline confirmation

Match #1 clips 01–08 confirmed. The creator chose the level-three prediction as the gank entry and the first reset exit about one second after “too expensive”, before “But”. These replace the earlier draft timings for final review. Keep the historical fixture files and earlier validation results intact. Match #2 clips 01–13 confirmed. Clip 09 preview 2 is approved for wave clear, tower plates, enemy interaction and reaction pacing. For 3C protect every plate from the preceding hit until the gold starts fading just past its apex. The creator preferred clip 06 preview 2. For 3C, check that each entry precedes the cast and each kill has time to register. Keep attacks together when a cut would compromise either side. The 241.1–262 Pickaxe check uses a fixture-only return. The actual edit should return later. Omit all of clip 13. Keep the visible purchase example separate from this final timeline. Check the missed Hydra explanation at 770.96–776.42 and incomplete Clip 07 coverage at 923.817–941.183 on the cached Match #1 rough plan. Defer classification of rambling.

## Regression reporting checks

The creator prioritised reliable comparison reports before wider code changes. Missing joins, mismatched items, possible duplicate icons and absent visible-shop footage now produce explicit review rows. Public tests check expected totals and individual ranges. See the [case guide](Regression%20guide.md) for tolerances and the [tools guide](League%20Tools%20Guide.md#regression-timelines) for strict mode.

The first independent run passed 50 tests and 141 additional assertions. Match #2 passed all 38 checksum entries. Normal and strict comparisons produced identical reports with 26 covered, 23 review and 14 manual rows. The Pickaxe appeared once at edit 230.1 seconds. The old plan already had that join, so synthetic missing-join tests demonstrate the fix. Strict mode exited 1 on this historical plan and 0 on a clean comparison with manual checks. Initial lint found inconsistent import grouping across environments.

After explicitly grouping the regression import, a fresh retest passed all 50 tests without skips, the purchase cases, strict CLI checks and historical comparison. Ruff 0.17.8 passed locally and in a temporary public copy. The public path check accepted ruff.toml. The updated code has yet to run under hosted CI with its pinned Ruff version.

## Additional replay regression

Match #2 clip 14 supplements the original 21 confirmed timelines. The live plan protects the fight and explanation. Review zoom timing, landing visibility, captions and uninterrupted audio on a future render. Neither previous preview is the expected output.

## Public repository baseline

**Repository follow-up.** All 21 editorial decisions are confirmed. The [public setup](README.md), [case guide](Regression%20guide.md), synthetic timelines, indexed-path check and [Actions workflow](.github/workflows/public.yml) shipped in 66b9b17. The [first Ubuntu run](https://github.com/Shajeed695/League-Vids/actions/runs/52784280604) passed. Keep the acceptance criteria below for subsequent changes.

The first public-only Windows copy passed 47 tests with the local Python environment. Extending the reaction by one frame failed the positive comparison. A forced private JSON file failed the path check. Ruff found a pre-existing import grouping error in test_updates.py, now corrected. The checksum-verified Match #2 historical final comparison produced 26 covered, 23 review and 14 manual rows. These are individual checks on an older plan, not 63 independent clips.

Independent retest passed Ruff and all 47 tests without skips in clean Windows copies using both the editing environment and the pinned CI packages. The four public timeline and privacy tests also passed with site packages disabled. All 11 sampled private paths were ignored and a forced Review.md was rejected. A deliberate failure on a disposable hosted branch remains unverified.

1. **Public regression documentation and sanitised fixtures.** Document the purpose, expected behaviour and acceptance criteria for each case. Reuse the confirmed expectations in `LeagueTools/expectations.json`. Review example manifests, anonymised detector observations and benchmark summaries for personal details before including them.
2. **Private media safeguards.** Keep the local regression collections intact and ignored by default. Track only reviewed public files. Verify that video, audio, HUD and battlefield samples, transcripts, raw analysis caches and private edit decisions stay out of Git and CI artefacts.
3. **Reproducible synthetic tests.** Extend the existing tests with deterministic examples generated locally. Include positive cases and deliberate mistakes such as a missing kill, clipped reaction or duplicate purchase icon. Separate public unit and synthetic integration tests from local real-footage checks.
4. **GitHub Actions.** Run lint and the public tests on pushes and pull requests. Install only the required dependencies. Verify that a clean checkout passes without private recordings or local model caches and that a deliberately broken expectation fails CI.
5. **Repository README.** Explain the editing workflow, architecture, design trade-offs, installation, test commands and measured results. Give readers a short example they can reproduce. Distinguish what CI verifies from what still requires private footage and editorial review.

## Post-Match #2 implementation

| Phase | Implemented | Remaining review |
| --- | --- | --- |
| A · Planning and cues | Wave-based minimum, post-wave resets, same-screen straight cuts, death exit prompts and objective buffers | Confirm wave meeting, delayed jokes, safety and sound endings by ear and eye. |
| B · Purchases | Short skips, animation fit, new potion icons and independent trinket recognition | Ignore stack increases. Check uncertain swaps, tied spend, sales and obscured icons. |
| C · Calibration and audit | Per-match HUD samples, settings and catalogue checks, clickable review of omissions and joins on automatic and CSV plans | Verify champion, spells, patch and track identities. Audit results cannot establish intent. |
| D · Regression and farming | Frame comparisons for both collections, grouped CS changes and tower review prompts | All 21 editorial decisions confirmed. Measure generalisation on another champion before attempting exact cuts. |

## Status and baseline

| Work | Status | Evidence or next step |
| --- | --- | --- |
| Phase 1 — efficiency | Implemented and tested | Shared decoding, analysis caches, selective rendering, previews, benchmarks and persistent edit decisions. |
| Phase 2 — review and audio | Implemented and tested | Join review, export QC, word timestamps, League vocabulary, local transcription retries and optional stem editing. |
| Phases 1 and 2 on a full recording | Completed | Match #2 reached a rough cut and final MP4. See its local Usage.md for timings. |
| Phase 3A — detection and protection | Implemented and tested | See validation below. |
| Phase 3B — pacing and audio | Implemented and tested | Review prompts and conservative boundary protection. |
| Phase 3C — precision gameplay editing | Review assistance only | Evaluate attack timing and contested waves before expanding automation. |
| Phase 3D — advanced interpretation | Deferred | Revisit after more match evidence. |

“Approved for implementation” means the creator has requested that work. “Requires validation” means a specific claim still needs evidence. Move work to “implemented and tested” with the relevant revision, checks and limits.

The [Phase 1 and 2 release](https://github.com/Shajeed695/League-Vids/commit/ef5de11) passed 26 tests and lint. A 13-second review export from the Match #1 shop excerpt took 35.96 seconds cold and 7.40 seconds warm. All six analysis caches and both pairs of audio and video segments were reused. This measures one short local run. Whole-match speed and ChatGPT usage savings remain unknown.

## Phase 3A — gameplay detection and protection

Reuse existing analysis passes and caches where practical. Validate that the crops and sampling frequency actually capture each event. Save timestamps, supporting evidence and uncertainty for review. Protect likely substance without giving individual detectors permission to delete footage.

| Improvement | Expected reliability | Difficulty | Expected benefit | Intended use |
| --- | --- | --- | --- | --- |
| CS tracking | Very high | Low | Very high | Identify likely farming starts and last hits. |
| Gold tracking | Very high | Low | High | Cross-check shop spend, income and rewards. |
| Inventory and purchase verification | High | Medium | High | Reconcile gold with recipes and visible changes. |
| Summoner spell activation | High | Medium | Very high | Protect escapes, commitments and repositioning, especially Flash. |
| Kill feed changes | High | Medium | Very high | Detect fights continuing after death, multikills and picks before objectives. |
| Enemy champion health bars | High | Medium | Very high | Flag trades, dives, ganks, chases and pressure during farming. |
| Ability cooldowns | High for conventional icons | Medium | Medium overall | Give **confirmed R casts very high importance**. Treat basic casts as supporting evidence. |
| Connected gameplay protection | Medium–high | High | Very high | Extend protection through linked events, outcomes and reactions. Review uncertain links. |

## Phase 3B — pacing and audio

- Expand automatic boundaries near stable CS and level increases, with optional confirmed last-hit times. Preserve explicit overrides.
- Surface silent travel, death pauses over three seconds, exclamations, possible first reactions, delayed remarks and threats during death screens. Confirm the meaning, timing and safety by watching.
- Link checks to source playback and report edit positions. Suggest mic-only edits when verified stems permit them. Keep the mix untouched until a reviewer opts in.
- A HUD change can protect a sound tail without recognising a particular sound. Spectral matching is deferred pending labelled examples and false-positive checks.

## Phase 3C — precision gameplay editing

The [post-Match #2 guidelines](League%20Editing%20Guidelines.md) now specify first-attack wave entry. Evaluate longer lead-ins for changes of activity in a future edit before fixing any timing. The initial implementation groups CS readings and labels reasons to hold a sequence. Tower contacts, exact killing hits and safety still need manual verification. The table below describes the longer-term scope.

| Improvement | Expected reliability | Difficulty | Expected benefit | Initial behaviour |
| --- | --- | --- | --- | --- |
| Tower health tracking | Medium–high | Medium | High | Suggest first hits, final hits and likely destruction. |
| Wave clear and farming recognition | Medium–high | Medium | Very high | Group farm events and flag fast clears for continuous coverage. |
| Uncontested gameplay classification | Medium | High | Very high | Flag likely quiet stretches. Preserve uncertain cases. |
| Suggested farming and tower trims | Unmeasured | Depends on detectors | Fewer manual searches | Show candidate boundaries and rationale in review. |
| Gameplay confidence classification | Unmeasured | Depends on detectors | Prioritise review | Describe supporting and conflicting evidence using the decision log. |

Do not automatically shorten footage based on 3C. A suggested trim must leave the underlying cut plan unchanged until reviewed. Record accepted match-specific changes in the local edit folder.

## Phase 3D — advanced interpretation

| Improvement | Expected reliability | Difficulty | Expected benefit | Reason to wait |
| --- | --- | --- | --- | --- |
| Minimap champion tracking | Medium | High | High | Small overlapping portraits, pings, fog, camera indicators, clones and temporary disappearance complicate tracking. |
| Individual enemy identification | Medium | High | Medium | Skins, transformations, effects and overlapping models make identity harder than presence. |
| Champion-specific gameplay interpretation | Unmeasured | Unmeasured | Contextual decisions | Evaluate the need after testing simple configurable exceptions for R. |
| Full fight understanding | Low–medium | Very high | Very high | Detecting activity does not establish narrative importance. |
| Autonomous editorial decisions | Unmeasured | Unmeasured | Unproven | Keep humour, baiting, strategic farming, setup, failed plays and death-screen reactions under editorial judgment. |

## How to read the estimates

The original planning estimates for individual detections on a consistent HUD were very high (95–99%), high (85–95%), medium–high (75–90%), medium (60–80%) and low–medium (40–65%). These overlapping ranges are guesses. Small fixture checks cannot establish population accuracy. They are unsuitable as acceptance thresholds, probabilities for a particular event or estimates of editorial correctness. For example, detecting a feed change says nothing by itself about who was involved.

Expect the largest gains in finding fights without kills, ganks, escapes and farming sequences. Tower edits, purchases and death-screen continuity could also improve. The expected reduction in searching is greater than the expected reduction in final review time.

## Independent checks for the post-Match #2 update

Each phase had a separate fresh tester. After correcting the missing Vayne check and import ordering, the final independent retest passed all 43 unit tests and Ruff. Both local SHA256SUMS manifests passed (15 and 37 files). All 21 draft cases mapped to valid excerpt frames. Results use cached full-match analysis unless labelled as a new render or launcher test.

- **Planning.** Match #1 retained 21 ranges totalling 1,196.73 seconds, including the full 1340–1418 sequence. Match #2 retained 18 ranges totalling 1,255.89 seconds, including all 11 R and six Flash windows and the delayed line through 984.36. Controlled cases covered pre-wave resets, late reactions, internal death cuts, remote mandatory announcements, spawn exclusions, review of conditional events and manual sound ranges. Fresh recognition of unseen announcements and actual sound endings remain unverified.
- **Purchases.** All 38 comparable major joins in the historical Match #2 CSVs matched the previous selection. Exact sides of the 241.1–262 skip confirmed Pickaxe. A one-second gap qualified. A 97-frame destination suppressed the effect and 98 frames allowed it. All three trinket templates matched controlled tiles. The recorded Stealth Ward matched and unclear cooldown tiles abstained. A 3,600-tile trinket pass took 0.222 seconds excluding decoding, broader cache writes and exact seeks. A short review render showed the slide and return, with the supplied cue measured at 0.12 seconds. Subjective listening and a real free swap remain to check.
- **Audit.** The historical 23-shot cut stayed unchanged. Flags included the 403 and 944 sound risks, missed coverage and the Baron cue. Controlled omissions at both ends and internal gaps mapped to the expected edit positions. The tester identified a need for clearer catalogue provenance. The profile now supplies version, item count and path.
- **Timelines.** Both cached plans met the draft rough-coverage checks. The historical final triggered all three farming and level errors. The first check missed the second death follow-up. A new final-only window at 1051.66–1053.68 caught it on fresh retest alongside 668.6–670.2. The six observed gains at 720.5–727.5 triggered continuous review because of possible pressure. Verify attack timing and any mic-only solutions against the source.

**Isolated launcher.** On the 27-second Match #2 shop excerpt, cold and warm runs took 20.644 and 1.575 seconds. All seven analysis caches missed then hit, with identical plans. Three proxies had 54 frames each and the mic was within one frame of picture duration. The four-track profile showed 254 eligible catalogue entries for 16.24.1. A deliberately mismatched catalogue failed. Pacing off preserved shots and a manual CSV produced [0,186) and [1440,1614) with the hidden Pickaxe. A synthetic comparison rendered the same sequence with and without effects. The internal death-screen shots matched frame for frame. The return from death showed a pullback that settled before the end of the shot. These short tests cannot predict whole-match throughput or ChatGPT usage.

## Earlier Phase 3A and 3B validation

The first pass missed three gold readings in twelve samples, confused scoreboard and feed activity, timed a staged Q late and duplicated one death reaction. Splitting joined digits, checking portrait edges and badge colour, linking a recast countdown and merging duplicate death evidence resolved those cases. A second set exposed a conflicting CS digit template. Removing it and adding a template uniqueness test resolved both sets.

- The latest full HUD scan matched CS and gold at all 24 sampled times per counter. Both sets informed fixes. They are regression evidence, not an independent estimate for a new game. Count abstentions as misses. Repeat with unseen footage before claiming general accuracy.
- Sampled D Flash at 97, F at 105, W at 446, E at 446.5, Q at 447 and R at 465 and 937.5 matched visible countdown onsets within the required 1.5 seconds. No cast occurred at zero health. The enemy and feed checks flagged the fight near 972. The 600–614 interval had a real airborne enemy at 610 and no false feed or enemy flags after fixes. A remote feed change alone left the controlled plan unchanged.
- The reaction checks found the longer lines at 661.36 and 1048.90 only once after exclamations. The remark after the kill at 972 had a one-second lead. Controlled checks excluded short pauses, ongoing combat, busy mic audio, unverified mix edits and speech overlap. Manual CSV and explicit skips retained precedence.
- A separate 20-second launcher run from source 934–954 took 20.469 seconds cold and 1.923 warm on the initial build. The proxies aligned, the warm plan matched, disabling pacing preserved cuts and a manual CSV reproduced exact frames. These timings include analysis on a short excerpt with transcription retries off. No new full edit or audiovisual watch was requested.

The final planner retest passed 36 unit tests, lint and the cached Match #1 continuity checks. All 15 regression checksums matched. On Match #2, the plan retained 19 ranges totalling 20:51.19. All 11 detected R and six Flash windows survived. The 403 and 943.5 level gains had at least a second of tail. The 972 kill and delayed joke remained together through 984.36. Explicitly skipping 980–981 still removed that second. The 20 review prompts included no travel candidates because protected play already filled the budget. Inspect long connected ranges manually. This result does not demonstrate travel recall on real matches.

## Repeatable acceptance checks

- Run the unit and lint commands in the tools guide. Use a separate project copy and registry for launcher tests. Require aligned proxy counts within one sample, mic duration within one video frame, a gameplay cache miss after a detector change followed by a hit, identical warm plans, unchanged shots with pacing disabled and exact manual CSV frames.
- Compare visible CS and current gold against gameplay.json at source seconds 30, 100, 200, 300, 450, 600, 750, 900, 1050, 1200, 1350, 1500 and separately 60, 150, 250, 350, 500, 650, 800, 950, 1100, 1250, 1400, 1600. Require at least 11 of 12 exact per counter in each set. Repeat the spell, travel and fight checks above. Require the feed and enemy cues within three seconds of 972. Inspect every emitted R and Flash window for full protection even with a one-second target.
- For the two deaths, require exactly one reaction candidate within three seconds of each first longer remark, with the exclamations separate. Verify the delayed joke survives with its lead. At the 943.5 level change, require a second or more of retained tail and an advisory warning on the old 944 cut. Test loud audio, active fights, mixed tracks and overlapping commentary. A travel prompt fails if it overlaps protected time, combat or speech. Unrelated safe suggestions elsewhere should remain available.

## Validation plan

Follow the [independent testing procedure](AGENTS.md#independent-testing). Define expected events and tolerances before running each test. Use a fresh tester for each round and report unverified cases explicitly.

1. **Controlled checks.** Pair each positive case with a counterexample from [Design Decisions](Design%20Decisions.md). Verify timestamps, correct classification, protected coverage and absence of unintended cuts. Include false cooldowns, a fight without a kill, a distant kill, a visible purchase, a camera pan away from a tower and a contested wave. Compare automatic plans with advisory suggestions enabled and disabled. Suggestions alone must leave identical retained ranges.
2. **Match #1 regression.** Verify checksums in the [local collection](Regression/Match%20%231/README.md). Use the eight excerpts for detection and source-frame offsets for timestamps. Use the saved JSON for full-match planner comparisons. Old cached data cannot validate new visual detectors. Check first wave at 03:40, Fiddlesticks gank around 05:30, first recall through the natural pause after “too expensive” around 06:19, the first reaction through “that was just ego” near 10:42 with the two follow-ups omitted in the final, the hidden Profane Hydra purchase near 13:00 and the three Clip 08 sections from the current expectations file. Verify Clip 07 opens on Tryndamere before the joke. Check a visible purchase suppresses both icon and cue.
3. **Match #2 field validation.** Manually mark events and must-keep ranges in the full source, including quiet stretches and fights without kills. Compare those labels against the existing planner and the proposed one. Record missed and falsely detected fights, missed and misclassified purchases, correctly identified farming sequences, false trim suggestions and any important footage removed. Inspect all gaps, reactions and joins. Compare cold and warm stage times, cache reuse, storage, review workload, manual corrections and rough duration. Report counts and sample sizes per detector. Leave unreliable signals advisory.

Before expanding automatic behaviour, review the evidence with the creator. One recording cannot establish reliability across champions, patches and HUD layouts.
