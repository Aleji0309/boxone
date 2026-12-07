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
    "biomechanics",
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
from trajectory import estimate_trajectory
from trajectory_geometry import calculate_trajectory_geometry
from punch_boundaries import refine_punch_boundaries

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


# 2. Detect directional cycles

signature = calculate_angular_signature(
    np.rad2deg(gyroscope)
)

segmentation = segment_directional_cycles(
    time,
    signature["projection"],
)

cycles = segmentation["positive_cycles"]


# 3. Find gravity reference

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


# 4. Estimate orientation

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


# 5. Select a directional cycle

CANDIDATE = 6

if not 1 <= CANDIDATE <= len(cycles):
    raise ValueError("Invalid candidate")

cycle = cycles[CANDIDATE - 1]
boundaries = refine_punch_boundaries(
    time,
    linear_acceleration,
    gyroscope,
    cycle["start_time"],
    cycle["end_time"],
)

print("\nBOUNDARY REFINEMENT")
print("=" * 60)

print("Original start:", cycle["start_time"])
print("Refined start:", boundaries["start_time"])

print("Original end:", cycle["end_time"])
print("Refined end:", boundaries["end_time"])

print("Start cost:", boundaries["start_cost"])
print("End cost:", boundaries["end_cost"])

mask = (
    (time >= boundaries["start_time"])
    & (time <= boundaries["end_time"])
)

segment_time = time[mask]
segment_acceleration = linear_acceleration[mask]
segment_gyro = gyroscope[mask]


# 6. Reconstruct trajectory

result = estimate_trajectory(
    segment_time,
    segment_acceleration,
    correct_drift=True,
)

position = result["position"]
velocity = result["velocity"]

geometry = calculate_trajectory_geometry(
    position
)

speed = np.linalg.norm(
    velocity,
    axis=1,
)

reach_index = geometry["reach_index"]


# 7. Print results

print("BOXONE - 3D Trajectory V0.1")
print("=" * 60)

print("Dataset:", dataset.name)
print("Candidate:", CANDIDATE)
print("Start:", round(segment_time[0], 3))
print("End:", round(segment_time[-1], 3))
print("Samples:", len(segment_time))
print("Duration:", round(result["duration"], 3), "s")

print("\nKINEMATIC ESTIMATES")
print("=" * 60)

print("Maximum speed:", round(speed.max(), 3), "m/s")

print(
    "Velocity correction:",
    round(result["velocity_correction"], 3),
    "m/s",
)

print(
    "Initial angular speed:",
    round(np.rad2deg(np.linalg.norm(segment_gyro[0])), 2),
    "deg/s",
)

print(
    "Final angular speed:",
    round(np.rad2deg(np.linalg.norm(segment_gyro[-1])), 2),
    "deg/s",
)

print("\nGEOMETRIC ESTIMATES")
print("=" * 60)

for key, value in geometry.items():

    if isinstance(value, np.ndarray):
        print(key, ":", value.round(4))

    elif isinstance(value, float):
        print(key, ":", round(value, 4))

    else:
        print(key, ":", value)


# 8. Plot 3D trajectory

fig = plt.figure(figsize=(13, 10))

ax = fig.add_subplot(
    111,
    projection="3d",
)

points = ax.scatter(
    position[:, 0],
    position[:, 1],
    position[:, 2],
    c=result["time"],
    cmap="plasma",
    s=18,
)

ax.plot(
    position[:, 0],
    position[:, 1],
    position[:, 2],
    color="#9333EA",
    alpha=0.4,
)

ax.scatter(
    *position[0],
    color="#22C55E",
    s=130,
    label="Start",
)

ax.scatter(
    *position[reach_index],
    color="#06B6D4",
    s=130,
    label="Maximum reach",
)

ax.scatter(
    *position[-1],
    color="#EF4444",
    s=130,
    label="End",
)

span = max(float(np.ptp(position, axis=0).max()), 0.01)
center = (position.max(axis=0) + position.min(axis=0)) / 2

ax.set_xlim(center[0] - span / 2, center[0] + span / 2)
ax.set_ylim(center[1] - span / 2, center[1] + span / 2)
ax.set_zlim(center[2] - span / 2, center[2] + span / 2)

ax.set_box_aspect([1, 1, 1])

ax.set_xlabel("X (m)")
ax.set_ylabel("Y (m)")
ax.set_zlabel("Z (m)")

ax.set_title(
    f"BOXONE - Experimental Jab Trajectory #{CANDIDATE}"
)

fig.colorbar(
    points,
    ax=ax,
    label="Time (s)",
    shrink=0.7,
)

ax.legend()

plt.tight_layout()
# 9. Temporal diagnostics

fig2, axes = plt.subplots(
    4,
    1,
    figsize=(15, 10),
    sharex=True,
)

margin = 0.5

context_mask = (
    (time >= cycle["start_time"] - margin)
    & (time <= cycle["end_time"] + margin)
)

context_time = time[context_mask]

# Directional projection

axes[0].plot(
    data["time"],
    signature["projection"],
    color="#9333EA",
)

axes[0].axhline(
    0,
    color="gray",
    linestyle="--",
)

axes[0].set_ylabel("Projection (deg/s)")


# Angular magnitude

angular_magnitude = np.rad2deg(
    np.linalg.norm(
        gyroscope[context_mask],
        axis=1,
    )
)

axes[1].plot(
    context_time,
    angular_magnitude,
    color="#06B6D4",
)

axes[1].set_ylabel("Gyroscope (deg/s)")


# Linear acceleration

acceleration_magnitude = np.linalg.norm(
    linear_acceleration[context_mask],
    axis=1,
)

axes[2].plot(
    context_time,
    acceleration_magnitude,
    color="#F59E0B",
)

axes[2].set_ylabel("Acceleration (m/s²)")


# Estimated linear speed

raw_speed = np.linalg.norm(
    result["raw_velocity"],
    axis=1,
)

axes[3].plot(
    segment_time,
    raw_speed,
    color="#EF4444",
    label="Uncorrected speed",
)

axes[3].plot(
    segment_time,
    speed,
    color="#22C55E",
    label="Corrected speed",
)

axes[3].set_ylabel("Speed (m/s)")
axes[3].set_xlabel("Time (s)")
axes[3].legend()


# Segment boundaries

for ax in axes:

    ax.axvline(
        segment_time[0],
        color="#22C55E",
        linestyle="--",
    )

    ax.axvline(
        segment_time[-1],
        color="#EF4444",
        linestyle="--",
    )

    ax.axvline(
        segment_time[reach_index],
        color="#06B6D4",
        linestyle=":",
    )

    ax.set_xlim(
        cycle["start_time"] - margin,
        cycle["end_time"] + margin,
    )

    ax.grid(alpha=0.2)


fig2.suptitle(
    "BOXONE - Punch Boundary Diagnostics",
    fontsize=18,
)

fig2.tight_layout()
plt.show()