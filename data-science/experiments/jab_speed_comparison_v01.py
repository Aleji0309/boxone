import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(
    0,
    str(ROOT / "motion-engine/preprocessing")
)

from imu_loader import load_imu_data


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

    gyro = np.rad2deg(data["gyroscope"])

    magnitude = np.linalg.norm(
        gyro,
        axis=1,
    )

    print(f"\nBOXONE - {speed.upper()}")
    print("=" * 50)

    print("Samples:", len(time))
    print("Duration:", round(time[-1], 3))
    print("Frequency:", round(data["frequency"], 2))

    print("Maximum X:", np.abs(gyro[:, 0]).max())
    print("Maximum Y:", np.abs(gyro[:, 1]).max())
    print("Maximum Z:", np.abs(gyro[:, 2]).max())

    print("Magnitude max:", magnitude.max())

    for percentile in [10, 25, 50, 75, 90, 95, 99]:

        value = np.percentile(
            magnitude,
            percentile,
        )

        print(f"P{percentile}: {value:.2f}")

    ax.plot(
        time,
        magnitude,
        color="#9333EA",
        linewidth=1,
    )

    ax.set_title(f"Jab - {speed.upper()}")
    ax.set_ylabel("Angular velocity (deg/s)")
    ax.set_xlabel("Time (s)")
    ax.grid(alpha=0.2)

fig.suptitle(
    "BOXONE - Angular Motion Comparison",
    fontsize=18,
)

plt.tight_layout()

plt.savefig(
    "jab_speed_comparison_v01.png",
    dpi=200,
    bbox_inches="tight",
)

plt.show()