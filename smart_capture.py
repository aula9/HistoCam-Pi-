"""
HistoCam Pi - smart_capture.py
Live camera loop: analyzes each frame's histogram in real time and only
saves the shot when its quality score is good enough (Smart Mode).

Run:      python3 smart_capture.py
"""

import time
import numpy as np
from picamera2 import Picamera2
from analyze import quality_score  # reuse the same scoring logic

# ------------------------- Configuration -------------------------

SCORE_THRESHOLD = 7      # auto-capture only when score >= 7 (0-10)
SAVE_PATH = "perfect_shot_{}.jpg"   # {} is replaced with a timestamp
COOLDOWN_SECONDS = 3     # minimum delay between saved shots
SHOW_LIVE_STATS = True   # print score/metrics on every frame


# ------------------------- Camera loop -------------------------

def rgb_to_gray(frame):
    """Convert an RGB camera frame to grayscale with the same weights PIL uses.

    PIL's .convert('L') uses ITU-R 601: gray = 0.299R + 0.587G + 0.114B
    Using the same weights keeps live analysis consistent with analyze.py.
    """
    return (frame[..., 0] * 0.299 + frame[..., 1] * 0.587 + frame[..., 2] * 0.114)


def live_metrics(gray):
    """Compute the same three signals analyze.py uses: brightness, contrast, clipping."""
    mean, std = gray.mean(), gray.std()
    dark_clip = (gray <= 10).mean() * 100
    bright_clip = (gray >= 245).mean() * 100
    return mean, std, dark_clip, bright_clip


def main():
    picam = Picamera2()
    picam.configure(picam.create_preview_configuration(
        main={"format": "RGB888", "size": (640, 480)}
    ))
    picam.start()
    time.sleep(2)  # let the sensor settle (auto-exposure needs a moment)

    last_save = 0.0
    shot_count = 0

    print("HistoCam Pi - Smart Mode started")
    print(f"Capturing only when score >= {SCORE_THRESHOLD}")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            frame = picam.capture_array()
            gray = rgb_to_gray(frame)
            mean, std, dark, bright = live_metrics(gray)
            score = quality_score(mean, std, dark, bright)

            if SHOW_LIVE_STATS:
                print(f"score={score}/10  mean={mean:.0f}  std={std:.0f}  "
                      f"clip(dark)={dark:.1f}%  clip(bright)={bright:.1f}%", end="\r")

            # Smart Mode: save only good shots, with a cooldown between them
            now = time.time()
            if score >= SCORE_THRESHOLD and (now - last_save) >= COOLDOWN_SECONDS:
                filename = SAVE_PATH.format(int(now))
                picam.capture_file(filename)
                last_save = now
                shot_count += 1
                print(f"\n[{shot_count}] Saved {filename} (score {score}/10)")

    except KeyboardInterrupt:
        print(f"\nStopped. {shot_count} good shot(s) saved.")


if __name__ == "__main__":
    main()
