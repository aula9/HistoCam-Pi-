# HistoCam Pi

A photo-quality checker built on **pure statistics** - no AI, no training data.
It converts an image to grayscale, reads its histogram, and scores the shot 0-10
with plain-language advice. Every lost point is printed, so you can verify it by hand.

![pipeline](docs/histocam_diagram.png)

## How it works
| Metric | Formula | Meaning |
|---|---|---|
| Brightness | `mean(pixels)` | average light level |
| Contrast | `std(pixels)` | how spread out the tones are |
| Clipping | `% of pixels <= 10 or >= 245` | crushed shadows / blown highlights |

The 10/245 thresholds (instead of exactly 0/255) allow for JPEG compression noise.
All thresholds are in the `CONFIG` dictionary at the top of `analyze.py`.

## Status
| Feature | Status |
|---|---|
| Image analysis, histogram, 0-10 score, advice | Working and tested on sample images |
| Smart Mode (save only score >= 7) | Simulated on image files (`smart_mode_demo.py`) |
| Live loop (`smart_capture.py`) | Experimental - logic verified with a simulated camera, NOT yet tested on real hardware |
| Web dashboard | Planned |

> The sample images in `samples/` are AI-generated, not captured by a Pi camera.

## Run
```bash
pip install -r requirements.txt     # on Raspberry Pi OS: sudo apt install python3-numpy python3-matplotlib python3-pil
python3 analyze.py                  # analyze ./samples (shows windows, saves PNGs in ./results)
python3 analyze.py --nogui          # no windows
python3 smart_mode_demo.py          # simulate Smart Mode on image files
python3 smart_capture.py            # live camera loop (Raspberry Pi only, experimental)
```

## Sample results
| Image | Scenario | Score |
|---|---|---|
| good.jpg | balanced | 9/10 |
| flat.jpg | low contrast | 6/10 |
| dark.jpg | low light | 3/10 |
| clipping.jpg | clipped shadows and highlights | 3/10 |

## Limitations
- A deliberately dark scene (night, silhouette) will be penalised.
- A grayscale histogram can hide clipping in a single colour channel.
- Thresholds are rough defaults and may need tuning per scene.
