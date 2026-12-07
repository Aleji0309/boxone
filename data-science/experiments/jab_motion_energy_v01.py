import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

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


# 1. Load dataset

dataset = (
    ROOT
    / "datasets/sport/boxing/jab/left/shadow"
    / "jab_left_shadow_slow_001.csv"
)

data = load_imu_data(dataset)

time = data["time"]
acceleration = data["acceleration"]
gyroscope = data["gyroscope"]


# 2. Find gravity reference

stationary = detect_stationary(
    acceleration,
    gyroscope,
    time,
    angular_threshold=np.deg2rad(15),
    min_duration=0.1,
)

indices = np.flatnonzero(stationary)

if len(indices) == 0:
    raise ValueError("No gravity reference candidate found")

start = indices[0]
end = start + 1

while end < len(stationary) and stationary[end]:
    end += 1

reference = acceleration[start:end].mean(axis=0)
reference_start_index = start
reference_end_index = end

initial_rotation = initial_orientation(reference)


# 3. Prepare signals

time = time[start:]
acceleration = acceleration[start:]
gyroscope = gyroscope[start:]

dt = data["dt"][start:].copy()
dt[0] = 0


# 4. Sensor fusion

quaternions = fuse_orientation(
    acceleration,
    gyroscope,
    dt,
    initial_rotation,
)


# 5. Gravity compensation

linear_acceleration = compensate_gravity(
    acceleration,
    quaternions,
)


# 6. Motion energy

result = calculate_motion_energy(
    linear_acceleration,
    gyroscope,
)

energy = result["energy"]

segments = segment_punches(time, energy)
print("\nBOXONE - Candidate Features")
print("=" * 90)

for i, segment in enumerate(segments, start=1):

    start = segment["start_index"]
    end = segment["end_index"] + 1

    t = time[start:end]
    e = energy[start:end]

    acc = result["acceleration_magnitude"][start:end]
    gyro = result["angular_magnitude"][start:end]

    duration = t[-1] - t[0]

    accumulated_energy = np.trapezoid(e, t)

    print(
        f"#{i:02d} | "
        f"Duration: {duration:.3f}s | "
        f"Acc: {acc.max() / 9.80665:.3f}g | "
        f"Gyro: {np.rad2deg(gyro.max()):.1f}°/s | "
        f"Peak: {e.max():.3f} | "
        f"Mean: {e.mean():.3f} | "
        f"Integral: {accumulated_energy:.3f}"
    )

print("\nBOXONE - Punch Detection")
print("=" * 50)

print("Expected punches: 20")
print("Detected candidates:", len(segments))

for i, segment in enumerate(segments, start=1):

    print(
        f"Candidate {i:02d} | "
        f"Start: {segment['start_time']:.2f}s | "
        f"End: {segment['end_time']:.2f}s | "
        f"Duration: {segment['duration']:.2f}s | "
        f"Peak: {segment['peak_energy']:.2f}"
    )

# 7. Statistics

print("BOXONE - Jab Motion Energy V0.1")
print("=" * 50)

print("Dataset:", dataset.name)
print("Expected punches: 20")
print("Original samples:", data["sample_count"])
print("Analyzed samples:", len(time))

print("Excluded samples:", reference_start_index)

print(
    "Reference start:",
    data["time"][reference_start_index],
)

print(
    "Reference duration:",
    data["time"][reference_end_index - 1]
    - data["time"][reference_start_index],
)
print("Frequency:", round(data["frequency"], 2), "Hz")

print("\nMotion energy statistics")

for percentile in [10, 25, 50, 75, 90, 95, 99]:
    value = np.percentile(energy, percentile)
    print(f"P{percentile}: {value:.4f}")

print(f"Maximum: {energy.max():.4f}")


# 8. Visualization

fig, axes = plt.subplots(
    3, 1,
    figsize=(15, 10),
    sharex=True,
)

axes[0].plot(
    time,
    result["normalized_acceleration"],
    color="#A855F7",
)

axes[0].set_title("Normalized Linear Acceleration")
axes[0].set_ylabel("Acceleration / g")


axes[1].plot(
    time,
    np.rad2deg(result["angular_magnitude"]),
    color="#06B6D4",
)

axes[1].set_title("Angular Velocity")
axes[1].set_ylabel("deg/s")


axes[2].plot(
    time,
    energy,
    color="#7C3AED",
)

axes[2].set_title("BOXONE Motion Energy")
axes[2].set_ylabel("Activity index")
axes[2].set_xlabel("Time (s)")


for ax in axes:
    ax.grid(alpha=0.2)

fig.suptitle(
    "BOXONE - Left Jab - Slow - Session 001",
    fontsize=16,
)

for i, segment in enumerate(segments, start=1):

    axes[2].axvspan(
        segment["start_time"],
        segment["end_time"],
        color="#22C55E",
        alpha=0.20,
    )

    midpoint = (
        segment["start_time"] + segment["end_time"]
    ) / 2

    axes[2].text(
        midpoint,
        energy.max() * 1.03,
        str(i),
        ha="center",
        fontsize=9,
    )

axes[2].set_ylim(0, energy.max() * 1.15)

plt.tight_layout()
plt.show()