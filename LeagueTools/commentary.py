"""Time-aligned local transcription. Keep the first reading for comparison."""

import wave

import numpy as np
from pipeline import write

TERMS = (
    "Ambessa, Cassiopeia, Fiddlesticks, Katarina, Zilean, Baron Nashor, "
    "Rift Herald, Voidgrubs, Profane Hydra, Tiamat, Brutalizer, Trinity Force, "
    "Voltaic Cyclosword, Flash, Ignite, recall, gank, bot lane, CS, ADC"
)


def group(words):
    rows = []
    for word in words:
        a, b, text = word["start"], word["end"], word["text"]
        if not rows or a - rows[-1][1] > 0.38 or rows[-1][2].endswith((".", "?", "!")):
            rows.append([a, b, text.strip()])
        else:
            rows[-1][1] = b
            rows[-1][2] += text
    return rows


def transcribe(out, models, cfg):
    from faster_whisper import WhisperModel

    terms = ", ".join([TERMS, *cfg.get("vocabulary", [])])

    def load(name):
        return WhisperModel(
            str(models / name),
            device="cpu",
            compute_type="int8",
            cpu_threads=5,
            local_files_only=True,
        )

    def decode(model, samples, retry):
        segments, _ = model.transcribe(
            samples,
            language="en",
            beam_size=3 if retry else 1,
            vad_filter=not retry,
            word_timestamps=True,
            hotwords=terms,
            temperature=0,
            condition_on_previous_text=False,
        )
        return segments

    def unpack(segment, offset):
        return [
            dict(
                start=round(offset + w.start, 3),
                end=round(offset + w.end, 3),
                text=w.word,
                confidence=round(w.probability, 3),
            )
            for w in segment.words or []
        ]

    initial = load("tiny.en")
    better = None
    attempts = []
    words = []
    rows = []
    with wave.open(str(out / "voice.wav"), "rb") as wav:
        for segment in decode(initial, str(out / "voice.wav"), False):
            original = unpack(segment, 0)
            if not original:
                continue
            chosen = original
            if cfg.get("second_pass", True) and (
                segment.avg_logprob < -0.65
                or any(w["confidence"] < 0.45 for w in original)
            ):
                if better is None:
                    better = load("base.en")
                start = max(0, original[0]["start"] - 0.12)
                stop = original[-1]["end"] + 0.12
                wav.setpos(min(wav.getnframes(), round(start * 16000)))
                chunk = (
                    np.frombuffer(
                        wav.readframes(round((stop - start) * 16000)), dtype="<i2"
                    ).astype(np.float32)
                    / 32768
                )
                alt = (
                    [w for s in decode(better, chunk, True) for w in unpack(s, start)]
                    if len(chunk) > 4000
                    else []
                )

                def score(seq):
                    return sum(w["confidence"] for w in seq) / len(seq)

                if (
                    alt
                    and score(alt) > score(original)
                    and 0.65 * len(original) <= len(alt) <= 1.5 * len(original)
                    and abs(alt[0]["start"] - original[0]["start"]) < 0.35
                    and abs(alt[-1]["end"] - original[-1]["end"]) < 0.35
                ):
                    chosen = alt
                attempts.append(
                    dict(original=original, alternative=alt, accepted=chosen is alt)
                )
            words.extend(chosen)
            # Preserve original outer boundaries even on a higher-confidence reading.
            phrases = group(chosen)
            phrases[0][0] = min(phrases[0][0], original[0]["start"])
            phrases[-1][1] = max(phrases[-1][1], original[-1]["end"])
            rows.extend(phrases)
    write(out / "words.json", words)
    write(out / "retries.json", attempts)
    write(out / "speech.json", rows)
    print(len(words), "words,", len(attempts), "second-pass windows")
