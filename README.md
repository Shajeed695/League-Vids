# League Vids

A local editing assistant for 60 fps League of Legends recordings. It turns an OBS recording into a proposed timeline, shows the evidence around each cut and renders a chronological MP4 after review.

**Try it without a recording.** The public tests construct timelines in memory and generate short clips with FFmpeg. The editor's recordings, model weights and analysis caches stay on the editing machine.

> League Vids is not endorsed by Riot Games and does not reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

## Run the public checks

Use Python 3.12 and Git. For the full suite, put FFmpeg with libx264 and AAC support and FFprobe on PATH. From the repository root in PowerShell, try the timeline comparison first. It uses only the standard library.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m unittest discover -s LeagueTools -p test_public.py -v
~~~

One example keeps a reaction through source second 665.5. The test shortens it by one frame and checks that the comparison flags the cut for review. See the [case guide](Regression%20guide.md) for every example.

Run the same checks as [GitHub Actions](.github/workflows/public.yml) with the smaller test dependency set.

~~~powershell
.\.venv\Scripts\python.exe LeagueTools/check_public.py
.\.venv\Scripts\python.exe -m pip install -r LeagueTools/requirements-ci.txt
.\.venv\Scripts\ruff.exe check LeagueTools --select E4,E7,E9,F,I
ffmpeg -version
ffprobe -version
.\.venv\Scripts\python.exe -m unittest discover -s LeagueTools -v
~~~

The export test generates ten seconds of moving test patterns and silence, assembles three one-second shots and checks for 180 H.264 frames and AAC audio. Other tests exercise planning, purchase suppression, preview caching and audio checks. CI runs on pushes and pull requests with no media uploads or saved build artefacts.

## Edit a recording on Windows

1. Create a separate environment with `py -3.12 -m venv .league-env`. Install the editing dependencies with `.\.league-env\Scripts\python.exe -m pip install -r LeagueTools/requirements.txt`.
2. Follow the [local setup guide](League%20Tools%20Guide.md#local-setup-and-tests) for the speech and OCR models and patch-specific item catalog. Supply your own optional `Sound effects/shop.wav`. Icons are silent without it.
3. Check the 16:9 recording and audio tracks. Substitute your filename in this command.

~~~powershell
.\.league-env\Scripts\python.exe LeagueTools/run.py "Raw Footage/OBS recording.mp4" --plan-only
~~~

Open `Review.html` in the numbered match folder under `Edits/League`. Check calibration, both sides of cuts and the omitted action. The page links to the previous successful review and the current cut list. After export, open `QC.html`. Follow the [tools guide](League%20Tools%20Guide.md#verifying-an-export) to verify a file or recheck it after mastering. Watch and listen through the final MP4.

## How decisions reach the screen

| Stage | Responsibility |
| --- | --- |
| [Analysis](LeagueTools/analyze.py) and [gameplay](LeagueTools/gameplay.py) | Turn HUD readings, ability state and audio evidence into timed observations. |
| [Planner](LeagueTools/planner.py) | Protect connected plays and speech. The rough duration target can stretch to preserve a complete sequence. |
| [Timeline](LeagueTools/timeline.py) and [audit](LeagueTools/audit.py) | Assemble frame ranges, assign transitions and purchases, then flag risky omissions even after manual overrides. |
| [Render](LeagueTools/render.py) and [quality checks](LeagueTools/quality.py) | Reuse unchanged segments, assemble audio and inspect the output. |

A quiet stretch may contain the setup for a joke. A missed HUD reading may hide a fight. The [editing guidelines](League%20Editing%20Guidelines.md) explain when to keep footage and the [decision log](Design%20Decisions.md) explains why some detections only prompt review.

## Measurements and limits

The [HUD audit](Design%20Decisions.md#17-hud-and-telemetry-audit) found continuous scoreboard layout recognition between the first and last readable samples in both Ambessa recordings. Reading accuracy and generalisation to other champions and layouts still need independent labels. The [roadmap](Development%20Roadmap.md#recommended-development-order) prioritises shared HUD geometry and detector settings. The editor works from recordings without a live game connection.

In a [local benchmark](Development%20Roadmap.md#status-and-baseline), a 13-second shop preview took 35.96 seconds cold and 7.40 seconds with cached analysis and segments. This single example cannot predict whole-match performance. Fresh detection accuracy, speech meaning, cue endings and replay framing require private recordings and human review.

Before pushing, inspect `git diff --cached` and run `python LeagueTools/check_public.py` from the root. It checks indexed paths against allowed file types and locations. Review contents separately, including text in allowed files. CI runs after a push and cannot undo disclosure.
