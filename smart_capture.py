"""HistoCam Pi - smart_capture.py   (EXPERIMENTAL )

Live camera loop: scores every frame with the same engine as analyze.py and
saves a shot only when the score is good enough (Smart Mode).

Run:  python3 smart_capture.py        (Ctrl+C to stop)
"""
import time
import numpy as np
from PIL import Image
from picamera2 import Picamera2
from analyze import analyze_array, evaluate, CONFIG   # same engine, same thresholds

# ------------------------------------------------------------- settings
SAVE_PATH = "perfect_shot_{}.jpg"   # {} is replaced by a timestamp
COOLDOWN_SECONDS = 3                # minimum delay between saved shots
FRAME_DELAY = 0.2                   # ~5 analyses per second keeps the Pi cool
SHOW_LIVE_STATS = True

# Picamera2's "RGB888" format stores pixels in B, G, R order in memory.
# If your colours look swapped when you test, set this to False.
FRAME_IS_BGR = True

# ------------------------------------------------------------- helpers
def to_gray(frame):
    """ITU-R 601 weights (same as PIL's convert('L')), returned as uint8."""
    b, g, r = (0, 1, 2) if FRAME_IS_BGR else (2, 1, 0)
    gray = frame[..., r] * 0.299 + frame[..., g] * 0.587 + frame[..., b] * 0.114
    return gray.astype(np.uint8)

def save_frame(frame, filename):
    rgb = frame[..., ::-1] if FRAME_IS_BGR else frame
    Image.fromarray(np.ascontiguousarray(rgb[..., :3])).save(filename, quality=95)

# ------------------------------------------------------------- main loop
def main():
    cam = Picamera2()
    cam.configure(cam.create_preview_configuration(main={"format": "RGB888", "size": (640, 480)}))
    cam.start()
    time.sleep(2)                       # let auto-exposure settle

    threshold = CONFIG["pass_score"]
    last_save, shots = 0.0, 0
    print(f"HistoCam Pi - Smart Mode started. Saving only when score >= {threshold}. Ctrl+C to stop.\n")

    try:
        while True:
            frame = cam.capture_array()
            m = analyze_array(to_gray(frame))
            score, items = evaluate(m)

            if SHOW_LIVE_STATS:
                hint = max(items)[1] if items else "looks good"
                print(f"score={score}/10  mean={m['mean']:.0f}  std={m['std']:.0f}  "
                      f"dark={m['dark']:.1f}%  bright={m['bright']:.1f}%  | {hint:<30}", end="\r")

            now = time.time()
            if score >= threshold and now - last_save >= COOLDOWN_SECONDS:
                filename = SAVE_PATH.format(int(now))
                save_frame(frame, filename)     # saves the exact frame that was scored
                last_save, shots = now, shots + 1
                print(f"\n[{shots}] Saved {filename} (score {score}/10)")
            time.sleep(FRAME_DELAY)
    except KeyboardInterrupt:
        print(f"\nStopped. {shots} good shot(s) saved.")
    finally:
        cam.stop()

if __name__ == "__main__":
    main()
