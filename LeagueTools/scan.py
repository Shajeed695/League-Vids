import json
import sys
import wave

import cv2
import numpy as np
from detectors import OVERVIEW
from hud_geometry import STANDARD
from integrity import audio_window, expected_frames, source_durations, validate_voice
from matches import edit_dir
from pipeline import read
from render import probe
from scenedetect import FrameTimecode
from scenedetect.detectors import ContentDetector

out, _ = edit_dir(sys.argv[1])
duration, speech_duration = source_durations(
    probe(sys.argv[1]), read(out / "speech_track.json")
)
count = expected_frames(duration)
validate_voice(out / "voice.wav", duration, speech_duration)
cap = cv2.VideoCapture(str(out / "scan.avi"))
det = ContentDetector(
    threshold=OVERVIEW.scene_threshold, min_scene_len=OVERVIEW.min_scene_samples
)
rows = []
prev = None
try:
    with wave.open(str(out / "voice.wav"), "rb") as audio:
        for i in range(count):
            ok, f = cap.read()
            if not ok or f.shape[1::-1] != STANDARD.overview_size:
                raise ValueError(
                    f"scan.avi ended or has invalid frame size at sample {i}"
                )
            cut = det.process_frame(FrameTimecode(i, float(STANDARD.sample_rate)), f)
            crop = STANDARD.overview_motion.crop(f)
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            sat = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[:, :, 1]
            motion = 0 if prev is None else cv2.absdiff(prev, gray).mean()
            prev = gray
            samples = np.frombuffer(
                audio_window(audio, last=i == count - 1), dtype="<i2"
            ).astype(float)
            rms = np.sqrt(np.mean(samples**2))
            rows.append(
                [
                    round(float(motion), 2),
                    round(float(sat.mean()), 2),
                    round(float(rms), 2),
                    int(bool(cut)),
                ]
            )
        if cap.read()[0]:
            raise ValueError(f"scan.avi has extra frames beyond its expected {count}")
finally:
    cap.release()
print(
    cv2.__version__, len(rows), "samples", sum(r[3] for r in rows), "scene candidates"
)
(out / "signals.json").write_text(json.dumps(rows))
