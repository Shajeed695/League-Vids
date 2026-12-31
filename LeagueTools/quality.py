"""Automated QC flags require editorial review before delivery."""

import re
import subprocess as sp
import wave
from pathlib import Path

import cv2
import numpy as np
from pipeline import read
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


def check(
    name,
    status,
    reason,
    scope,
    *,
    expected=None,
    usable=None,
    manual="",
    measurements=None,
):
    return {
        "name": name,
        "status": status,
        "reason": reason,
        "scope": scope,
        "expected": expected,
        "usable": usable,
        "manual": manual,
        "measurements": measurements if measurements is not None else [],
    }


def location(t, shots):
    """Map a measured edit timestamp to a source timestamp when available."""
    result = {"edit_seconds": round(t, 3)}
    elapsed = 0
    for shot in shots or []:
        first, last = shot["frames"]
        duration = (last - first) / 60
        if elapsed <= t < elapsed + duration:
            result["source_seconds"] = round(first / 60 + t - elapsed, 3)
            break
        elapsed += duration
    return result


def isolated_mic(out, shots, audio, config, source_tracks):
    name = "Isolated microphone"
    scope = "Selected half-second speech samples at least 10 seconds apart per shot"
    manual = "Listen to retained commentary and intentional mutes and bridges."
    measurements = []
    issues = []
    expected = 0
    if source_tracks == 1:
        return (
            [],
            [],
            check(
                name, "not applicable", "Source has only one mixed audio track.", scope
            ),
        )
    try:
        if (
            out is None
            or shots is None
            or read(out / "speech_track.json") != 2
            or not (out / "voice.wav").is_file()
            or not (out / "words.json").is_file()
        ):
            reason = "Isolated track, speech samples or matching timeline unavailable."
            return [], [reason], check(name, "unverified", reason, scope, manual=manual)
        config = config or {}
        excluded = config.get("mute", []) + config.get("bridges", [])
        words = read(out / "words.json", [])
        elapsed = 0
        with wave.open(str(out / "voice.wav"), "rb") as mic:
            if (mic.getnchannels(), mic.getsampwidth(), mic.getframerate()) != (
                1,
                2,
                16000,
            ):
                raise ValueError("Unexpected isolated microphone format")
            for shot in shots:
                first, last = shot["frames"]
                previous = -30
                for word in words:
                    t = word["start"]
                    if (
                        not first / 60 + 0.05 <= t <= last / 60 - 0.55
                        or t - previous < 10
                    ):
                        continue
                    if any(a < t + 0.5 and b > t for a, b, *_ in excluded):
                        continue
                    if round(t * 16000) + 8000 > mic.getnframes():
                        expected += 1
                        previous = t
                        continue
                    mic.setpos(round(t * 16000))
                    sample = np.frombuffer(mic.readframes(8000), "<i2")
                    if len(sample) != 8000 or np.std(sample) < 20:
                        continue
                    expected += 1
                    previous = t
                    i = round(((elapsed - first) / 60 + t) * 16000)
                    observed = audio[i - 640 : i + 8640]
                    if i < 640 or len(observed) != 9280:
                        continue
                    lag, score = align(sample, observed, 640)
                    measurements.append(
                        {
                            "edit_seconds": round(i / 16000, 3),
                            "source_seconds": round(t, 3),
                            "similarity": round(score, 3),
                            "offset_seconds": lag / 16000,
                        }
                    )
                    if score < 0.10 or abs(lag) > 480:
                        issues.append(f"Check mic at edit {i / 16000:.2f}s")
                elapsed += last - first
    except (OSError, EOFError, wave.Error, ValueError, TypeError, KeyError) as error:
        status, reason = (
            "unverified",
            f"Unable to read isolated speech evidence: {error}",
        )
    else:
        if issues:
            status, reason = (
                "warning",
                "One or more samples have low similarity or excess lag.",
            )
        elif not measurements or len(measurements) < expected:
            status, reason = (
                "unverified",
                "Insufficient usable isolated speech samples.",
            )
        else:
            status, reason = (
                "passed",
                "Sampled retained speech matches the isolated microphone.",
            )
    legacy = [[m["edit_seconds"], m["similarity"]] for m in measurements]
    if status == "unverified":
        issues.append(
            "No usable isolated speech sample. Verify mic manually."
            if not legacy
            else reason
        )
    return (
        legacy,
        issues,
        check(
            name,
            status,
            reason,
            scope,
            expected=expected,
            usable=len(measurements),
            manual=manual,
            measurements=measurements,
        ),
    )


def mic_checks(out, shots, audio, config):
    """Compare isolated speech against the encoded mix, excluding intentional edits."""
    legacy, issues, _ = isolated_mic(out, shots, audio, config, None)
    return legacy, issues


def decode_events(logs, prefix, duration, shots):
    measurements = []
    warnings = []
    for line in logs.splitlines():
        entry = line.split("]")[-1].strip()
        fields = dict(
            re.findall(rf"({prefix}_(?:start|end|duration)):\s*([\d.eE+\-]+)", entry)
        )
        if not fields:
            continue
        if f"{prefix}_start" in fields:
            warnings.append(entry)
            measurements.append(location(float(fields[f"{prefix}_start"]), shots))
        if f"{prefix}_end" in fields and measurements:
            measurements[-1]["end_edit_seconds"] = float(fields[f"{prefix}_end"])
    if measurements and "end_edit_seconds" not in measurements[-1]:
        measurements[-1]["end_edit_seconds"] = duration
    for measurement in measurements:
        end = measurement.get("end_edit_seconds")
        if end is not None:
            measurement["duration_seconds"] = round(
                end - measurement["edit_seconds"], 3
            )
    return measurements, warnings


def audio_alignment(mix, audio, shots):
    scope = "Half-second pre-encode mix samples every 30 seconds"
    manual = "Listen for audio offsets, including between samples and at joins."
    measurements = []
    sync = []
    issues = []
    expected = len(range(0, len(audio) - 16000, 480000))
    reason = "Pre-encode mix is unavailable."
    status = "unverified"
    if mix is not None:
        try:
            with wave.open(str(mix), "rb") as wav:
                if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (
                    2,
                    2,
                    48000,
                ):
                    raise ValueError("Unexpected pre-encode mix format")
                for i in range(0, len(audio) - 16000, 480000):
                    pos = i + 1600
                    if pos * 3 + 24000 > wav.getnframes():
                        continue
                    wav.setpos(pos * 3)
                    x = (
                        np.frombuffer(wav.readframes(24000), "<i2")
                        .reshape(-1, 2)
                        .mean(axis=1)[::3]
                    )
                    lag, score = align(x, audio[pos - 1600 : pos + 9600], 1600)
                    sync.append([pos / 16000, lag / 16000, round(score, 3)])
                    measurements.append(
                        dict(
                            **location(pos / 16000, shots),
                            offset_seconds=lag / 16000,
                            similarity=round(score, 3),
                            usable=score > 0.3,
                        )
                    )
                    if score > 0.3 and abs(lag) > 640:
                        issues.append(f"Audio timing offset at {pos / 16000:.2f}s")
        except (OSError, EOFError, wave.Error, ValueError) as error:
            reason = f"Unable to read pre-encode mix: {error}"
        else:
            if issues:
                reason, status = "Sampled audio timing offset exceeds 40 ms.", "warning"
            elif (
                expected == 0
                or not all(m["usable"] for m in measurements)
                or len(measurements) < expected
            ):
                reason = "Some or all expected samples lack reliable matches."
            else:
                reason, status = "Usable samples match within 40 ms.", "passed"
    if status == "unverified":
        issues.append("Audio alignment unverified")
    return (
        sync,
        issues,
        check(
            "Pre-encode audio alignment",
            status,
            reason,
            scope,
            expected=expected,
            usable=sum(m["usable"] for m in measurements),
            manual=manual,
            measurements=measurements,
        ),
    )


def repeated_audio(audio, shots):
    seen = set()
    measurements = []
    issues = []
    starts = range(0, len(audio) - 16000, 16000)
    usable = 0
    for i in starts:
        x = audio[i : i + 16000]
        if np.std(x) < 0.002:
            continue
        usable += 1
        token = np.signbit(x.reshape(-1, 160).mean(axis=1)).tobytes()
        if token in seen:
            issues.append(f"Possible repeated audio near {i / 16000:.1f}s")
            measurements.append(location(i / 16000, shots))
        seen.add(token)
    if issues:
        status, reason = "warning", "Possible repeated non-silent blocks."
    elif usable:
        status, reason = "passed", "No repeat detected in sampled non-silent blocks."
    else:
        status, reason = "not applicable", "No eligible non-silent one-second blocks."
    return issues, check(
        "Repeated audio",
        status,
        reason,
        "One-second audio blocks above the silence threshold",
        expected=len(starts),
        usable=usable,
        measurements=measurements,
        manual="Listen around repeated blocks for duplicated cuts or natural repeated sounds.",
    )


def purchase_checks(path, audio, shots, catalog, sound):
    icons = []
    cues = []
    legacy = []
    issues = []
    expected = None if shots is None else sum(bool(s.get("item")) for s in shots)
    if not expected:
        status = "unverified" if expected is None else "not applicable"
        reason = (
            "Matching shot timeline unavailable."
            if expected is None
            else "No planned purchase overlays."
        )
        return (
            legacy,
            issues,
            [
                check(
                    "Purchase icons",
                    status,
                    reason,
                    "Planned purchase overlays",
                    expected=expected,
                    usable=0,
                ),
                check(
                    "Shop cues",
                    status,
                    reason,
                    "Planned purchase cues",
                    expected=expected,
                    usable=0,
                ),
            ],
        )
    cue = None
    sound_problem = "Missing shop.wav or reference unavailable."
    if sound and Path(sound).is_file():
        try:
            candidate = np.frombuffer(
                sp.check_output(
                    [
                        "ffmpeg",
                        "-nostdin",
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
                    ],
                    stderr=sp.PIPE,
                ),
                "<f4",
            )
            if len(candidate) and np.any(candidate):
                cue = candidate
            else:
                sound_problem = "Shop cue has no usable samples."
        except (sp.CalledProcessError, OSError, ValueError) as error:
            sound_problem = f"Shop cue could not be decoded: {error}"
    cap = cv2.VideoCapture(str(path)) if catalog else None
    elapsed = 0
    try:
        for shot in shots:
            item = shot.get("item")
            if item:
                t = elapsed / 60 + 0.12
                position = location(t, shots)
                score = None
                template_item = catalog.get(item["id"]) if catalog else None
                if (
                    cap is not None
                    and template_item
                    and template_item.get("icon") is not None
                ):
                    cap.set(cv2.CAP_PROP_POS_MSEC, (t + 0.38) * 1000)
                    ok, frame = cap.read()
                    if ok:
                        h, w = frame.shape[:2]
                        n = 2 * round(h * 63 / 1080)
                        if n > 4:
                            template = cv2.resize(
                                template_item["icon"],
                                (n, n),
                                interpolation=cv2.INTER_CUBIC,
                            )
                            pad = max(2, n // 6)
                            roi = frame[
                                int(0.74 * h) : int(0.90 * h),
                                int(0.53 * w) : int(0.67 * w),
                            ]
                            template = template[pad:-pad, pad:-pad]
                            if (
                                template.size
                                and roi.shape[0] >= template.shape[0]
                                and roi.shape[1] >= template.shape[1]
                            ):
                                measured = float(
                                    cv2.matchTemplate(
                                        roi, template, cv2.TM_CCOEFF_NORMED
                                    ).max()
                                )
                                if np.isfinite(measured):
                                    score = measured
                icons.append(
                    dict(**location(t + 0.38, shots), item=item["id"], similarity=score)
                )
                if score is None or score < 0.7:
                    issues.append(f"Check icon at {t:.2f}s")
                similarity = None
                lag = None
                if cue is not None:
                    i = round(t * 16000)
                    if i >= 640 and i + len(cue) + 640 <= len(audio):
                        lag, similarity = align(
                            cue, audio[i - 640 : i + len(cue) + 640], 640
                        )
                    if similarity is None or similarity < 0.07 or abs(lag) > 480:
                        issues.append(f"Check shop cue timing/level at {t:.2f}s")
                else:
                    issues.append(f"{sound_problem} At {t:.2f}s")
                cues.append(
                    dict(
                        **position,
                        item=item["id"],
                        similarity=similarity,
                        offset_seconds=None if lag is None else lag / 16000,
                    )
                )
                legacy.append({"time": t, "icon": score, "cue": similarity})
            elapsed += shot["frames"][1] - shot["frames"][0]
    finally:
        if cap is not None:
            cap.release()
    usable_icons = sum(m["similarity"] is not None for m in icons)
    usable_cues = sum(m["similarity"] is not None for m in cues)
    if any(m["similarity"] is not None and m["similarity"] < 0.7 for m in icons):
        icon_status, icon_reason = (
            "warning",
            "One or more icon samples have low similarity.",
        )
    elif usable_icons < expected:
        icon_status, icon_reason = (
            "unverified",
            "Missing icon reference or sampled frame.",
        )
    else:
        icon_status, icon_reason = (
            "passed",
            "All planned icon samples meet the similarity threshold.",
        )
    if any(
        m["similarity"] is not None
        and (m["similarity"] < 0.07 or abs(m["offset_seconds"]) > 0.03)
        for m in cues
    ):
        cue_status, cue_reason = (
            "warning",
            "One or more cue samples have low similarity or excess lag.",
        )
    elif usable_cues < expected:
        cue_status, cue_reason = (
            "unverified",
            sound_problem if cue is None else "Incomplete decoded audio samples.",
        )
    else:
        cue_status, cue_reason = (
            "passed",
            "All planned cue samples meet similarity and timing thresholds.",
        )
    return (
        legacy,
        issues,
        [
            check(
                "Purchase icons",
                icon_status,
                icon_reason,
                "One frame per planned purchase overlay",
                expected=expected,
                usable=usable_icons,
                measurements=icons,
                manual="Check the selected item, visibility and actual purchase.",
            ),
            check(
                "Shop cues",
                cue_status,
                cue_reason,
                "Reference correlation at every planned purchase",
                expected=expected,
                usable=usable_cues,
                measurements=cues,
                manual="Listen for cue presence, timing and level against gameplay and commentary.",
            ),
        ],
    )


def inspect(
    path,
    out,
    mode,
    shots,
    catalog,
    sound,
    mix,
    streams,
    mix_config=None,
    *,
    source_tracks=None,
):
    v, a = streams
    issues = []
    checks = []
    if (
        int(a["sample_rate"]) != 48000
        or a["channels"] != 2
        or a["codec_name"] != "aac"
        or v["codec_name"] != "h264"
    ):
        raise RuntimeError("Unexpected export codecs or audio format")
    checks.append(
        check(
            "Export format", "passed", "H.264 and 48 kHz stereo AAC.", "Stream metadata"
        )
    )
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
    result = sp.run(cmd, check=False, capture_output=True)
    logs = result.stderr.decode(errors="replace")
    if result.returncode:
        raise RuntimeError("QC decode failed " + logs[-1000:])
    checks.append(
        check(
            "Video/audio decode",
            "passed",
            "FFmpeg completed the stream decode.",
            "Complete export",
        )
    )
    for prefix, name, scope, manual, duration in [
        (
            "black",
            "Black frames",
            "320×180 frames, at least 98% black for 0.25 seconds",
            "Review black passages and ending; they may be intentional.",
            float(v["duration"]),
        ),
        (
            "freeze",
            "Frozen frames",
            "320×180 frames, -55 dB difference, 2 seconds",
            "Check flagged frames for intentional static content.",
            float(v["duration"]),
        ),
        (
            "silence",
            "Silence",
            "Decoded audio, -55 dB for at least 2 seconds",
            "Review the mix and intentional silence.",
            float(a["duration"]),
        ),
    ]:
        measurements, warnings = decode_events(logs, prefix, duration, shots)
        issues.extend(warnings)
        checks.append(
            check(
                name,
                "warning" if measurements else "passed",
                f"{len(measurements)} flagged intervals."
                if measurements
                else "No intervals detected at this threshold.",
                scope,
                manual=manual,
                measurements=measurements,
            )
        )
    peaks = [float(value) for value in re.findall(r"Peak level dB: (\S+)", logs)]
    if not peaks or any(np.isnan(p) for p in peaks):
        peak_status, peak_reason = (
            "unverified",
            "FFmpeg reported no decoded peak measurements.",
        )
    elif max(peaks) >= 0:
        peak_status, peak_reason = (
            "warning",
            "Decoded audio reaches full scale. Check clipping.",
        )
        issues.append(peak_reason)
    else:
        peak_status, peak_reason = "passed", "Reported peak levels below full scale."
    checks.append(
        check(
            "Decoded audio peak",
            peak_status,
            peak_reason,
            "FFmpeg astats decoded peak",
            measurements=[
                {"peak_db": peak if np.isfinite(peak) else str(peak)} for peak in peaks
            ],
            manual="Listen for clipping or distortion.",
        )
    )
    audio = np.frombuffer(result.stdout, "<f4")
    if not len(audio) or not np.all(np.isfinite(audio)):
        raise RuntimeError("QC decode did not produce usable audio")
    max_amplitude = float(np.max(abs(audio)))
    if max_amplitude < 1e-5:
        issues.append("Silent output")
    checks.append(
        check(
            "Audible output",
            "warning" if max_amplitude < 1e-5 else "passed",
            "Decoded mono output is silent."
            if max_amplitude < 1e-5
            else "Non-silent decoded mono output.",
            "Full output downmixed to mono at 16 kHz",
            manual="Listen to the intended game audio and commentary.",
            measurements=[{"peak_amplitude": max_amplitude}],
        )
    )
    mic, mic_issues, mic_result = isolated_mic(
        out, shots, audio, mix_config, source_tracks
    )
    issues.extend(mic_issues)
    checks.append(mic_result)
    sync, sync_issues, sync_result = audio_alignment(mix, audio, shots)
    issues.extend(sync_issues)
    checks.append(sync_result)
    repeat_issues, repeat_result = repeated_audio(audio, shots)
    issues.extend(repeat_issues)
    checks.append(repeat_result)
    purchases, purchase_issues, purchase_results = purchase_checks(
        path, audio, shots, catalog, sound
    )
    issues.extend(purchase_issues)
    checks.extend(purchase_results)
    review = "Full watch and human check of speech, gameplay and ending still required."
    checks.append(
        check("Editorial review", "unverified", review, "Full export", manual=review)
    )
    return {
        "mode": mode,
        "frames": int(v["nb_frames"]),
        "size": [v["width"], v["height"]],
        "fps": v["r_frame_rate"],
        "sample_rate": a["sample_rate"],
        "duration": float(v["duration"]),
        "audio_duration": float(a["duration"]),
        "alignment": sync,
        "microphone": mic,
        "purchases": purchases,
        "warnings": issues,
        "review": review,
        "checks": checks,
    }
