"""Optional OBS stem editing. All times refer to the original recording."""

import math

# Bound codec and resampling slack for source checks and PCM extraction.
AUDIO_TOLERANCE = 0.1
PADDING_SAMPLES = round(48000 * AUDIO_TOLERANCE)


def gain(value):
    value = float(value)
    if not math.isfinite(value) or not -90 <= value <= 18:
        raise ValueError("Gain must be between -90 and +18 dB")
    return value


def mix_filters(config, tracks, first, last):
    start = first / 60
    stop = last / 60
    if not config:
        return "[0:a:0]", 0, stop - start
    if tracks < 3:
        raise ValueError("Stem mixing requires mic on track 2 and game on track 3")
    # A bridge replaces the mic alone over a retained source window with
    # equally long commentary from elsewhere (e.g. across a picture cut).
    windows = []
    for edit in config.get("bridges", []):
        a, b, source = edit
        if not 0 <= a < b or source < 0:
            raise ValueError("Invalid mic bridge")
        left, right = max(a, start), min(b, stop)
        if right > left:
            windows.append((left, right, source + left - a))
    spans = []
    cursor = start
    for left, right, source in sorted(windows):
        if left < cursor:
            raise ValueError("Overlapping mic bridges")
        if left > cursor:
            spans.append((cursor, left - cursor))
        spans.append((source, right - left))
        cursor = right
    if cursor < stop:
        spans.append((cursor, stop - cursor))
    origin = min(start, min(a for a, _ in spans))
    end = max(stop, max(a + d for a, d in spans))

    def trim(track, a, duration):
        return (
            f"[0:a:{track - 1}]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=start_sample={round((a - origin) * 48000)},asetpts=PTS-STARTPTS,"
            f"apad=pad_len={PADDING_SAMPLES},atrim=end_sample={round(duration * 48000)}"
        )

    filters = []
    for i, (a, duration) in enumerate(spans):
        segment = trim(2, a, duration)
        if len(spans) > 1:
            segment += (
                f",afade=in:d=0.005,afade=out:st={max(0, duration - 0.005)}:d=0.005"
            )
        filters.append(segment + f"[m{i}]")
    mic = (
        "".join(f"[m{i}]" for i in range(len(spans)))
        + f"concat=n={len(spans)}:v=0:a=1,volume={gain(config.get('mic_db', 0))}dB"
    )
    for a, b in config.get("mute", []):
        if not 0 <= a < b:
            raise ValueError("Invalid mic mute")
        if a < stop and b > start:
            mic += f",volume=0:enable='between(t,{a - start},{b - start})'"
    filters.append(mic + "[mic]")
    labels = "[mic]"
    for track, name in [(3, "game"), (4, "discord")]:
        if track <= tracks:
            filters.append(
                trim(track, start, stop - start)
                + f",volume={gain(config.get(name + '_db', 0))}dB[{name}]"
            )
            labels += f"[{name}]"
    filters.append(
        labels
        + f"amix=inputs={min(3, tracks - 1)}:duration=shortest:normalize=0,alimiter=limit=0.96:level=0:latency=1[mixed]"
    )
    return ";".join(filters) + ";[mixed]", origin - start, end - origin
