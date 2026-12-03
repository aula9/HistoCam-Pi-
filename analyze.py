"""HistoCam Pi - histogram-based photo quality engine (no AI, just statistics)."""
import os, sys, glob
from PIL import Image
import numpy as np
import matplotlib
import matplotlib.pyplot as plt

PASS_SCORE = 7          # Smart Mode threshold
DARK_T, BRIGHT_T = 10, 245

# ---------------------------------------------------------------- analysis
def analyze_image(path):
    img = Image.open(path).convert("L")
    img.thumbnail((800, 800))
    data = np.asarray(img, dtype=np.uint8)
    return data, dict(
        mean=float(data.mean()),
        std=float(data.std()),
        dark=float((data <= DARK_T).mean() * 100),
        bright=float((data >= BRIGHT_T).mean() * 100),
    )

# ---------------------------------------------------------------- scoring
def evaluate(m):
    """Returns score, list of (penalty, problem, advice). Every point is traceable."""
    items = []
    if m["mean"] < 70:
        items.append((3, "Image is too dark", "Add light, open the aperture or raise ISO"))
    elif m["mean"] > 185:
        items.append((3, "Image is too bright", "Reduce light or exposure time"))
    elif m["mean"] < 90 or m["mean"] > 170:
        items.append((1, "Brightness slightly off", "Nudge exposure compensation by 1/3 stop"))

    if m["std"] < 35 and 70 <= m["mean"] <= 185:
        items.append((3, "Low contrast (flat image)", "Use side lighting or avoid backlight"))

    if m["bright"] > 5:
        items.append((min(m["bright"] / 3, 3), f"Blown highlights ({m['bright']:.1f}%)",
                      "Lower exposure compensation by -1"))
    if m["dark"] > 5:
        items.append((min(m["dark"] / 3, 3), f"Crushed shadows ({m['dark']:.1f}%)",
                      "Add fill light or enable HDR"))

    score = 10 - sum(p for p, _, _ in items)
    # minor clipping below 5% still costs a little
    score -= min(m["dark"], 5) / 10 + min(m["bright"], 5) / 10
    return max(int(score + 0.5), 0), items

# ---------------------------------------------------------------- report
def report(path, save_dir=None, show=False):
    data, m = analyze_image(path)
    score, items = evaluate(m)
    ok = score >= PASS_SCORE
    name = os.path.basename(path)

    print(f"\n{'='*52}\n{name}\n{'='*52}")
    print(f"Score {score}/10  ->  {'PASS (Smart Mode saves it)' if ok else 'RETAKE (Smart Mode discards it)'}")
    print(f"Brightness(mean)={m['mean']:.1f}  Contrast(std)={m['std']:.1f}  "
          f"Dark clip={m['dark']:.1f}%  Bright clip={m['bright']:.1f}%")
    for p, prob, adv in items:
        print(f"  -{p:.1f}  {prob}  ->  {adv}")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1, 1.25]})
    a1.imshow(data, cmap="gray", vmin=0, vmax=255); a1.axis("off")
    a1.set_title(name, fontsize=10)

    a2.hist(data.ravel(), bins=64, range=(0, 255), color="#455A64")
    a2.axvspan(0, DARK_T, color="#1565C0", alpha=.25, label=f"shadow clip ({m['dark']:.1f}%)")
    a2.axvspan(BRIGHT_T, 255, color="#C62828", alpha=.25, label=f"highlight clip ({m['bright']:.1f}%)")
    a2.axvline(m["mean"], color="#EF6C00", lw=2, ls="--", label=f"mean {m['mean']:.0f}")
    a2.set_xlim(0, 255); a2.set_xlabel("Pixel value (0 black -> 255 white)"); a2.set_ylabel("Pixels")
    a2.legend(fontsize=8, loc="upper center")
    color = "#2E7D32" if ok else "#C62828"
    a2.set_title(f"Score {score}/10 - {'GOOD' if ok else 'RETAKE'}   (std {m['std']:.0f})",
                 color=color, fontweight="bold")
    fig.tight_layout()
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)
        fig.savefig(os.path.join(save_dir, f"result_{os.path.splitext(name)[0]}.png"), dpi=130)
    if show: plt.show()
    plt.close(fig)
    return score

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show = "--nogui" not in sys.argv      # windows are shown by default
    if not show:
        matplotlib.use("Agg")
    files = args or sorted(glob.glob("img*.jpg"))
    for f in files:
        if os.path.exists(f):
            report(f, save_dir="results", show=show)
        else:
            print("Not found:", f)
