import json
import sys
import wave
from pathlib import Path

import cv2
import numpy as np
from scenedetect import FrameTimecode
from scenedetect.detectors import ContentDetector

out = Path(__file__).resolve().parents[1] / "Edits" / "League" / Path(sys.argv[1]).stem
cap = cv2.VideoCapture(str(out / "scan.avi"))
det = ContentDetector(threshold=24, min_scene_len=4)
audio = wave.open(str(out / "voice.wav"), "rb")
rows = []
prev = None
while True:
    ok, f = cap.read()
    if not ok:
        break
    i = len(rows)
    cut = det.process_frame(FrameTimecode(i, 2.0), f)
    crop = f[15:150, 35:280]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    sat = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[:, :, 1]
    motion = 0 if prev is None else cv2.absdiff(prev, gray).mean()
    prev = gray
    samples = np.frombuffer(audio.readframes(8000), dtype="<i2").astype(float)
    rms = np.sqrt(np.mean(samples**2)) if samples.size else 0
    rows.append(
        [
            round(float(motion), 2),
            round(float(sat.mean()), 2),
            round(float(rms), 2),
            int(bool(cut)),
        ]
    )
print(
    cv2.__version__, len(rows), "samples", sum(r[3] for r in rows), "scene candidates"
)
(out / "signals.json").write_text(json.dumps(rows))
