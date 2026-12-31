# League editing tools

Drag one recording onto **League Edit.cmd**. The output is **Edits/League/Match #N/Match #N.mp4**. The editor uses local analysis, FFmpeg and a cached Riot item catalog. It never publishes a video. The first run takes longer because it creates analysis files. Leave several GB free for temporary video and audio files.

## Match numbers

Use one permanent number per recording. Match #1 is Ambessa. Use `Regression/Match #N/` for clips from one match and `Edits/League/Match #N/Match #N.mp4` for its edit. Use that same number for any other single-match folder. Encode the space and hash as %20%23 in Markdown links.

Keep `matches.sqlite3` in the project root even after deleting footage. This local index is created on first use. Back it up when moving computers. The launcher prints the assigned number. Ordinary OBS filenames get the next number, starting at 2. Identical file contents keep the same number across renames. Changed bytes count as a different recording. An explicit filename such as `Match #2.mp4` requests that number and conflicts are rejected. Register the recording before creating its clip folder. Existing numbered folders reserve their numbers.

## Review first

To inspect the proposed cuts before encoding, run this from PowerShell in the League Vids folder.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\run.py "Raw Footage\OBS recording.mp4" --plan-only
~~~

Open **Review.html** locally for a risk-sorted view of every join. Use **Review.md** for commentary, jump times, purchases, missing sounds and detected events. **plan.json** lists frame ranges, protected intervals and HUD events. **suggested.csv** holds editable source ranges. The first frame is included and the last is excluded. Follow the [channel guidelines](League%20Editing%20Guidelines.md) and watch the result before publishing. Check the first wave, reactions, chases, shop changes and last frames for the desktop. Automatic recognition can miss a fight without significant damage or a score change.

Use the links in the match folder's **Review.html**. The active set lives in `review-revisions/<id>/` and includes a checksum manifest in `revision.json`. The previous successful review stays available for comparison. Older loose copies of generated reports in the match folder may be obsolete. Archive a revision outside `review-revisions` before it rotates out. Keep the initial Match #3 proposal separately with its settings and decisions.

For a manual edit, copy the linked suggested.csv to mine.csv in the match folder, adjust start and end in source seconds and run the following command. Manual rows replace automatic selection. The renderer recalculates transitions and purchases. No project file is generated.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\run.py "Raw Footage\OBS recording.mp4" "Edits\League\Match #2\mine.csv"
~~~

Reruns replace the review files and, after successful verification, the numbered MP4. Save copies you want to keep. Use the same original file to resume an edit.

### Repeated edits in one session

For several passes on a finished recording, open a session from the project folder. Drag and drop and the one-off commands still work.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\run.py "Raw Footage\OBS recording.mp4" --session
~~~

Opening verifies the entire file and registers its match number. Wait for the **edit>** prompt before each command. Use the number printed by the launcher in place of 2.

| Command | Result |
| --- | --- |
| `plan` | Build an automatic review without exporting. |
| `plan "Edits\League\Match #2\mine.csv"` | Review the current manual cuts. |
| `draft "Edits\League\Match #2\mine.csv"` | Export a draft. |
| `review "Edits\League\Match #2\mine.csv" --joins 1 2 4` | Preview three joins. Omit the joins option for a full review. |
| `final "Edits\League\Match #2\mine.csv"` | Verify the full recording again and export the final MP4. |
| `exit` | Close the session and release the recording. |

**Include the CSV on every manual command.** Omitting it selects automatic cuts again. Each command rereads settings, decisions and any CSV, runs preflight and updates the review. Change inputs only between commands. A failed preflight stops the session. Correct the reported input and reopen it.

On a supported local Windows NTFS drive, the editor blocks writes and replacement for the duration of a session or one-off operation. Moving or renaming the recording or its parent folders can be blocked until exit. Finish recording in OBS first. A restart always verifies the source again. If protection is unavailable, the session reports why and checks the full file before each operation and before publishing its results. One-off commands may be faster in that case. If the source changes, stop and check it before continuing.

The match's `benchmarks.jsonl` separates `session_open`, per-command `identify`, any additional `source_recheck` and `pipeline` times. Bytes avoided estimate skipped hashing work. They do not measure physical disk reads. MP4 verification remains separate.

### Validation and recovery

The launcher registers the recording, then checks the 16:9 60 fps source, required audio tracks, settings, decisions, local models, item catalogue and any manual CSV before analysis. If validation fails, correct the named input and run the same command again. Registration may already have assigned a match number. A previous review or MP4 can still be present after a failed run.

Use one **start** and one **end** column. Extra columns such as notes are fine. Each row must retain at least one frame after rounding to 60 fps. Put rows in source order. Adjacent cuts can share an endpoint. Empty edits, duplicate footage, backwards jumps, overlaps and out-of-bounds cuts stop the run. The editor never silently sorts or merges your rows. Automatic cuts get the same frame checks before review. Join preview reels can show a shot more than once.

Warnings let the run continue. Check unrecognised settings for spelling errors and confirm quiet transcription tracks in the calibration report. A silent track with complete samples is valid. The tools allow 100 ms for audio packet timing and resampling. Missing required tracks or audio ending too early stop the run. If recording began mid-game, **game_zero** and **wave_meet** may be negative. Keep actual cuts within the recording.

Preparation checks the three generated videos together and the extracted speech WAV separately. A damaged WAV gets one audio rebuild. A damaged video gets one rebuild of all three proxies. A failed rebuild stops the run. Keep the recording, settings, decisions and manual CSV intact. Check the named file and available storage before trying again. Avoid changing inputs during a run.

## Settings

Edit **settings.json** in the new recording directory. Times are seconds from the beginning of the recording. Use JSON null for automatic estimates.

| Option | How it works |
| --- | --- |
| game_zero | Recording time when the game clock reads 00:00. Usually estimated from multiple clock readings. |
| start, end | Explicit boundaries. Default start is the first wave at 01:00 in game or seven seconds before detected early action. The ending estimate allows 5.5 seconds after the last supported gameplay sample. Verify it. |
| wave_meet | Observed first wave meeting in source seconds. Defaults to game_zero + 60. Starts the two-minute minimum and excludes earlier resets. |
| champion | Optional name for the calibration report. Verify the champion and the routine_r setting visually. |
| trinkets | Set false to disable trinket swap selection. Regular items and potions remain eligible. |
| cue_ranges | Additional original sound spans in source seconds, for example [[1558,1567]]. Verify the real sound ending by ear. |
| reaction_end | End of the reaction to the first post-wave completed recall or death. By default the opening stays continuous through at least two minutes of lane and nine seconds after that event, extended through the current speech phrase. Without a detected reset it stays continuous. |
| target | New plans default to 1200 seconds for review. Existing targets (including 900) remain in effect. Protected play takes priority. Aim for roughly 15 minutes after review. |
| keep, skip | Lists of ranges such as [[310,360],[1330,1420]]. Use skip only for an explicit removal. It overrides automatic protection. Resolve overlaps with explicit keep decisions first. |
| patch | Data Dragon version. Default 16.24.1. Select the patch matching the recording for accurate recipes. |
| speech_track | Optional one-based transcription track. With three or four audio tracks the default is 2 for the OBS mic, otherwise 1. Changing it replaces the extracted audio, transcript and loudness measurements and refreshes the plan. Export defaults to track 1. |
| encoder | auto tests AMD H.264 and falls back to CPU x264 if unavailable. Set libx264 to force CPU. |

## Previews, checks and revisions

Append these options to the run.py command after the source and optional CSV. The drag-and-drop default is still the final export.

| Option | Output |
| --- | --- |
| --plan-only | Refresh the plan and join review without rendering. |
| --mode draft | 960×540 at 30 fps for pacing. |
| --mode review | 1280×720 at 60 fps for timing and effects. |
| --mode final | Source resolution at 60 fps. Use 1920×1080 OBS footage for the channel. |
| --mode review --joins 1 4 | A separate reel of joins 1 and 4 with up to three seconds either side. Available in draft and review modes. The first shot of each pair omits its own earlier incoming effect. |
| --release-cache | After a successful export, release this mode's video and its share of the audio cache. Other modes, decisions, analysis and MP4s stay intact. |

Draft and review files have separate suffixes. The join reel has its own numbered subfolder. Review files in the parent always describe the full proposed edit. Keep manual CSVs separate. Plan-only still updates those reports.

Full previews and join reels use the same video settings for their mode. AMD hardware encoding targets 4 Mbps for draft, 8 Mbps for review and 16 Mbps for final. If the hardware probe fails, the software encoder uses CRF 25, 21 and 18 respectively. File size varies with the footage. Audio stays at 256 kbps AAC. Use review for fast action and check fine HUD details against the source.

The first export after upgrading the renderer can rebuild both video and audio segments. Subsequent changes to bitrate or CRF alone reuse compatible audio within the same mode.

**Review.html** links to the original recording on this PC. Keep it alongside the join images. If the browser cannot play the source, open it in a local player at the listed seconds. Each sheet samples the last three seconds before the cut, six points across the skipped interval and the first three seconds after the cut. The player buttons seek into the source. **joins.json** contains the underlying data. High priority includes speech edges, skipped events, questionable purchases and abrupt health changes. Medium includes commentary, nearby events and inventory changes. Low only means no such evidence. Watch all joins and inspect the full gaps where needed. Gold is estimated from item recipes, not read directly.

### Verifying an export

Open **QC.html** for the most recently inspected or verified report in that folder. Each normal export also has its own HTML and JSON pair, such as **QC-final.html** and **QC-final.json**. Join reels have their own folder and list the selected join numbers. A separately named mastered copy gets its own reports beside it. Technical failures such as decode errors or length mismatches stop replacement of the MP4. Check any separate `*.failed.json` and `*.failed.html` reports against the attempt time.

The report is a snapshot. To compare the current file's name, size and SHA-256 with the saved report, run the first command below. A match verifies identity only. A changed file is **stale** and missing or older reports without fingerprints are **unverified**. Both return a nonzero exit code. Run the second command to inspect an existing MP4 without rendering or changing it. Substitute your actual paths and add `--mode draft` or `--mode review` for previews.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\qc.py --verify "Edits\League\Match #2\Match #2.mp4"
.\.league-env\Scripts\python.exe LeagueTools\qc.py --recheck "Edits\League\Match #2\Master.mp4"
~~~

A recheck replaces the reports for that filename and mode. Save the original JSON first if you want to keep it. If only the audio was mastered and the cuts are identical, append `--reference "Edits\League\Match #2\QC-final.json"` using the original Package 2B export report. The reference supplies expected shots and settings. Matching frame count and dimensions alone cannot prove the cuts are the same. Without a reference, timeline checks remain unverified. The temporary pre-encode mix disappears after export, so standalone QC cannot repeat that comparison.

Review the status, usable and expected samples, measurements and listening suggestions for each check. Inspect black or frozen frames, prolonged silence, peaks, possible repeated audio, alignment, isolated speech, icons and shop cues. A single mixed track makes isolated mic comparison inapplicable. Missing expected evidence leaves it unverified. Sampled alignment cannot detect sync errors already present in the recording. Stereo downmix, quiet commentary, very short shots and loud fights can produce ambiguous results. Verify every flagged passage and watch the final export in full.

### Persisting decisions

Edit **decisions.json** in the match directory. Use a JSON array, source seconds and a reason for each entry. Keep and skip affect automatic plans only. A manual CSV takes precedence over both. A no_item entry suppresses the icon and cue if the incoming shot starts in the interval. A note preserves context only. Never treat an automatically suggested cut as creator approval.

~~~json
[
  {"action":"keep","start":1339.65,"end":1378.65,"reason":"Keep Katarina setup through kill and combo"},
  {"action":"skip","start":980,"end":988,"reason":"Approved removal"},
  {"action":"no_item","start":1038,"end":1044,"reason":"Purchase already visible"},
  {"action":"note","start":1340,"end":1418,"reason":"Check chase through recall"}
]
~~~

### Performance and storage

The overview, 960×540 battlefield proxy (field.avi) and lossless HUD share one source decode. A separate FFmpeg command extracts the selected speech track. The first launcher run after upgrading from combined preparation rebuilds both branches and dependent caches. The field proxy for the 27:49 Match #2 recording used about 327 MB.

Changing only the speech track reuses all three proxies, clock readings, HUD, gameplay, inventory and visual measurements. The launcher combines indexed motion, saturation and scene changes in `signals-video.json` with loudness in `signals-audio.json` to refresh `signals.json` twice per source second. Only the current track's audio analysis is cached. Switching back transcribes it again.

**cache.json** tracks stage signatures, input versions and output sizes and timestamps. The local source registry checks the recording digest. Do not edit generated data by hand. Move aside cache.json to force a fresh analysis if dependencies outside the tracked scripts or models change. Avoid simultaneous runs on the same match.

The standard HUD layout lives in [hud_geometry.py](LeagueTools/hud_geometry.py). The cyan rectangle on the calibration sheet marks the inventory pixels used by both readers. Check it against the actual slots. [detectors.py](LeagueTools/detectors.py) holds recognition and event confirmation defaults. Neither file introduces new match settings. The first run after this change rebuilds preparation and dependent analysis. Keep **hud-filter.json** beside **hud.mkv** so the tools can verify the crop graph before reuse.

**render-cache** keeps video in separate draft, review and final folders. All three modes share compatible WAVs in `render-cache/audio/`. Join previews have their own cache. The first export after upgrading rebuilds older mode-specific audio on demand. Each export validates the WAVs, repairs damaged segments, assembles the timeline and encodes AAC once.

After successful QC the editor retires obsolete segments. Use `--release-cache` on the last export of a mode. Audio stays available while another mode needs it. If the reference index is missing or damaged, the editor keeps uncertain files. To reclaim all space after approval, close any running exports and delete only the disposable `render-cache` folder. Allow space for the cache, temporary audio and the completed MP4. Never remove `matches.sqlite3` during cleanup.

In `benchmarks.jsonl`, the render row's `cache_bytes` now covers the whole output cache. Older rows counted only the selected mode. Use `video_bytes_by_mode` for video and `audio_cache` for unique WAV bytes, avoided duplication, repairs and reuse by mode. Audio processing time covers segment generation, validation and assembly. AAC encoding and QC are separate from that figure. Run one export at a time per output folder.

**benchmarks.jsonl** appends measured stage times, cache hits, bytes, clip counts, review priorities, detected and skipped events, transcription retries, decisions and QC warnings. Rendering time includes QC. Pipeline time covers one operation. Session opening and time spent waiting at the prompt are separate. Byte counts describe file sizes or hashing work. Peak disk and memory usage, ChatGPT billing and undetected gameplay are unmeasured.

## Gameplay and audio

### Calibration and cut audit

The current profile expects 16:9 at 60 fps. Normalising the picture to 1920 × 1080 does not compensate for HUD scale changes or overlays. Check the scoreboard, health, spells, inventory and announcements separately.

**Starting mid-game.** Use the usual launcher. No starting score entry is needed. In **Review.html → Match calibration**, check the estimated game time, starting state, first KDA and confirmation time. Use **Review opening** to play the source from the beginning. Verify any play already underway, the first genuine death or completed recall and the return to play. A recorded death screen alone does not establish when the death happened. For short clips the automatic clock may lack two readings (normally at 210 and 330 seconds). Set `game_zero` manually if needed. For example, use `-600` if the recording starts at game time 10:00.

The HUD reader retries the opening score automatically. **counters.json** records the sampled times and OCR strings in `opening_reads`. **calibration.json** records the result in `opening`. A confirmed total establishes the starting score. A kill just before confirmation may have no separate event label. If the score stays unknown, check the entire recording for missed plays. The automatic plan uses independent action and speech evidence. An explicit start, skip or manual CSV can still omit that footage, so check the warning and compare the source.

New **samples.json** rows use a positive fraction for readable health, `0` for a detected empty bar with a visible zero label and `null` for unreadable health. **calibration.json** counts unknown gameplay samples in `unknown_health_samples`. Review.html shows the first occurrence and flags cuts with unreadable health on either side. Inspect the source for missed damage, deaths or respawns. Older files keep their original numeric values. Only fresh HUD measurement can reassess an old zero. The normal launcher invalidates old HUD analysis automatically.

When KDA is hidden, the tools look for at least two bottom HUD signals among positive health, a recognised positive level and readable gold (including zero). Review.html flags the first fallback time and how many samples relied on it. **calibration.json** separates `kda_fraction` from `gameplay_fraction`. At least 35% of samples must show KDA or enough bottom HUD evidence. Review the game ending if the last supported sample changed. Hidden score changes may still be missed or appear late. If the clock is also hidden, set `game_zero` from the recording. See [region validity](Design%20Decisions.md#19-independent-hud-region-validity).

Open **Review.html** after every plan, including manual CSV revisions. Confirm the three views of the HUD in calibration.jpg and the settings in calibration.json. Check the recorded champion, behaviour of R, D/F spells and audio roles manually. The profile counts detected casts, warns about possible Flash on another slot, checks for quiet transcription audio and reports the fraction of valid HUD samples showing items and trinkets. The loaded catalogue version must match the configured patch. Confirm that patch against the recording. Unknowns stay visible for review.

The **Cut audit** section links to source playback. Use audit.json for the same checks in source seconds and edit seconds. For an omitted interval, the edit time points to the join. Inspect missing gameplay, partial R and Flash windows, early gaps, truncated speech, CS and level changes, transitions, possible missing purchases and cue windows. Review silent stretches of at least four seconds on track 2 even inside protected ranges. A quiet mic gives no evidence of safety. The duration reminder starts above 18 minutes and escalates above 20. Apply it to the final edit. The audit examines the plan before export. Continue running technical QC and watching the finished file.

Farm review groups consecutive CS increases up to four seconds apart. Look for the first attack, uncredited minions and subsequent tower hits in the original. Rapid gains, early lane, pressure, R and overlapping speech prompt continuous review. Tower announcements trigger a separate check for local contact. No automatic micro-cuts.

**Audio protection.** Detected Baron, Elder and Soul announcements get at least two seconds before and six after, within the gameplay bounds. Conditional objectives retain a conservative four-second tail, extended to six for nearby remarks or possible participation. Check camera context manually. Review mandatory cues even if OCR missed them. Use cue_ranges for the full audible span. A deliberate skip, explicit bounds or manual CSV can override it. The audit warns on uncovered ranges.

**Purchase changes.** Any positive gap can qualify. The six regular slots retain recipe accounting. A separate tile checks Stealth Ward, Farsight and Oracle Lens. Require matching exact boundary frames and at least three supporting samples on each side. Unclear cooldowns may hide a swap. A hidden legendary wins, followed by components or boots by actual spend, then a free trinket swap and finally a newly visible potion. Ignore control wards alone, automatic refills and extra potion stacks. For fewer than 98 incoming frames, inspect the suppressed candidate in the audit and adjust the cut if appropriate. The supplied cue follows the displayed icon only.

The default profile targets the tested 16:9, 60 fps League HUD with the minimap at bottom right, clock and KDA at top right, and inventory near bottom center. It rescales analysis to 1080p coordinates. Keep the combined audio first in OBS. Other HUD sizes, languages, champions with unusual resource displays, custom overlays and mid-match recordings can change detection. Check the plan when changing settings.

- A twice-per-second HUD scan tracks health, score changes, channel progress and inventory. OCR reads announcements. Clock anchors convert source times to game time. Speech is grouped at pauses. Closely spaced engagements are merged. Picks leading into objectives can extend through the following recall.
- Automatic boundaries expand to include 0.3 seconds before speech and a second after. Unpunctuated phrases separated by up to 3.5 seconds stay together. Exact opening and ending limits, explicit skips and manual rows take priority. Check Review.md for both sides of each join and nearby words, including skipped speech. Listen before removing trailing remarks.
- Detected tower and objective announcements get surrounding footage. They may be across the map. Verify wave starts and last hits manually.
- Only skips longer than three seconds with reset evidence can receive a half-second pullback or focus transition. A death must have a detected respawn by the incoming frame and at least one second of skipped death time. A detected recall must finish during the gap or within 12 seconds before it, with at least one second remaining before the new shot. Verify these estimates. Incoming clips shorter than one second stay plain.
- Purchase checks run independently of transitions. For a candidate change, the editor compares recent inventory readings and the exact boundary frames. It suppresses visible purchases, slot moves and recently obscured cooldown icons.
- The editor estimates gold spent from recipes and owned components. Finished non-boot items with no further upgrade and a cost of at least 2,000 are treated as legendaries. This is an approximation. Undo, sales, free upgrades or patch differences can require review.
- Only **Sound effects/shop.wav** is used as added audio. Supply the shop sound under that filename. With no file the pop-up stays silent and the report flags it. No music or other sound effects are added.

### Phase 3 settings and review

Run the usual plan-only command first. The following optional keys go in settings.json. Rerun after a change.

| Key | Behaviour |
| --- | --- |
| gameplay | Defaults to true. Set false to bypass the new gameplay observations and use the previous HUD events. Preparation still produces the shared field proxy. |
| flash_slot | Defaults to "D" as in Match #2. Set "F" if swapped or null without Flash. Other summoners still receive protection. |
| routine_r | Defaults to false. Set true for frequent form switches or movement casts that should require supporting evidence. Check champion behaviour manually. |
| wave_ends | Optional array of confirmed last-hit times in source seconds. A nearby automatic cut expands to leave a second after the hit. Use keep to guarantee coverage of a whole missing wave. |
| pacing | Defaults to true. Set false to clear advisory prompts. This has no effect on the plan, protective buffers or audio. |
| verified_stems | Defaults to false. Set true only after listening to confirm isolated mic on track 2 and game on 3. Allows mic edit suggestions when speech_track is 2. Does not enable stem mixing. |

**gameplay.json** caches one observation per half-second. Index 2t corresponds to source second t. CS, gold and level are numbers or null. Q/W/E/R/D/F pairs contain a possible countdown and a readiness cue. The enemy and feed flags only describe visible candidates. Check plan.json for accepted events and protection. The current level templates cover 1 through 14. Listen manually for late-game level sounds above 14. A gold discrepancy in Review.html or Review.md means inspect the purchase and ingredients, including multiple purchases, income and refunds. It never changes the icon selection.

Use the **pacing and listening checks** section of Review.html for playback. **pacing.json** stores source start/end, edit time at the start (null if omitted), reason and optional mic parameters. Travel suggestions require automatic protection data, valid living HUD, motion and a quiet second track. Check map context, especially a chase without damage. When protection already fills the budget there may be no eligible travel suggestions. Still review silent walking within connected plays manually. Review the first longer utterance after exclamations, listen through delayed remarks and hold through ongoing fights. Always verify ASR against the actual audio.

After a kill or assist the planner also protects a delayed first line starting more than three and less than 24 seconds later, with one second of lead and tail. The planner can expand existing clip edges around CS and level gains from two seconds before to 1.5 seconds after. Overlapping speech can extend this. Check the last minion visually and listen for the level sound. Explicit skips and CSVs win. Look for boundary prompts on manual cuts.

For a verified mic edit, inspect the proposed source and destination. Each mute or bridges array is **one row** to append to the corresponding list under mix. Check existing overrides for conflicts. Listen to the result with game audio. The suggestions never modify the mix or decide which speech is important.

### Commentary and mixing

The first pass uses tiny.en with League vocabulary. Add a list of player names or phrases to `vocabulary` in settings.json. Uncertain segments get a second local base.en pass. A replacement must have higher average confidence, comparable length and similar endpoints. **words.json** retains timings and confidence. **retries.json** preserves both readings. Confidence is a heuristic. Verify slang and names by ear. Set `second_pass` to false for tiny.en alone.

Keep the default combined mix for single-track recordings. For verified OBS stems only, add the following fields inside settings.json. These example values are illustrative. A nonempty mix uses track 2 for mic, 3 for game and 4 for Discord if present. It excludes combined track 1 and tracks above 4. Gain values are dB relative to the input. `shop_db` adjusts the supplied cue before limiting. The shop limiter can reduce loud peaks and leaves quieter gameplay and speech at their original level. Keep the default cue gain unless a different balance is wanted.

~~~json
{
  "shop_db": 0,
  "mix": {
    "mic_db": 0,
    "game_db": 0,
    "discord_db": 0,
    "mute": [[70, 71]],
    "bridges": [[300, 302, 256]]
  }
}
~~~

Mute affects the mic alone. The example bridge replaces the mic over retained picture 300–302 with speech from 256–258. This lets a reaction continue across a jump or dialogue begin before the picture changes. Times are source seconds. Avoid overlapping bridges. Mutes apply to the destination after replacement. These are manual choices. The transcript describes the original source. Listen for context, repeated syllables, levels and synchronisation.

## Video-only benchmark

Run from the repository root with both private regression collections installed.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\benchmark.py --save
~~~

The command verifies both checksum manifests and writes a new dated JSON file under `Regression/Benchmarks`. Omit `--save` to print JSON instead. Use `--repeats 5` for five additional passes after the first. It never runs the launcher, registers footage, changes a plan or starts an export. Keep reports local.

Compare `cached_plan` hashes for events, cuts and protected intervals on both matches. For Match #2 inspect `paired_proxies` for differences after remeasuring the 647 indexed sample pairs. Check `accuracy.digits` for missed readings and `accuracy.events` for matching errors in source seconds. Inspect the actual metrics even when the command succeeds. Only the counter sets have a minimum score. An undefined precision or recall appears as `null`.

Use the same machine, fixtures and repeat count when comparing performance. Timings cover in-memory plan replay and decoding plus reading the paired proxies separately. The first pass follows checksum verification, which can warm the filesystem cache. `historical_pipeline_only` records older full runs and render reuse. See the [benchmark design](Design%20Decisions.md#21-video-only-benchmarks) for limitations.

## Regression timelines

Use a full-match plan with original source frames. The example deliberately checks a historical edit with known problems. Omit --final when judging rough coverage.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\regression.py 2 "Regression/Match #2/historical-plan.json" --final
~~~

Add `--strict` to print the same JSON and exit with code 1 if any row needs **review**. Manual listening and picture checks alone do not trigger that exit. The historical example has known discrepancies, so expect a nonzero result in strict mode. Without this flag a successful command only means the comparison ran.

The hidden Pickaxe test looks for a cut from 241.1 to 262 seconds. A missing join now produces a review row even if the episode deliberately returns later. Keep the later editorial return and check the fixture separately. Do not move the episode cut just to satisfy that test.

The command verifies local fixture checksums and compares plan.json shots with the confirmed timeline in LeagueTools/expectations.json. Match #2 clip 13 must be omitted in full for --final. Separately check visible purchase suppression with the shop visit retained. For Match #2 clip 14 compare the live plan before the replay overlay. Follow the local README for audiovisual checks. Times in the file are source seconds converted to 60 fps frames. Results include original and excerpt-local frames and edit seconds. **covered** means the specified frame test passed. **review** means inspect a discrepancy. **manual** identifies checks requiring footage or audio. For example, --final checks unwanted reaction follow-ups against picture ranges, so verify any mic-only removal by ear. The checker never changes edits or promotes historical cuts into expected output.

## Local setup and tests

Keep the editor, tests and CI on Python 3.12. The 3.15 migration was cancelled after dependency checks. See the [compatibility notes](Design%20Decisions.md#16-technology-choices-to-revisit-only-with-evidence) before trying another upgrade. Editing requires no live telemetry recorder.

The current installation uses Python 3.12, the packages in LeagueTools/requirements.txt, FFmpeg and FFprobe on PATH, Faster-Whisper tiny.en in Models/tiny.en, Systran/faster-whisper-base.en in Models/base.en for optional retries and English EasyOCR weights in Models/ocr. The environment, media and model caches are intentionally excluded from Git. On another PC these must be installed separately. To refresh the item data for a different patch, change the version below and in settings.json. This fetches only Riot's public catalog and sprite sheets.

To install the optional second-pass weights on a fresh machine, run this once from the project root. It downloads model files only. Transcription itself runs locally.

~~~powershell
.\.league-env\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-base.en',local_dir='Models/base.en',allow_patterns=['model.bin','config.json','tokenizer.json','vocabulary.txt'])"
~~~

To update the item catalog and run tests, use the following commands.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\fetch_items.py 16.24.1
.\.league-env\Scripts\python.exe -m unittest discover -s LeagueTools
~~~

Run lint from the root with `.\.league-env\Scripts\ruff.exe check LeagueTools --select E4,E7,E9,F,I`. See the [roadmap](Development%20Roadmap.md#repeatable-acceptance-checks) for separate real-footage checks.

The tests cover the opening, fights, recalls, objective links, purchase rules, plain cuts and MP4 export. FFmpeg tests use synthetic frames, silence and isolated test tones. They also exercise caching, preview modes, audio separation and QC warnings. No player media is needed.
