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

Review **Review.md** for commentary, jump times, purchases, missing sounds and detected events. **plan.json** lists frame ranges, protected intervals and HUD events. **suggested.csv** holds editable source ranges. The first frame is included and the last is excluded. Follow the [channel guidelines](League%20Editing%20Guidelines.md) and watch the result before publishing. Check the first wave, reactions, chases, shop changes and last frames for the desktop. Automatic recognition can miss a fight without significant damage or a score change.

For a manual edit, copy suggested.csv to mine.csv, adjust start and end in source seconds and run the following command. Manual rows replace automatic selection. The renderer recalculates transitions and purchases. No project file is generated.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\run.py "Raw Footage\OBS recording.mp4" "Edits\League\Match #2\mine.csv"
~~~

Reruns replace the review files and, after successful verification, the numbered MP4. Save copies you want to keep. Use the same original file to resume an edit.

## Settings

Edit **settings.json** in the new recording directory. Times are seconds from the beginning of the recording. Use JSON null for automatic estimates.

| Option | How it works |
| --- | --- |
| game_zero | Recording time when the game clock reads 00:00. Usually estimated from multiple clock readings. |
| start, end | Explicit boundaries. Default start is the first wave at 01:00 in game or seven seconds before detected early action. The ending estimate allows 5.5 seconds after the last readable KDA. Verify it. |
| reaction_end | End of the reaction to the first completed recall or death. By default the opening stays continuous through at least two minutes of lane and nine seconds after that event, extended through the current speech phrase. Without a detected reset it stays continuous. |
| target | New plans default to 1200 seconds for review. Existing targets (including 900) remain in effect. Protected play takes priority. Aim for roughly 15 minutes after review. |
| keep, skip | Lists of ranges such as [[310,360],[1330,1420]]. Use skip only for an explicit removal. It overrides protection. |
| patch | Data Dragon version. Default 16.24.1. Select the patch matching the recording for accurate recipes. |
| speech_track | Optional one-based transcription track. With three or four audio tracks the default is 2 for the OBS mic, otherwise 1. For another layout set this before preparation. Archive cached analysis before changing it. Export always uses track 1. |
| encoder | auto tests AMD H.264 and falls back to CPU x264 if unavailable. Set libx264 to force CPU. |

## Gameplay and audio

The default profile targets the tested 16:9, 60 fps League HUD with the minimap at bottom right, clock and KDA at top right, and inventory near bottom center. It rescales analysis to 1080p coordinates. Keep the combined audio first in OBS. Other HUD sizes, languages, champions with unusual resource displays, custom overlays and mid-match recordings can change detection. Check the plan when changing settings.

- A twice-per-second HUD scan tracks health, score changes, channel progress and inventory. OCR reads announcements. Clock anchors convert source times to game time. Speech is grouped at pauses. Closely spaced engagements are merged. Picks leading into objectives can extend through the following recall.
- Automatic boundaries expand to include 0.3 seconds before speech and a second after. Unpunctuated phrases separated by up to 3.5 seconds stay together. Exact opening and ending limits, explicit skips and manual rows take priority. Check Review.md for both sides of each join and nearby words, including skipped speech. Listen before removing trailing remarks.
- Detected tower and objective announcements get surrounding footage. They may be across the map. Verify wave starts and last hits manually.
- Only skips longer than three seconds with reset evidence can receive a half-second pullback or focus transition. A death must have a detected respawn and at least one second of skipped death time. A detected recall must finish during the gap or within 12 seconds before it, with at least one second remaining before the new shot. Verify these estimates. Incoming clips shorter than one second stay plain.
- Purchase checks run independently of transitions. After a large cut, the editor compares recent inventory readings and the exact boundary frames. It suppresses visible purchases, slot moves and recently obscured cooldown icons.
- The editor estimates gold spent from recipes and owned components. Finished non-boot items with no further upgrade and a cost of at least 2,000 are treated as legendaries. This is an approximation. Undo, sales, free upgrades or patch differences can require review.
- Only **Sound effects/shop.wav** is used as added audio. Supply the shop sound under that filename. With no file the pop-up stays silent and the report flags it. No music or other sound effects are added.

## Local setup and tests

The current installation uses Python 3.12, the packages in LeagueTools/requirements.txt, FFmpeg and FFprobe on PATH, Faster-Whisper tiny.en in Models/tiny.en and English EasyOCR weights in Models/ocr. The environment, media and model caches are intentionally excluded from Git. On another PC these must be installed separately. To refresh the item data for a different patch, change the version below and in settings.json. This fetches only Riot's public catalog and sprite sheets.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\fetch_items.py 16.24.1
.\.league-env\Scripts\python.exe -m unittest discover -s LeagueTools
~~~

The tests cover the opening, fights, recalls, objective links, purchase rules, plain cuts and MP4 export. The FFmpeg test uses synthetic frames and silence. No player media is needed.
