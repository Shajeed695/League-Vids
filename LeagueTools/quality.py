"""Automated QC flags require editorial review before delivery."""

import re
import subprocess as sp
import time
import wave

import cv2
import numpy as np
from pipeline import read, record, write
from scipy.signal import correlate


def align(reference, observed, margin):
    """Best matching offset (samples) and normalized similarity."""
    x = reference.astype(float)
    y = observed.astype(float)
    if len(y) < len(x) or not len(x) or not np.any(x):
        return 0, 0.0
    values = correlate(y, x, mode="valid", method="fft")
    i = int(values.argmax())
    norm = np.linalg.norm(x) * np.linalg.norm(y[i : i + len(x)])
    return i - margin, float(values[i] / norm) if norm else 0.0


def mic_checks(out, shots, audio, config):
    """Compare isolated speech against the encoded mix, excluding intentional edits."""
    if read(out / "speech_track.json", 1) != 2 or not (out / "voice.wav").exists():
        return [], []
    config = config or {}
    excluded = config.get("mute", []) + config.get("bridges", [])
    words = read(out / "words.json", [])
    elapsed = 0
    checks = []
    issues = []
    with wave.open(str(out / "voice.wav"), "rb") as mic:
        for shot in shots:
            first, last = shot["frames"]
            previous = -30
            for word in words:
                t = word["start"]
                if not first / 60 + 0.05 <= t <= last / 60 - 0.55 or t - previous < 10:
                    continue
                if any(a < t + 0.5 and b > t for a, b, *_ in excluded):
                    continue
                if round(t * 16000) + 8000 > mic.getnframes():
                    break
                mic.setpos(round(t * 16000))
                sample = np.frombuffer(mic.readframes(8000), "<i2")
                if np.std(sample) < 20:
                    continue
                i = round(((elapsed - first) / 60 + t) * 16000)
                lag, score = align(sample, audio[i - 640 : i + 8640], 640)
                checks.append([round(i / 16000, 3), round(score, 3)])
                if score < 0.10 or abs(lag) > 480:
                    issues.append(f"Check mic at edit {i / 16000:.2f}s")
                previous = t
            elapsed += last - first
    if not checks:
        issues.append("No usable isolated speech sample. Verify mic manually.")
    return checks, issues


def inspect(path, out, mode, shots, catalog, sound, mix, streams, mix_config=None):
    start = time.perf_counter()
    v, a = streams
    issues = []
    if (
        int(a["sample_rate"]) != 48000
        or a["channels"] != 2
        or a["codec_name"] != "aac"
        or v["codec_name"] != "h264"
    ):
        raise RuntimeError("Unexpected export codecs or audio format")
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "info",
        "-nostats",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:v",
        "-vf",
        "scale=320:180,blackdetect=d=0.25:pic_th=0.98,freezedetect=n=-55dB:d=2",
        "-an",
        "-f",
        "null",
        "-",
        "-map",
        "0:a",
        "-af",
        "silencedetect=noise=-55dB:d=2,astats=metadata=0",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-f",
        "f32le",
        "pipe:1",
    ]
    result = sp.run(cmd, stdout=sp.PIPE, stderr=sp.PIPE)
    logs = result.stderr.decode(errors="replace")
    if result.returncode:
        raise RuntimeError("QC decode failed " + logs[-1000:])
    for line in logs.splitlines():
        if re.search(r"black_start:|freeze_start:|silence_start:", line):
            issues.append(line.split("]")[-1].strip())
    peaks = re.findall(r"Peak level dB: ([^ ]+)", logs.replace("\n", " "))
    if peaks and max(map(float, peaks)) >= 0:
        issues.append("Decoded audio reaches full scale. Check clipping.")
    audio = np.frombuffer(result.stdout, "<f4")
    if not len(audio) or np.max(abs(audio)) < 1e-5:
        issues.append("Silent output")
    mic, mic_issues = mic_checks(out, shots, audio, mix_config)
    issues.extend(mic_issues)
    sync = []
    with wave.open(str(mix), "rb") as wav:
        # Match a short piece of the actual pre-encode mix every 30 seconds.
        for i in range(0, len(audio) - 16000, 480000):
            pos = i + 1600
            wav.setpos(pos * 3)
            x = (
                np.frombuffer(wav.readframes(24000), "<i2")
                .reshape(-1, 2)
                .mean(axis=1)[::3]
            )
            lag, score = align(x, audio[pos - 1600 : pos + 9600], 1600)
            sync.append([pos / 16000, lag / 16000, round(score, 3)])
            if score > 0.3 and abs(lag) > 640:
                issues.append(f"Audio timing offset at {pos / 16000:.2f}s")
    if not any(score > 0.3 for _, _, score in sync):
        issues.append("Audio alignment unverified")
    # Repeated non-silent blocks can indicate an accidentally duplicated cut.
    seen = set()
    for i in range(0, len(audio) - 16000, 16000):
        x = audio[i : i + 16000]
        if np.std(x) < 0.002:
            continue
        token = np.signbit(x.reshape(-1, 160).mean(axis=1)).tobytes()
        if token in seen:
            issues.append(f"Possible repeated audio near {i / 16000:.1f}s")
        seen.add(token)
    cues = []
    if sound and any(s["item"] for s in shots):
        cue = np.frombuffer(
            sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    str(sound),
                    "-t",
                    "1.2",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-f",
                    "f32le",
                    "-",
                ]
            ),
            "<f4",
        )
    cap = cv2.VideoCapture(str(path))
    elapsed = 0
    for shot in shots:
        item = shot["item"]
        if item:
            t = elapsed / 60 + 0.12
            cap.set(cv2.CAP_PROP_POS_MSEC, (t + 0.38) * 1000)
            ok, frame = cap.read()
            score = 0.0
            if ok:
                h, w = frame.shape[:2]
                n = 2 * round(h * 63 / 1080)
                template = cv2.resize(
                    catalog[item["id"]]["icon"], (n, n), interpolation=cv2.INTER_CUBIC
                )
                pad = max(2, n // 6)
                roi = frame[
                    int(0.74 * h) : int(0.90 * h), int(0.53 * w) : int(0.67 * w)
                ]
                score = float(
                    cv2.matchTemplate(
                        roi, template[pad:-pad, pad:-pad], cv2.TM_CCOEFF_NORMED
                    ).max()
                )
            if score < 0.7:
                issues.append(f"Check icon at {t:.2f}s")
            similarity = 0.0
            if sound:
                i = round(t * 16000)
                lag, similarity = align(cue, audio[i - 640 : i + len(cue) + 640], 640)
                if similarity < 0.07 or abs(lag) > 480:
                    issues.append(f"Check shop cue timing/level at {t:.2f}s")
            else:
                issues.append(f"Missing shop.wav at {t:.2f}s")
            cues.append(dict(time=t, icon=score, cue=similarity))
        elapsed += shot["frames"][1] - shot["frames"][0]
    cap.release()
    report = dict(
        mode=mode,
        frames=int(v["nb_frames"]),
        size=[v["width"], v["height"]],
        fps=v["r_frame_rate"],
        sample_rate=a["sample_rate"],
        duration=float(v["duration"]),
        audio_duration=float(a["duration"]),
        alignment=sync,
        microphone=mic,
        purchases=cues,
        warnings=issues,
        review="Full watch and human check of speech, gameplay and ending still required.",
    )
    write(out / f"QC-{mode}.json", report)
    record(out, "qc", start, mode=mode, warnings=len(issues))
    print(f"QC-{mode}.json • {len(issues)} warnings")
