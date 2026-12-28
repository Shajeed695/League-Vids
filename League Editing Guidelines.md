# League of Legends editing guide

**Goal** — Turn one roughly 30-minute OBS recording into a YouTube episode around 15 minutes long. Keep the match chronological and let the player's voice carry the humor. A viewer should understand what you tried, how it went and why you made the next decision.

## What the reference does

These observations come from sampling [the supplied reference](References/bausffs%20reference%20video.mp4) (12:41). Times below refer to the video player, not the in-game clock. The channel rules below take priority over the reference and any automated suggestions.

| Reference time | What happens | How to use it |
| --- | --- | --- |
| 00:01–00:52 | A Nexus fight leads into a defeat screen, client commentary, full-screen facecam reactions and a brief branded sting. The main match follows. | Use this structure only if a separate intro is requested. The default opening is the first wave or earlier action. |
| 01:05–02:10 | The lane is easy to read. The viewer sees the wave, tower pressure, health bars and pings. | Establish the matchup and show the positioning that creates a trade. Keep the full HUD visible. |
| 06:30–07:10 | Roughly 40 seconds of screen time takes the game clock from 12:50 to 14:44, passing 13:38 at 06:50. | Let an exchange play out, then jump ahead decisively. Avoid cutting every few seconds to meet a fixed pace. |
| 11:38–11:42 | The player is dead, but the camera follows the fight near the base. | Keep spectating when the result still hangs in the balance. Grayscale alone is a poor reason to cut. |
| 12:15–12:40 | The Nexus falls, the player reacts over the client and results, then an end card appears for roughly ten seconds. | Deliver the outcome and last reaction. Use an end card only if channel artwork is available. |

## Opening and early lane

1. **Start at 01:00 on the in-game clock**, when the first waves meet in lane. Verify the minions on screen because the recording may start well before the match. Skip loading, fountain commentary and teasers by default.
2. **If action happens earlier**, start a few seconds before it begins. Include the positioning or call that sets it up. Continue into lane under the same early-game rules.
3. **Preserve the first few minutes.** Default to continuous footage. Most trims should remove only 1–2 seconds, with a few seconds at most. Avoid stacking small cuts to skip a longer stretch. Only make a large early cut if the creator explicitly requests it.
4. **Wait for the first completed recall or first death, whichever happens first, and the end of the player's reaction** before allowing larger cuts. A cancelled recall doesn't count. If a connected play is still unfolding, stay with it.

## Fights and larger cuts

- **Keep every fight the player participates in**, including routine kills, mistakes and unsuccessful chases. Start a few seconds before commitment, earlier if a bush setup, flank or prediction matters. Keep the engage, chase, kill or escape, consequences and reaction together at normal speed.
- **Follow connected plays continuously.** If a pick leads directly into an objective, stay through the objective and reset. A death, a camera move or a quiet stretch during a chase is not a cut point by itself.
- **Ambessa example, around 10:30 in the previous edit.** Keep one uninterrupted sequence from waiting in the bot bush through the Katarina chase and kill, the team's Baron take and the recall after Baron. Never jump straight from the chase to Baron.
- Once larger cuts are allowed, trim uneventful travel, repeated farming, shopping and respawn waits between plays. Preserve explanations, jokes and reactions. Let the episode run longer than 15 minutes when a complete play needs the time.
- **Small trims** use straight cuts without effects. **Every major time jump** gets a brief visual transition, such as a quick shake, including jumps out of death screens or recalls. Settle the picture before the next important input. A missing sound never prevents a visual transition.

## Purchase pop-ups after major cuts

Compare the last retained frame before each big cut with the first frame after it. Review the skipped shop footage. **Only purchases hidden by the cut qualify.** If the audience saw the purchase during a reaction, omit both the pop-up and the sound for that item. If a second item was bought during the skip, consider only that new purchase. Ignore cooldown overlays and slot moves. When gameplay resumes, briefly pop **one item icon** above the inventory, aligned with its lower-left edge. Keep the slots readable. Sync the supplied shop purchase sound to the icon's appearance.

1. A newly completed **legendary item** always wins over components, even if its combine cost was lower. Examples include Trinity Force and Voltaic Cyclosword.
2. If no legendary was completed, show the component that cost the most **during this shop visit**. Compare the actual gold paid for each purchase after crediting parts already owned. Check the shop or gold changes in the recording. Ignore full catalogue prices, prior spending, slot moves and undone purchases.

| Before and after the cut | Show | Reason |
| --- | --- | --- |
| Pickaxe upgraded to Brutalizer for 462 gold, plus Tiamat for 1,200 | Tiamat | It cost more on this visit. |
| Brutalizer and Tiamat combined into Profane Hydra for 513 gold, plus another Brutalizer for 1,337 | Profane Hydra | A completed legendary takes priority. |

These example costs illustrate the rule. Use the prices in the recorded match.

## Audio sources

- Keep the original gameplay and commentary. **Only add music or sound effects the creator supplied in the project folder for editing.** Do not generate, download, extract from the reference or reuse previously generated audio. This includes risers, transition effects and shop sounds.
- If a needed sound is missing, leave it out, finish the visual edit and tell the creator which sound was missing and where it was intended. Keep purchase pop-ups even without the shop sound.

## Picture, sound and text

- Default to full-screen gameplay at normal speed and clean straight cuts. Keep the minimap, ability bar, score and kill feed readable. Return to full frame before the next input that matters.
- The reference has a facecam and chat overlay. The sampled OBS gameplay has neither streamer overlay. Let the voice and in-game camera carry reactions. A brief crop on a ping, missed skill or sliver of health is enough when viewers might otherwise miss the joke.
- Leave out routine replays, repeated sound effects, meme inserts and continuous animated subtitles. Use a short caption only when it clarifies an important line. Verify champion names and slang by ear. Keep text clear of the fight and HUD.
- Use the recorded mix as the starting point. Preserve voice, pings and impact sounds together. Cut in speech gaps and use short audio fades at rough joins. Avoid overlapping two sets of combat sounds. Keep speech clear during loud fights.
- Whisper provides search markers. Check the actual footage before cutting. Silence can contain the best play, and a loud reaction can start after death.

## Delivery check

- [ ] Verify the first wave or earlier action, the first recall or death, and the complete reaction against the raw recording.
- [ ] Compare all player fights with the source. Check every chase, kill, escape and linked objective for missing footage.
- [ ] Check both sides of every large cut for the transition, purchases, item priority and supplied sound. Keep small cuts clean.
- [ ] Confirm the creator supplied each added audio asset. Report any missing sounds.
- [ ] The pick, turning point and match result are understandable on a first watch.
- [ ] No clipped words, doubled reactions, abrupt volume changes or unexplained jumps in the middle of a play.
- [ ] No stray desktop frames, OBS windows, notifications or private client messages. Inspect both ends frame by frame.
- [ ] Export a new 1920 × 1080, 60 fps H.264 MP4 with 48 kHz stereo AAC. Preserve the original. The 720p reference sets the style, not the output size.
- [ ] Play the exported opening, loudest fight and ending. Check sync, HUD readability and the last frame.

