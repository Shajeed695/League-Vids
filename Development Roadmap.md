# Development roadmap

**Next decision** — Whether to implement Phase 3A and an advisory version of 3B before editing Match #2. Both are recommendations under discussion. The current request covers documentation only. Phase 3C is deferred.

The goal is to preserve more meaningful gameplay while reducing time spent searching through raw footage. Extra local processing may be worthwhile if it reduces manual searching and repeated AI inspection. Measure both costs. Keep the full editorial watch-through.

Read [Design Decisions](Design%20Decisions.md) for the proposed weights, timing, champion exceptions and examples. The [editing guidelines](League%20Editing%20Guidelines.md) define the desired result. The [tools guide](League%20Tools%20Guide.md) describes what runs today.

## Status and baseline

| Work | Status | Evidence or next step |
| --- | --- | --- |
| Phase 1 — efficiency | Implemented and tested | Shared decoding, analysis caches, selective rendering, previews, benchmarks and persistent edit decisions. |
| Phase 2 — review and audio | Implemented and tested | Join review, export QC, word timestamps, League vocabulary, local transcription retries and optional stem editing. |
| Full recording with Phases 1 and 2 | Requires validation | Run on the next authorised complete recording. The original Match #1 footage is gone. |
| Phase 3A — detection and protection | Under discussion | Proposed first implementation. Test the detectors separately before relying on them for protection. |
| Phase 3B — farming and objectives | Under discussion | Proposed alongside 3A. Start with review suggestions only. |
| Phase 3C — advanced interpretation | Deferred | Revisit after Match #2 and evidence of remaining errors. |

“Approved for implementation” means the creator has requested that work. “Requires validation” means a specific claim still needs evidence. Move work to “implemented and tested” with the relevant revision, checks and limits.

The [Phase 1 and 2 release](https://github.com/Shajeed695/League-Vids/commit/ef5de11) passed 26 tests and lint. A 13-second review export from the Match #1 shop excerpt took 35.96 seconds cold and 7.40 seconds warm. All six analysis caches and both pairs of audio and video segments were reused. This measures one short local run. Whole-match speed and ChatGPT usage savings remain unknown.

Today the planner uses KDA, health drops, inferred recalls, respawns, objective announcements and speech. Some kills and assists already link to objectives and recalls. Inventory recognition already compares boundary frames and estimates spend from recipes. Phase 3 extends these features. Its proposed weights are absent from the current planner.

## Phase 3A — proposed before Match #2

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

## Phase 3B — proposed advisory features

| Improvement | Expected reliability | Difficulty | Expected benefit | Initial behaviour |
| --- | --- | --- | --- | --- |
| Tower health tracking | Medium–high | Medium | High | Suggest first hits, final hits and likely destruction. |
| Wave clear and farming recognition | Medium–high | Medium | Very high | Group farm events and flag fast clears for continuous coverage. |
| Uncontested gameplay classification | Medium | High | Very high | Flag likely quiet stretches. Preserve uncertain cases. |
| Suggested farming and tower trims | Unmeasured | Depends on detectors | Fewer manual searches | Show candidate boundaries and rationale in review. |
| Gameplay confidence classification | Unmeasured | Depends on detectors | Prioritise review | Describe supporting and conflicting evidence using the decision log. |

Do not automatically shorten footage based on 3B. A suggested trim must leave the underlying cut plan unchanged until reviewed. Record accepted match-specific changes in the local edit folder.

## Phase 3C — deferred

| Improvement | Expected reliability | Difficulty | Expected benefit | Reason to wait |
| --- | --- | --- | --- | --- |
| Minimap champion tracking | Medium | High | High | Small overlapping portraits, pings, fog, camera indicators, clones and temporary disappearance complicate tracking. |
| Individual enemy identification | Medium | High | Medium | Skins, transformations, effects and overlapping models make identity harder than presence. |
| Champion-specific gameplay interpretation | Unmeasured | Unmeasured | Contextual decisions | Evaluate the need after testing simple configurable exceptions for R. |
| Full fight understanding | Low–medium | Very high | Very high | Detecting activity does not establish narrative importance. |
| Autonomous editorial decisions | Unmeasured | Unmeasured | Unproven | Keep humour, baiting, strategic farming, setup, failed plays and death-screen reactions under editorial judgment. |

## How to read the estimates

The original planning estimates for individual detections on a consistent HUD were very high (95–99%), high (85–95%), medium–high (75–90%), medium (60–80%) and low–medium (40–65%). These overlapping ranges are guesses. No Phase 3 accuracy study has been run. They are unsuitable as acceptance thresholds, probabilities for a particular event or estimates of editorial correctness. For example, detecting a feed change says nothing by itself about who was involved.

Expect the largest gains in finding fights without kills, ganks, escapes and farming sequences. Tower edits, purchases and death-screen continuity could also improve. The expected reduction in searching is greater than the expected reduction in final review time.

## Validation plan

Follow the [independent testing procedure](AGENTS.md#independent-testing). Define expected events and tolerances before running each test. Use a fresh tester for each round and report unverified cases explicitly.

1. **Controlled checks.** Pair each positive case with a counterexample from [Design Decisions](Design%20Decisions.md). Verify timestamps, correct classification, protected coverage and absence of unintended cuts. Include false cooldowns, a fight without a kill, a distant kill, a visible purchase, a camera pan away from a tower and a contested wave. Compare automatic plans with advisory suggestions enabled and disabled. Suggestions alone must leave identical retained ranges.
2. **Match #1 regression.** Verify checksums in the [local collection](Regression/Match%20%231/README.md). Use the eight excerpts for detection and source-frame offsets for timestamps. Use the saved JSON for full-match planner comparisons. Old cached data cannot validate new visual detectors. Check first wave at 03:40, Fiddlesticks gank around 05:30, first recall and reaction through about 06:21, both halves of the Zilean explanation at 10:40–10:56, the hidden Profane Hydra purchase near 13:00 and uninterrupted bot bush → Katarina kill → Baron → recall at 22:20–23:38. Check a visible purchase suppresses both icon and cue.
3. **Match #2 field validation, when authorised.** Manually mark events and must-keep ranges in the full source, including quiet stretches and fights without kills. Compare those labels against the existing planner and the proposed one. Record missed and falsely detected fights, missed and misclassified purchases, correctly identified farming sequences, false trim suggestions and any important footage removed. Inspect all gaps, reactions and joins. Compare cold and warm stage times, cache reuse, storage, review workload, manual corrections and rough duration. Report counts and sample sizes per detector. Leave unreliable signals advisory.

Before expanding automatic behaviour, review the evidence with the creator. One recording cannot establish reliability across champions, patches and HUD layouts.
