# Regression guide

[Confirmed expectations](LeagueTools/expectations.json) give the exact source times and listening notes. [Synthetic shots](LeagueTools/test_public.py) supply a separate candidate cut list for each match. The public suite compares them without opening a recording. Its dummy filenames and broad time bounds carry no information about real excerpt boundaries.

At 60 fps, round each source time to the nearest frame. Include the first frame and exclude the end frame of each shot. Each **keep** range must fit in one shot. **Entry** allows both endpoints for the opening frame. **Plain** prohibits effects on internal skips. **Omit** checks picture overlap in final mode.

Each purchase rule produces one row. Read its reason alongside the source frames and edit time.

| Rule | Covered | Review |
| --- | --- | --- |
| `popup` | A positive gap matches both expected boundaries within one frame and the incoming shot has the expected item. | The join or icon is missing, the item differs, or the same item appears again on a later return inside the excerpt. |
| `no_popup` | The plan retains footage in the window and no icon is attached to a cut leaving within its bounds. | The whole window is missing or an icon appears at a cut leaving within the window, including either endpoint. |

The visible-shop test uses a separate synthetic plan. Verify actual purchase visibility and possible repeat purchases by watching the footage. The Pickaxe join is a fixture check even in final mode. An intentionally later episode return will need review.

The tables describe editorial acceptance. A covered frame range still needs the listening or picture check in the last column.

## Match 1

| Case | Timeline requirement | Check on private footage |
| --- | --- | --- |
| 01 Wave | Enter before the waves meet and hold lane | Keep the quick scoreboard view. |
| 02 Gank | Drop the preamble and keep the prediction through the gank | The level-three prediction sets up the payoff. |
| 03 First reset | End after the cost remark and before the next thought | Allow about a second of air and avoid repeating visible purchases. |
| 04 Zilean | Keep repeated stun reactions through the ego remark | Both later reactions should be gone. |
| 05 Shop | Keep the play and Hydra explanation, then hide the purchase | Check the recall effect, Hydra icon and cue together. |
| 06 Death | Shorten the pause with a plain cut and end after the misplay remark | Listen for the quiet opening line on the mixed track. |
| 07 Return | Start on Tryndamere and stay through the return | The camera setup should precede the joke. |
| 08 Baron | Keep three sections with two straight cuts | Hear the combo, last hits, full Baron cue and recall remark. |

## Match 2

| Case | Timeline requirement | Check on private footage |
| --- | --- | --- |
| 01 Early | Open before the pre-wave attack and stay continuous | Verify the attack setup. |
| 02 Summoners | Keep lane through the last Ignite reaction | Listen for both repetitions of each remark despite transcription gaps. |
| 03 Shop | Leave after the recall groan | The 262-second return tests the hidden Pickaxe only. Resume later in an episode. |
| 04 Wave | Keep the last minion through the upgrade | Hear both level sounds finish. |
| 05 Abilities | Enter before the cast and hold through R | Keep humming unless the mix conflicts. |
| 06 Tower to wave | Keep the first two kills together, then shorten waits | Check Q2 starts intact and each kill registers. |
| 07 Travel | Hold the rune explanation across the camera pan | Follow the sentence beyond the excerpt. |
| 08 Reaction | Hold both exclamations and the damage remark | Preserve pauses and leave before analysis. |
| 09 Push | Use straight cuts between rewards and continuous footage through danger | Check both plate payouts at the start of the gold fade, then Comet and the reaction. |
| 10 Level | Keep the clear, level and turret announcement | Leave before the Herald vote. |
| 11 Joke | Keep setup through safety and cut the wait before the joke | Allow breathing room after delivery. |
| 12 Vayne | Hold the fight, false start and reaction | Leave before the follow-up. Save the effect for respawn. |
| 13 Visible shop | Omit all 19 seconds in the final | Separately retain the shop for a suppression test. A visible upgrade gets no duplicate icon. |
| 14 Replay supplement | Keep the live fight and explanation continuous | At half speed, widen before landing to show both champions. Check clean captions and uninterrupted live audio. |

## Reproduce a discrepancy

Run the [public tests](README.md#run-the-public-checks). In a disposable checkout extend the Match 2 reaction end in expectations.json from 665.5 to 665.52. The candidate now falls one frame short. The positive comparison must fail with a review row for 08-reaction. Restore the original expectation after the experiment.

For private validation use the [checksum and comparison commands](League%20Tools%20Guide.md#regression-timelines). Inspect each review row at its source and edit times. Verify mic-only changes by ear. Historical plans contain known errors and serve as comparison inputs. Keep recordings, manifests, transcripts, detector dumps, screenshots and edit decisions local.
