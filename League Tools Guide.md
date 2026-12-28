# League editing tools

Drag one OBS MP4 onto **League Edit.cmd**. Keep the window open until it says the draft is ready. The first run scans the recording and transcribes English speech locally. Subsequent runs reuse the analysis.

## Review a draft

1. Open **Edits → recording name → Draft.mlt** in Shotcut. Use **Save As** immediately to create your own project, for example **Match v1.mlt**. The launcher regenerates Draft.mlt.
2. Read **Review.md** alongside the timeline. Each heading shows edited time followed by original recording time. The transcript is approximate, especially names and game terms.
3. Check the first and last frames for desktop capture. Play across each cut for missing context, clipped speech and abrupt game audio. Adjust edges in Shotcut. Apply [the editing guidelines](League%20Editing%20Guidelines.md) before exporting.
4. Export H.264 MP4 with AAC at the original frame rate and resolution. Keep the source recording in place because Shotcut links to it.

## Change the selection

Edit **settings.json** in that recording's output folder. All numbers are seconds from the start of the recording. Run the launcher again.

- **start** and **end** bound the usable footage. Consistent OCR clock samples help estimate a starting point. Check the ending manually for every new match.
- **target** is approximate duration in seconds. The default is 900.
- **keep** protects ranges such as [[619,655],[1254,1284]]. **skip** excludes ranges and takes precedence. Keep ranges inside the bounds.
- For exact cuts, copy **suggested.csv** to **mine.csv** and edit start and end in seconds. Run the following from PowerShell in League Vids. This replaces Draft.mlt only. Review.md still describes the automated suggestions.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools\run.py "Raw Footage\ambessa adc game 1.mp4" "Edits\ambessa adc game 1\mine.csv"
~~~

## How it works

FFmpeg prepares a 2 fps analysis copy and mono audio. OpenCV measures movement and color. PySceneDetect marks large visual changes. EasyOCR checks the top-right game timer. Faster-Whisper tiny.en detects English speech. The selector favors movement, speech and louder audio, discounts grayscale and looks for quieter cut points. It joins neighboring selections at normal speed. Camera pans, game sounds and shop windows can fool it. It does not reliably identify kills or understand jokes.

Designed for one continuous OBS game with video stream 0 and a mixed audio track at stream 1. Future multitrack recordings should keep the combined mix first. The generated project uses that mix.

## Local files

Keep **.league-env**, **Models**, **LeagueTools** and **League Edit.cmd** together in this folder. The tools use a dedicated Python 3.12 environment and the FFmpeg installation on PATH. Package versions are recorded in LeagueTools/requirements.txt. Give each recording a unique filename. Archive the output directory before replacing a recording with a different file of the same name.
