"""
HistoCam Pi - analyze.py
Reads a photo's histogram and judges its quality (brightness, contrast, clipping),
then gives plain-language photography advice.

Author: Aula
Project: HistoCam Pi 
"""

from PIL import Image
import numpy as np
import matplotlib.pyplot as plt


# ------------------------- Image analysis -------------------------

def analyze_image(path):
    """Load an image and compute its histogram statistics.

    Returns the grayscale pixel array plus four quality metrics:
      mean        -> average brightness  (0 = black, 255 = white)
      std         -> contrast (how spread out the pixel values are)
      dark_clip   -> % of pixels stuck in deep shadow (<= 10)
      bright_clip -> % of pixels blown out to near-white (>= 245)
    """
    img = Image.open(path).convert("L")
    img.thumbnail((800, 800))              # downscale: same stats, much faster on a Pi
    data = np.asarray(img, dtype=np.uint8)

    mean, std = data.mean(), data.std()
    dark_clip = (data <= 10).mean() * 100     # % of crushed-shadow pixels
    bright_clip = (data >= 245).mean() * 100  # % of blown-highlight pixels
    return data, mean, std, dark_clip, bright_clip


# ------------------------- Diagnosis engine -------------------------

def diagnose(mean, std, dark_clip, bright_clip):
    """Translate the raw metrics into a list of problems and matching advice."""
    problems, advice = [], []

    # Brightness: where does the histogram hump sit?
    if mean < 70:
        problems.append("Image is too dark")
        advice.append("Add more light or increase exposure time")
    elif mean > 185:
        problems.append("Image is too bright")
        advice.append("Reduce light or exposure time")

    # Contrast: how WIDE is the hump?
    # Only warn when brightness is mid-range - a snowy scene or a clear
    # night sky is legitimately low-contrast.
    if std < 35 and 70 <= mean <= 185:
        problems.append("Low contrast (flat image)")
        advice.append("Use side lighting or change the background")

    # Clipping: what touches the edges of the histogram?
    if bright_clip > 5:
        problems.append(f"Blown highlights ({bright_clip:.1f}% of pixels)")
        advice.append("Lower exposure compensation by -1 step")
    if dark_clip > 5:
        problems.append(f"Crushed shadows ({dark_clip:.1f}% of pixels)")
        advice.append("Add fill light, or enable HDR if the camera supports it")

    return problems, advice


def quality_score(mean, std, dark_clip, bright_clip):
    """Convert metrics into a single 0-10 score.

    Smart Mode uses this to auto-capture only when score >= 7.
    The same contrast condition as diagnose() is reused here,
    so the score never contradicts the diagnosis.
    """
    score = 10.0
    if mean < 70 or mean > 185:   score -= 3
    elif mean < 90 or mean > 170: score -= 1
    if std < 35 and 70 <= mean <= 185: score -= 2.5
    score -= min(max(dark_clip, bright_clip) / 4, 3)  # clip penalty, capped at 3
    return max(round(score), 0)


# ------------------------- Display & report -------------------------

def show_result(path):
    """Analyze a photo, draw it next to its histogram, and print the verdict."""
    data, mean, std, dark, bright = analyze_image(path)
    problems, advice = diagnose(mean, std, dark, bright)

    # Photo + histogram side by side
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.imshow(data, cmap="gray")
    ax1.set_title("Grayscale image")
    ax1.axis("off")
    ax2.hist(data.ravel(), bins=256, range=(0, 255), color="gray")
    ax2.set_title(f"Histogram   mean={mean:.0f}  std={std:.0f}")
    ax2.set_xlabel("Pixel value (0 = black, 255 = white)")
    ax2.set_ylabel("Pixel count")
    plt.tight_layout()
    plt.show()

    # Report
    print(f"Quality score: {quality_score(mean, std, dark, bright)}/10")

    # Honest verification: recompute the mean by hand and compare with numpy.
    # This project promises every decision can be checked with a calculator.
    manual = data.sum() / data.size
    print(f"Manual check: sum/count = {manual:.1f}  (numpy mean = {mean:.1f})")

    if problems:
        print("Retake recommended:")
        for p in problems:
            print("  -", p)
        for a in advice:
            print("  Tip:", a)
    else:
        print("Good image - no retake needed.")


if __name__ == "__main__":
    show_result("photo.jpg")
