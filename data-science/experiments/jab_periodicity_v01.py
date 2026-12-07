import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]

for folder in ["preprocessing", "detection"]:

    sys.path.insert(
        0,
        str(ROOT / "motion-engine" / folder),
    )

from imu_loader import load_imu_data
from periodicity import detect_periods


DATASET_DIR = (
    ROOT / "datasets/sport/boxing/jab/left/shadow"
)

speeds = ["slow", "medium", "fast"]

fig, axes = plt.subplots(
    3,
    1,
    figsize=(15, 10),
)

for ax, speed in zip(axes, speeds):

    dataset = (
        DATASET_DIR
        / f"jab_left_shadow_{speed}_001.csv"
    )

    data = load_imu_data(dataset)

    gyro = np.rad2deg(data["gyroscope"])

    magnitude = np.linalg.norm(
        gyro,
        axis=1,
    )

    # Resample to a uniform time grid

    frequency = 100.0

    uniform_time = np.arange(
        0,
        data["time"][-1],
        1 / frequency,
    )

    uniform_signal = np.interp(
        uniform_time,
        data["time"],
        magnitude,
    )

    result = detect_periods(
        uniform_signal,
        frequency,
    )

    print(f"\nBOXONE - {speed.upper()}")
    print("=" * 60)

    for i, candidate in enumerate(
        result["periods"][:5],
        start=1,
    ):

        period = candidate["period"]

        print(
            f"#{i} | "
            f"Period: {period:.3f}s | "
            f"Correlation: "
            f"{candidate['correlation']:.3f} | "
            f"Cycles/min: {60 / period:.2f}"
        )

    ax.plot(
        result["lags"],
        result["correlation"],
        color="#9333EA",
    )

    for candidate in result["periods"][:5]:

        ax.scatter(
            candidate["period"],
            candidate["correlation"],
            color="#22C55E",
            s=60,
        )

    ax.set_xlim(0, 3)
    ax.set_ylim(-1, 1)
    ax.set_title(f"Jab periodicity - {speed.upper()}")
    ax.set_xlabel("Lag (seconds)")
    ax.set_ylabel("Autocorrelation")
    ax.grid(alpha=0.2)

fig.suptitle(
    "BOXONE - Mathematical Motion Periodicity",
    fontsize=18,
)

plt.tight_layout()
plt.show()