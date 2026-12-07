import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]

for folder in [
    "preprocessing",
    "orientation",
    "sensor-fusion",
    "biomechanics",
    "detection",
]:
    sys.path.insert(
        0,
        str(ROOT / "motion-engine" / folder),
    )

from imu_loader import load_imu_data
from stationary_detector import detect_stationary
from gravity import initial_orientation, compensate_gravity
from complementary_filter import fuse_orientation
from angular_signature import calculate_angular_signature
from directional_segmenter import segment_directional_cycles
from acceleration_geometry import calculate_acceleration_geometry


DATASET_DIR = (
    ROOT / "datasets/sport/boxing/jab/left/shadow"
)

files = sorted(
    DATASET_DIR.glob("jab_left_shadow_*.csv")
)

records = []
failed_sessions = []

print("BOXONE - Acceleration Geometry V0.1")
print("=" * 80)

for file_path in files:

    try:

        data = load_imu_data(file_path)

        time = data["time"]
        acceleration = data["acceleration"]
        gyroscope = data["gyroscope"]

        # Directional segmentation

        signature = calculate_angular_signature(
            np.rad2deg(gyroscope)
        )

        segmentation = segment_directional_cycles(
            time,
            signature["projection"],
        )

        cycles = segmentation["positive_cycles"]

        # Gravity reference

        stationary = detect_stationary(
            acceleration,
            gyroscope,
            time,
            angular_threshold=np.deg2rad(15),
            min_duration=0.1,
        )

        indices = np.flatnonzero(stationary)

        if len(indices) == 0:
            raise ValueError(
                "No gravity reference candidate"
            )

        start = indices[0]
        end = start + 1

        while end < len(stationary) and stationary[end]:
            end += 1

        reference = acceleration[start:end].mean(
            axis=0
        )

        rotation = initial_orientation(reference)

        # Orientation and gravity compensation

        time = time[start:]
        acceleration = acceleration[start:]
        gyroscope = gyroscope[start:]

        dt = data["dt"][start:].copy()
        dt[0] = 0

        quaternions = fuse_orientation(
            acceleration,
            gyroscope,
            dt,
            rotation,
        )

        linear_acceleration = compensate_gravity(
            acceleration,
            quaternions,
        )

        speed = file_path.stem.split("_")[-2]

        analyzed = 0

        # Geometry per candidate

        for i, cycle in enumerate(cycles, start=1):

            if cycle["start_time"] < time[0]:
                continue

            mask = (
                (time >= cycle["start_time"])
                & (time <= cycle["end_time"])
            )

            segment = linear_acceleration[mask]

            if len(segment) < 10:
                continue

            geometry = calculate_acceleration_geometry(
                segment
            )

            records.append({
                "session": file_path.stem,
                "speed": speed,
                "candidate": i,
                "duration": cycle["duration"],
                "dominance": geometry["dominance"],
                "linearity": geometry["linearity"],
                "planarity": geometry["planarity"],
                "isotropy": geometry["isotropy"],
                "elevation": geometry["axis_elevation_deg"],
            })

            analyzed += 1

        print(
            f"{file_path.stem} | "
            f"Candidates: {len(cycles)} | "
            f"Analyzed: {analyzed}"
        )

    except Exception as error:

        failed_sessions.append(file_path.name)

        print(f"ERROR: {file_path.name}: {error}")


if not records:
    raise SystemExit("No candidates analyzed")


df = pd.DataFrame(records)

print("\nGLOBAL RESULTS")
print("=" * 80)

print("Sessions found:", len(files))
print("Failed sessions:", len(failed_sessions))
print("Candidates analyzed:", len(df))

metrics = [
    "dominance",
    "linearity",
    "planarity",
    "isotropy",
    "elevation",
]

for speed in ["slow", "medium", "fast"]:

    subset = df[df["speed"] == speed]

    print(f"\nGEOMETRY: {speed.upper()}")
    print("=" * 80)

    print(
        subset[metrics]
        .describe()
        .round(4)
        .to_string()
    )


# Save results

output_dir = (
    ROOT / "datasets/processed/acceleration_geometry"
)

output_dir.mkdir(
    parents=True,
    exist_ok=True,
)

df.to_csv(
    output_dir / "jab_geometry_features.csv",
    index=False,
)

print("\nResults saved to:", output_dir)


# Visualization

fig, axes = plt.subplots(
    2,
    3,
    figsize=(16, 9),
)

speeds = ["slow", "medium", "fast"]

for ax, metric in zip(axes.flat, metrics):

    values = [
        df.loc[df["speed"] == speed, metric].to_numpy()
        for speed in speeds
    ]

    ax.boxplot(
        values,
        tick_labels=speeds,
        patch_artist=True,
        boxprops={
            "facecolor": "#9333EA",
            "alpha": 0.5,
        },
        medianprops={
            "color": "#111827",
            "linewidth": 2,
        },
    )

    ax.set_title(metric.capitalize())
    ax.grid(alpha=0.2)

axes.flat[-1].axis("off")

fig.suptitle(
    "BOXONE - Mathematical Acceleration Geometry",
    fontsize=18,
)

plt.tight_layout()
plt.show()