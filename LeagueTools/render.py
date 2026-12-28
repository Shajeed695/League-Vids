"""Frame-aligned MP4 export. Encode audio once across the assembled timeline."""

import json
import subprocess as sp
import tempfile
from pathlib import Path

import cv2


def ff(*args, cwd=None):
    sp.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)],
        check=True,
        cwd=cwd,
    )


def probe(path):
    return json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )["streams"]


def export(src, out, shots, catalog, sound, encoder="auto"):
    streams = probe(src)
    v = next(x for x in streams if x["codec_type"] == "video")
    width, height = v["width"], v["height"]
    if encoder == "auto":
        try:
            ff(
                "-f",
                "lavfi",
                "-i",
                f"color=s={width}x{height}:r=60",
                "-frames:v",
                3,
                "-c:v",
                "h264_amf",
                "-f",
                "null",
                "-",
            )
            encoder = "h264_amf"
        except sp.CalledProcessError:
            encoder = "libx264"
    options = ["-c:v", "libx264", "-preset", "veryfast", "-crf", 18]
    if encoder == "h264_amf":
        options = [
            "-c:v",
            "h264_amf",
            "-quality",
            "balanced",
            "-b:v",
            "16M",
            "-maxrate",
            "24M",
        ]
    with tempfile.TemporaryDirectory(dir=out) as temp:
        tmp = Path(temp)
        files = []
        frames = 0
        for index, shot in enumerate(shots):
            first, last = shot["frames"]
            count = last - first
            frames += count
            duration = count / 60
            args = ["-ss", first / 60, "-t", duration + 0.2, "-i", src]
            filters = [
                "[0:v:0]fps=60,trim=end_frame=" + str(count) + ",setpts=PTS-STARTPTS"
            ]
            move = shot.get("transition")
            if move:
                # Ease to the unmodified picture in half a second. Only filter
                # the first 30 frames and preserve the source time base at 60 fps.
                filters[0] += (
                    ",split[intro][rest];[intro]trim=end_frame=30,"
                    "split[clear][soft];[soft]gblur=sigma=4[blur];"
                    "[clear][blur]blend=all_expr='A+(B-A)*pow(max(0,1-T*2),2)'"
                )
                if move == "pullback":
                    filters[0] += (
                        ",zoompan=z='1+0.035*pow(1-on/29,2)':x='iw/2-iw/zoom/2':"
                        f"y='ih/2-ih/zoom/2':d=1:s={width}x{height}:fps=60"
                    )
                filters[0] += (
                    "[head];[rest]trim=start_frame=30,setpts=PTS-STARTPTS[tail];"
                    "[head][tail]concat=n=2:v=1:a=0,settb=1/60,setpts=N"
                )
            fade = min(0.01, duration / 3)
            audio = (
                f"[0:a:0]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=end_sample={count * 800},"
                f"asetpts=PTS-STARTPTS,afade=t=in:d={fade},afade=t=out:st={duration - fade}:d={fade}"
            )
            if shot["item"]:
                item = catalog[shot["item"]["id"]]
                icon = tmp / f"{index}.png"
                cv2.imwrite(str(icon), item["icon"])
                args.extend(["-i", icon])
                sz = 2 * round(height * 0.033)
                filters[0] += "[base]"
                filters.extend(
                    [
                        f"[1:v]scale={sz}:{sz},pad=iw+4:ih+4:2:2:color=0xcda868[icon]",
                        "[base][icon]overlay=x=W*0.563:y='H*0.892-h+16*exp(-12*max(0,t-0.12))*cos(32*(t-0.12))':enable='between(t,0.12,1.32)'",
                    ]
                )
                if sound:
                    args.extend(["-i", sound])
                    audio += (
                        "[bed];[2:a]aresample=48000,atrim=end=1.2,adelay=120:all=1,volume=0.45[shop];"
                        "[bed][shop]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.96:latency=1"
                    )
            filters[-1] += "[video]"
            filters.append(audio + "[audio]")
            part = tmp / f"{index:03}.mov"
            print("Encoding", index + 1, "of", len(shots), flush=True)
            ff(
                *args,
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[video]",
                "-map",
                "[audio]",
                *options,
                "-pix_fmt",
                "yuv420p",
                "-video_track_timescale",
                60000,
                "-c:a",
                "pcm_s16le",
                part,
            )
            if int(probe(part)[0]["nb_frames"]) != count:
                raise RuntimeError(f"Incomplete source range {first}–{last}")
            files.append(f"file '{part.name}'")
        manifest = tmp / "parts.txt"
        manifest.write_text("\n".join(files) + "\n")
        final = tmp / "match.mp4"
        ff(
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            manifest.name,
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-movflags",
            "+faststart",
            final.name,
            cwd=tmp,
        )
        v, a = probe(final)[:2]
        if (
            int(v["nb_frames"]) != frames
            or max(abs(float(s["duration"]) - frames / 60) for s in (v, a)) > 0.035
        ):
            raise RuntimeError("Export length mismatch")
        final.replace(out / "Match.mp4")
