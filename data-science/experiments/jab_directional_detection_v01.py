import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]

for folder in [
    "preprocessing",
    "biomechanics",
    "detection",
]:
    sys.path.insert(
        0,
        str(ROOT / "motion-engine" / folder),
    )

from imu_loader import load_imu_data
from angular_signature import calculate_angular_signature
from directional_segmenter import segment_directional_cycles


DATASET_DIR = (
    ROOT / "datasets/sport/boxing/jab/left/shadow"
)

speeds = ["slow", "medium", "fast"]

fig, axes = plt.subplots(
    3,
    1,
    figsize=(16, 10),
)

for ax, speed in zip(axes, speeds):

    dataset = (
        DATASET_DIR
        / f"jab_left_shadow_{speed}_001.csv"
    )

    data = load_imu_data(dataset)

    gyro = np.rad2deg(data["gyroscope"])

    signature = calculate_angular_signature(gyro)

    result = segment_directional_cycles(
        data["time"],
        signature["projection"],
    )

    positive = result["positive_cycles"]
    negative = result["negative_cycles"]

    threshold = result["threshold"]

    print(f"\nBOXONE - {speed.upper()}")
    print("=" * 60)

    print("Expected punches: 20")
    print("Positive cycles:", len(positive))
    print("Negative cycles:", len(negative))
    print("Threshold:", round(threshold, 2))

    ax.plot(
        result["time"],
        result["signal"],
        color="#9333EA",
        linewidth=1,
    )

    ax.axhline(
        threshold,
        color="#22C55E",
        linestyle="--",
    )

    ax.axhline(
        -threshold,
        color="#22C55E",
        linestyle="--",
    )

    ax.axhline(
        0,
        color="gray",
        alpha=0.5,
    )

    for i, cycle in enumerate(positive, start=1):

        ax.axvspan(
            cycle["start_time"],
            cycle["end_time"],
            color="#22C55E",
            alpha=0.12,
        )

        ax.text(
            cycle["middle_time"],
            ax.get_ylim()[1] * 0.85,
            str(i),
            ha="center",
            fontsize=8,
        )

    ax.set_title(
        f"{speed.upper()} | "
        f"Positive: {len(positive)} | "
        f"Negative: {len(negative)}"
    )

    ax.set_ylabel("Angular velocity (deg/s)")
    ax.set_xlabel("Time (s)")
    ax.grid(alpha=0.2)

fig.suptitle(
    "BOXONE - Directional Segmentation V0.2",
    fontsize=18,
)

plt.tight_layout()
plt.show()