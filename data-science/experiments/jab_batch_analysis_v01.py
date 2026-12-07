import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

for folder in [
    "preprocessing",
    "orientation",
    "sensor-fusion",
    "detection",
]:
    sys.path.insert(
        0, str(ROOT / "motion-engine" / folder)
    )

from imu_loader import load_imu_data
from stationary_detector import detect_stationary
from gravity import initial_orientation, compensate_gravity
from complementary_filter import fuse_orientation
from motion_energy import calculate_motion_energy
from punch_segmenter import segment_punches
from punch_features import extract_punch_features


DATASET_DIR = (
    ROOT / "datasets/sport/boxing/jab/left/shadow"
)


def analyze_session(file_path):

    data = load_imu_data(file_path)

    time = data["time"]
    acceleration = data["acceleration"]
    gyroscope = data["gyroscope"]

    stationary = detect_stationary(
        acceleration,
        gyroscope,
        time,
        angular_threshold=np.deg2rad(15),
        min_duration=0.1,
    )

    indices = np.flatnonzero(stationary)

    if len(indices) == 0:
        raise ValueError("No gravity reference candidate")

    start = indices[0]
    end = start + 1

    while end < len(stationary) and stationary[end]:
        end += 1

    reference = acceleration[start:end].mean(axis=0)

    rotation = initial_orientation(reference)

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

    result = calculate_motion_energy(
        linear_acceleration,
        gyroscope,
    )

    energy = result["energy"]

    segments = segment_punches(time, energy)

    speed = file_path.stem.split("_")[-2]

    records = []

    for i, segment in enumerate(segments, start=1):

        features = extract_punch_features(
            time,
            energy,
            linear_acceleration,
            gyroscope,
            segment,
        )

        records.append({
            "participant": "ale",
            "session": file_path.stem,
            "speed": speed,
            "candidate": i,
            "start_time": segment["start_time"],
            "end_time": segment["end_time"],
            **features,
        })

    summary = {
        "session": file_path.stem,
        "speed": speed,
        "expected": 20,
        "detected": len(segments),
        "difference": len(segments) - 20,
        "frequency": data["frequency"],
        "excluded_samples": int(start),
        "reference_duration": float(
            data["time"][end - 1]
            - data["time"][start]
        ),
    }

    return records, summary


# Analyze Ale's sessions only

all_records = []
all_summaries = []
failed_sessions = []

files = sorted(
    DATASET_DIR.glob("jab_left_shadow_*.csv")
)

print("BOXONE - Batch Analysis V0.1")
print("=" * 70)
print("Sessions found:", len(files))

for file_path in files:

    try:

        records, summary = analyze_session(file_path)

        all_records.extend(records)
        all_summaries.append(summary)

        print(
            f"{file_path.stem} | "
            f"Expected: {summary['expected']} | "
            f"Detected: {summary['detected']} | "
            f"Difference: {summary['difference']:+d}"
        )

    except Exception as error:

        failed_sessions.append(file_path.name)

        print(f"ERROR: {file_path.name}: {error}")


if not all_summaries:
    raise SystemExit("No sessions analyzed successfully")

summary_df = pd.DataFrame(all_summaries)
features_df = pd.DataFrame(all_records)


# Global results

print("\nGLOBAL RESULTS")
print("=" * 70)

print("Analyzed sessions:", len(summary_df))
print("Failed sessions:", len(failed_sessions))
print("Expected:", summary_df["expected"].sum())
print("Detected:", summary_df["detected"].sum())

print(
    "Absolute count error:",
    summary_df["difference"].abs().sum()
)


# Results by speed

print("\nRESULTS BY SPEED")
print("=" * 70)

print(
    summary_df.groupby("speed")[
        ["expected", "detected", "difference"]
    ].sum().to_string()
)


# Feature statistics

if not features_df.empty:

    columns = [
        "duration",
        "max_acceleration_g",
        "max_angular_velocity_deg",
        "peak_energy",
        "mean_energy",
        "energy_integral",
        "rms_energy",
        "energy_std",
        "angular_displacement_deg",
    ]

    for speed in ["slow", "medium", "fast"]:

        subset = features_df[
            features_df["speed"] == speed
        ]

        if subset.empty:
            continue

        print(f"\nFEATURES: {speed.upper()}")
        print("=" * 70)

        print(
            subset[columns]
            .describe()
            .round(3)
            .to_string()
        )


# Export results

output_dir = ROOT / "datasets/processed/jab_analysis"

output_dir.mkdir(parents=True, exist_ok=True)

summary_df.to_csv(
    output_dir / "session_summary.csv",
    index=False,
)

features_df.to_csv(
    output_dir / "candidate_features.csv",
    index=False,
)

print("\nResults saved to:", output_dir)