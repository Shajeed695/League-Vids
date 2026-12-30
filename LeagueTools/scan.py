import json
import sys
import wave

import cv2
import numpy as np
from detectors import OVERVIEW
from hud_geometry import STANDARD
from matches import edit_dir
from scenedetect import FrameTimecode
from scenedetect.detectors import ContentDetector

out, _ = edit_dir(sys.argv[1])
cap = cv2.VideoCapture(str(out / "scan.avi"))
det = ContentDetector(
    threshold=OVERVIEW.scene_threshold, min_scene_len=OVERVIEW.min_scene_samples
)
audio = wave.open(str(out / "voice.wav"), "rb")
rows = []
prev = None
while True:
    ok, f = cap.read()
    if not ok:
        break
    i = len(rows)
    cut = det.process_frame(FrameTimecode(i, float(STANDARD.sample_rate)), f)
    crop = STANDARD.overview_motion.crop(f)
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
