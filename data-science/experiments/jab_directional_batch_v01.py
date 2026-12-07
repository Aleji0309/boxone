import sys
from pathlib import Path

import numpy as np
import pandas as pd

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

files = sorted(
    DATASET_DIR.glob("jab_left_shadow_*.csv")
)

records = []
cycle_records = []
failed_sessions = []

print("BOXONE - Directional Batch V0.2")
print("=" * 80)
print("Sessions found:", len(files))

for file_path in files:

    try:

        data = load_imu_data(file_path)

        gyro = np.rad2deg(data["gyroscope"])

        signature = calculate_angular_signature(
            gyro
        )

        result = segment_directional_cycles(
            data["time"],
            signature["projection"],
        )

        positive = result["positive_cycles"]
        negative = result["negative_cycles"]

        speed = file_path.stem.split("_")[-2]

        durations = [
            cycle["duration"]
            for cycle in positive
        ]

        record = {
            "session": file_path.stem,
            "speed": speed,
            "expected": 20,
            "positive_cycles": len(positive),
            "negative_cycles": len(negative),
            "difference": len(positive) - 20,
            "dominance": signature["dominance"],
            "threshold": result["threshold"],
            "median_duration": (
                float(np.median(durations))
                if durations else np.nan
            ),
        }

        records.append(record)

        for phase, cycles in [
            ("positive", positive),
            ("negative", negative),
        ]:

            for i, cycle in enumerate(
                cycles, start=1
            ):

                cycle_records.append({
                    "session": file_path.stem,
                    "speed": speed,
                    "phase": phase,
                    "candidate": i,
                    **cycle,
                })

        print(
            f"{file_path.stem} | "
            f"Expected: 20 | "
            f"Positive: {len(positive)} | "
            f"Negative: {len(negative)} | "
            f"Error: {record['difference']:+d} | "
            f"PCA: {signature['dominance']:.2%}"
        )

    except Exception as error:

        failed_sessions.append(file_path.name)

        print(
            f"ERROR: {file_path.name}: {error}"
        )


if not records:
    raise SystemExit("No sessions analyzed")


df = pd.DataFrame(records)

print("\nGLOBAL RESULTS")
print("=" * 80)

expected = df["expected"].sum()
detected = df["positive_cycles"].sum()

absolute_error = df["difference"].abs().sum()

print("Analyzed sessions:", len(df))
print("Failed sessions:", len(failed_sessions))
print("Expected:", expected)
print("Detected:", detected)
print("Absolute count error:", absolute_error)

print(
    "Relative count error:",
    f"{absolute_error / expected:.2%}"
)

print("\nRESULTS BY SPEED")
print("=" * 80)

print(
    df.groupby("speed")[
        [
            "expected",
            "positive_cycles",
            "negative_cycles",
            "difference",
        ]
    ].sum().to_string()
)

print("\nSESSION CHARACTERISTICS")
print("=" * 80)

print(
    df[
        [
            "session",
            "dominance",
            "threshold",
            "median_duration",
        ]
    ].round(3).to_string(index=False)
)


output_dir = (
    ROOT / "datasets/processed/directional_analysis"
)

output_dir.mkdir(
    parents=True,
    exist_ok=True,
)

df.to_csv(
    output_dir / "session_summary.csv",
    index=False,
)

pd.DataFrame(cycle_records).to_csv(
    output_dir / "directional_cycles.csv",
    index=False,
)

print("\nResults saved to:", output_dir)