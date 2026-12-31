"""Frame-aligned MP4 export. Encode audio once across the assembled timeline."""

import hashlib
import json
import subprocess as sp
import tempfile
import time
import wave
from pathlib import Path

import cv2
import numpy as np
from audio_cache import PCM_FORMAT, PCM_RECIPE_VERSION, SharedAudioCache, file_hash
from encoding_profiles import video_options
from mix import PADDING_SAMPLES, gain, mix_filters
from pipeline import code, record, signature


def purchase_icon(image, size):
    """Rounded white rim with antialiased inner and outer edges."""
    y, x = np.ogrid[:size, :size]
    radius = size * 0.16
    edge = size / 2 - radius
    dx = np.maximum(abs(x + 0.5 - size / 2) - edge, 0)
    dy = np.maximum(abs(y + 0.5 - size / 2) - edge, 0)
    distance = radius + 0.5 - np.hypot(dx, dy)
    alpha = np.clip(distance, 0, 1)
    fill = np.clip(distance - max(1, size * 0.028), 0, 1)
    art = cv2.resize(image[:, :, :3], (size, size), interpolation=cv2.INTER_CUBIC)
    rgb = 255 - (255 - art) * fill[:, :, None]
    return np.dstack((rgb, alpha * 255)).round().astype(np.uint8)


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


def export(
    src,
    out,
    shots,
    catalog,
    sound,
    encoder="auto",
    *,
    mode="final",
    digest=None,
    release=False,
    mix_config=None,
    shop_db=0,
    review_revision=None,
    evidence=None,
    settings=None,
    joins=None,
    verify_source=None,
):
    start = time.perf_counter()
    if not digest:
        with src.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
    cache = out / "render-cache" / mode
    cache.mkdir(parents=True, exist_ok=True)
    renderer = code("render")
    audio_version = code("mix")
    used = set()
    hits = {"video": 0, "audio": 0}
    fps = 30 if mode == "draft" else 60
    streams = probe(src)
    v = next(x for x in streams if x["codec_type"] == "video")
    width, height = {
        "draft": (960, 540),
        "review": (1280, 720),
        "final": (v["width"], v["height"]),
    }[mode]
    if mix_config:
        for a, b, source in mix_config.get("bridges", []):
            if source + b - a > float(v["duration"]) + 0.001:
                raise ValueError("Mic bridge extends beyond source")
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
    options = video_options(mode, encoder)
    with (
        SharedAudioCache(cache.parent, mode) as audio_cache,
        tempfile.TemporaryDirectory(dir=out) as temp,
    ):
        tmp = Path(temp)
        lookup_start = time.perf_counter()
        cue_hash = file_hash(sound) if sound and any(s["item"] for s in shots) else None
        audio_cache.metrics["lookup_validation_s"] += time.perf_counter() - lookup_start
        files = []
        waves = []
        frames = 0
        for index, shot in enumerate(shots):
            first, last = shot["frames"]
            count = last - first
            offset = frames
            frames += count
            duration = count / 60
            args = ["-ss", first / 60, "-t", duration + 0.2, "-i", src]
            filters = [
                "[0:v:0]fps=60,trim=end_frame=" + str(count) + ",setpts=PTS-STARTPTS"
            ]
            if mode != "final":
                filters[0] += f",scale={width}:{height}"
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
            prefix, delta, window = mix_filters(
                mix_config,
                sum(st["codec_type"] == "audio" for st in streams),
                first,
                last,
            )
            audio_args = ["-ss", first / 60 + delta, "-t", window + 0.2, "-i", src]
            # Stem spans already include codec tolerance. Allow only rounding
            # between individually trimmed bridge spans in the assembled mix.
            padding = (
                1 + sum(
                    a < last / 60 and b > first / 60
                    for a, b, _ in mix_config.get("bridges", [])
                )
                if mix_config
                else PADDING_SAMPLES
            )
            audio = (
                f"{prefix}aresample=48000,aformat=channel_layouts=stereo,apad=pad_len={padding},atrim=end_sample={count * 800},"
                f"asetpts=PTS-STARTPTS,afade=t=in:d={fade},afade=t=out:st={duration - fade}:d={fade}"
            )
            cue = sound if shot["item"] else None
            icon_key = None
            if shot["item"]:
                item = catalog[shot["item"]["id"]]
                icon = tmp / f"{index}.png"
                size = 2 * round(height * 63 / 1080)
                hud = 2 * round(height * 485 / 1080)
                center = 2 * round(width * 574 / 1920)
                gap = 2 * round(height * 3 / 1080)
                cv2.imwrite(str(icon), purchase_icon(item["icon"], size))
                icon_key = hashlib.sha256(icon.read_bytes()).hexdigest()
                # Slide only within the gameplay area. The HUD occludes the
                # icon at both ends, regardless of the background transition.
                progress = "clip(min((t-0.12)/0.22,(1.62-t)/0.22),0,1)"
                rise = f"(h+{gap})*(1-pow(1-{progress},3))"
                filters[0] += "[base]"
                filters.extend(
                    [
                        "[base]split[upper][lower]",
                        f"[upper]crop=iw:{hud}:0:0[play]",
                        f"[lower]crop=iw:ih-{hud}:0:{hud}[hud]",
                        f"[play][1:v]overlay=x={center}-w/2:y='H-{rise}':"
                        "enable='between(t,0.12,1.62)'[popup]",
                        "[popup][hud]vstack=inputs=2",
                    ]
                )
                if sound:
                    # Automatic limiter levelling would boost the entire shot,
                    # including commentary before and after the purchase cue.
                    audio += (
                        f"[bed];[1:a]aresample=48000,atrim=end=1.2,adelay=120:all=1,volume={0.64 * 10 ** (gain(shop_db) / 20)}[shop];"
                        "[bed][shop]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.96:level=0:latency=1"
                    )
            expected = count
            if fps == 30:
                expected = (frames + 1) // 2 - (offset + 1) // 2
                filters[-1] += (
                    f",select='eq(mod(n,2),{offset % 2})',settb=1/30,setpts=N"
                )
            filters[-1] += "[video]"
            key = signature(
                digest, renderer, first, last, filters, icon_key, options, fps
            )
            part = cache / (key + ".mov")
            if expected:
                if not part.exists():
                    pending = tmp / "encode.mov"
                    ff(
                        *args,
                        *(["-i", icon] if icon_key else []),
                        "-filter_complex",
                        ";".join(filters),
                        "-map",
                        "[video]",
                        *options,
                        "-r",
                        fps,
                        "-pix_fmt",
                        "yuv420p",
                        "-video_track_timescale",
                        60000,
                        pending,
                    )
                    if int(probe(pending)[0]["nb_frames"]) != expected:
                        raise RuntimeError(f"Incomplete source range {first}–{last}")
                    pending.replace(part)
                else:
                    hits["video"] += 1
                used.add(part)
                files.append(f"file '../render-cache/{mode}/{part.name}'")
            audio_key = signature(
                digest,
                PCM_RECIPE_VERSION,
                PCM_FORMAT,
                first,
                last,
                audio,
                audio_version,
                delta,
                window,
                cue_hash if cue else None,
            )

            def generate(pending):
                ff(
                    "-xerror",
                    *audio_args,
                    *(["-i", cue] if cue else []),
                    "-filter_complex",
                    audio + "[audio]",
                    "-map",
                    "[audio]",
                    "-c:a",
                    "pcm_s16le",
                    pending,
                )

            wav, hit = audio_cache.get(audio_key, count * 800, tmp, generate)
            if hit:
                hits["audio"] += 1
            waves.append(wav)
        assembly_start = time.perf_counter()
        with wave.open(str(tmp / "mix.wav"), "wb") as mix:
            mix.setparams((2, 2, 48000, 0, "NONE", "NONE"))
            for wav in waves:
                with wave.open(str(wav), "rb") as part:
                    while block := part.readframes(48000):
                        mix.writeframesraw(block)
            if mix.getnframes() != frames * 800:
                raise RuntimeError("Unexpected audio cache length")
        audio_cache.metrics["assembly_s"] += time.perf_counter() - assembly_start
        manifest = tmp / "parts.txt"
        manifest.write_text("\n".join(files) + "\n", encoding="utf8")
        final = tmp / "match.mp4"
        ff(
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            manifest.name,
            "-i",
            "mix.wav",
            "-map",
            "0:v",
            "-map",
            "1:a",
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
            (v["width"], v["height"]) != (width, height)
            or v["r_frame_rate"] != f"{fps}/1"
            or int(v["nb_frames"]) != (frames if fps == 60 else (frames + 1) // 2)
            or max(abs(float(s["duration"]) - frames / 60) for s in (v, a)) > 0.035
        ):
            raise RuntimeError("Export length mismatch")
        suffix = "" if mode == "final" else f" - {mode}"
        result = out / f"{out.name}{suffix}.mp4"
        from qc import certify_export

        if verify_source:
            verify_source()
        certify_export(
            final,
            result,
            mode,
            shots,
            catalog,
            sound,
            tmp / "mix.wav",
            (v, a),
            evidence=evidence or out,
            review_revision=review_revision,
            source_tracks=sum(s["codec_type"] == "audio" for s in streams),
            source_sha256=digest,
            joins=joins,
            settings={
                **(settings or {}),
                "encoder": encoder,
                "mix": mix_config,
                "shop_db": shop_db,
            },
        )
        audio_cache.publish(release)
        for path in cache.iterdir():
            if (
                (release or path not in used)
                and path.suffix in (".mov", ".wav")
                and len(path.stem) == 64
                and all(c in "0123456789abcdef" for c in path.stem)
            ):
                path.unlink()
        video_bytes = {
            name: sum(p.stat().st_size for p in (cache.parent / name).glob("*.mov"))
            for name in ("draft", "review", "final")
        }
        record(
            out,
            "render",
            start,
            mode=mode,
            hits=hits,
            clips=len(shots),
            seconds_out=frames / 60,
            cache_bytes=sum(
                p.stat().st_size for p in cache.parent.rglob("*") if p.is_file()
            ),
            video_bytes_by_mode=video_bytes,
            audio_cache=audio_cache.statistics(),
        )
    return result
