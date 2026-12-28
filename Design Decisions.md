# Design decisions

This log records project-wide reasoning and open questions. See the [roadmap](Development%20Roadmap.md) for status and validation. Save individual match choices in the local `decisions.json`. When a decision changes, record what replaced it and why.

## 1. Preserve substance when evidence is incomplete

**Established editing preference.** Keep the setup, commitment, consequence and reaction of every player fight, including misses and failed escapes. Allow roughly 20 minutes for a rough cut and aim for about 15 minutes after review. A connected play may run past the budget. Protect early lane, complete thoughts and meaningful gameplay as specified in the [editing guidelines](League%20Editing%20Guidelines.md).

**Proposed Phase 3 policy.** When unsure, keep more and flag the passage. An extra minute in a rough cut is easier to review than a missing fight is to discover. Preserve the distinction between three questions.

1. Did the event happen? For example, was R cast or temporarily disabled?
2. How much does the event matter to the edit? A missed ultimate can still be entertaining.
3. What footage belongs with it? An isolated cast and the start of a long chase need different boundaries.

## 2. Give ultimate casts very high editorial importance

**Creator preference.** Give the R slot very high weighting. For most champions it signals action with an enemy. Even outside combat, an ultimate can make a fast wave clear, escape, objective steal or questionable play worth showing.

**Proposed default, awaiting approval and testing.** Give a confirmed conventional R cast **95/100**, equal to Flash. Either event alone can protect the surrounding footage, even at full health with no KDA change, visible enemy or other combat signal. A missed cast still counts. These numbers rank editorial importance. No rule for adding scores or applying a global cut threshold has been agreed.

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

### Proposed protection windows

Times are seconds on either side of the activation in the source. Use these as initial coverage for isolated events. Extend earlier for setup and later for a connected outcome, speech or reaction. Clamp to available footage. Never shorten a longer protected sequence to fit these windows.

| Activation | Before | After |
| --- | ---: | ---: |
| R | 8 | 6 |
| Flash | 10 | 8 |
| Ignite | 8 | 10 |
| Ghost | 8 | 15 |
| Teleport | 5 | 12 |
| Cleanse | 8 | 8 |

Track Exhaust and other summoners too. Their specific timing windows remain open. A full-health Flash away from a gank is a key test because health and KDA can stay unchanged.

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

**Proposed champion overrides.** Put exceptions in configuration so tuning a champion does not require rewriting detection. These are candidates for testing. No reduced score, override schema or automatic champion recogniser has been approved.

| Champion | Treatment to evaluate |
| --- | --- |
| Ambessa, Zeri | Keep conventional R weighting. Ambessa also dashes and uses basic abilities while farming. |
| Jayce, Nidalee, Elise | Form switches are frequent. Require more context before protecting every switch. |
| Udyr | Treat R as a stance and consider other combat evidence. |
| Karma | Empowerment can occur frequently. Check the ensuing ability and context. |
| Kassadin | Distinguish routine movement from engagement or escape. |
| Kog’Maw | Group repeated poke casts and look for connected action. |

The limited override proposal is separate from the broader champion-specific interpretation deferred to Phase 3C.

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

**Proposed extension of existing protection.** Link overlapping activity when there is evidence of a common play. Keep quiet intervals during setup, pursuit and spectating when the outcome is unresolved. Err toward a longer rough cut if linkage is unclear, and flag weak links so unrelated events do not turn into long chains.

- Match #1 regression case — bot bush → enemy appears → abilities → Katarina chase and kill → movement to Baron → Baron secured → recall. Preserve the entire sequence.
- Farming → enemy gank → escape → reaction.
- Recall → purchase → Teleport → fight.
- Teamfight → death → spectating → reaction.
- Kill → wave clear → tower destruction → recall.
- Engagement → disengagement → re-engagement.

Protection and transition choice remain independent. A death or recall does not itself require a visual transition. Apply the established transition rules only if the edit actually skips qualifying reset time.

## 5. Suggest farming trims without applying them

**Phase 3B proposal.** Combine CS, gold, ability use, health, enemy presence, nearby towers and commentary. Review candidate trims only after early-lane protection ends. Give short clears continuous coverage. The proposed **three-second** fast-clear threshold is a trial value for the creator’s “couple of seconds” preference.

For a longer quiet push, show the approach, first hits, last minions, move onto tower, first tower hits and result. If the tower survives, keep the player's final hit and departure. Use the same rhythm for camps and neutral objectives. Suggest straight cuts in repetitive middles only.

| Example game time | Suggested treatment |
| --- | --- |
| 12:00–12:02 | Keep the approach and first minions. |
| 12:06 | Review the repetitive middle of the clear. |
| 12:10–12:12 | Keep the last minion and first tower hit. |
| 12:20 | Review repetitive tower attacks. |
| 12:28–12:30 | Keep destruction and departure. |

Retain the continuous sequence when enemies intervene, the player takes damage, pressure affects a decision, meaningful commentary needs the time, a fight leads into the objective, or a wave leads into combat. A confirmed conventional ultimate used to clear a wave also protects that clear. When uncertain, preserve the footage and show the reviewer the surrounding context.

## 6. Decisions still open

Before enabling these proposals, settle the confirmation thresholds, sampling needs, champion overrides, how evidence is combined, maximum gaps for linking events and acceptable false-positive rates. Use the [validation plan](Development%20Roadmap.md#validation-plan) to measure errors and extra processing time. Leave low-performing detectors advisory. Continue to review entertainment value, intent, pacing, reactions and callbacks personally.
