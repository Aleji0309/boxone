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
from periodicity import detect_periods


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

    time = data["time"]

    gyro = np.rad2deg(
        data["gyroscope"]
    )

    result = calculate_angular_signature(
        gyro
    )

    projection = result["projection"]

    print(f"\nBOXONE - {speed.upper()}")
    print("=" * 60)

    print(
        "Principal axis:",
        result["principal_axis"].round(4),
    )

    print(
        "Explained variance:",
        result["explained_variance"].round(4),
    )

    print(
        "Dominance:",
        round(result["dominance"] * 100, 2),
        "%",
    )

    frequency = 100.0

    uniform_time = np.arange(
        0,
        time[-1],
        1 / frequency,
    )

    uniform_signal = np.interp(
        uniform_time,
        time,
        projection,
    )

    periodicity = detect_periods(
        uniform_signal,
        frequency,
    )

    print("\nDirectional periodicity:")

    for candidate in periodicity["periods"][:5]:

        print(
            f"Period: {candidate['period']:.3f}s | "
            f"Correlation: "
            f"{candidate['correlation']:.3f}"
        )

    ax.plot(
        time,
        projection,
        color="#9333EA",
        linewidth=1,
    )

    ax.axhline(
        0,
        color="gray",
        linestyle="--",
    )

    ax.fill_between(
        time,
        projection,
        0,
        where=projection >= 0,
        color="#9333EA",
        alpha=0.25,
    )

    ax.fill_between(
        time,
        projection,
        0,
        where=projection < 0,
        color="#06B6D4",
        alpha=0.25,
    )

    ax.set_title(
        f"Jab angular signature - {speed.upper()}"
    )

    ax.set_ylabel("Angular velocity (deg/s)")
    ax.set_xlabel("Time (s)")
    ax.grid(alpha=0.2)

fig.suptitle(
    "BOXONE - Directional Angular Signature",
    fontsize=18,
)

plt.tight_layout()
plt.show()