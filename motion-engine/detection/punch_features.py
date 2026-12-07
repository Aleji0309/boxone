import numpy as np

GRAVITY = 9.80665


def extract_punch_features(
    time,
    energy,
    linear_acceleration,
    gyroscope,
    segment,
):
    start = segment["start_index"]
    end = segment["end_index"] + 1

    t = time[start:end]
    e = energy[start:end]

    acc = np.linalg.norm(
        linear_acceleration[start:end],
        axis=1,
    )

    gyro = np.linalg.norm(
        gyroscope[start:end],
        axis=1,
    )

    duration = t[-1] - t[0]

    if duration <= 0:
        raise ValueError("Invalid segment duration")

    integral = np.trapezoid(e, t)

    rms_energy = np.sqrt(
        np.trapezoid(e ** 2, t) / duration
    )

    return {
        "duration": float(duration),
        "max_acceleration_g": float(
            acc.max() / GRAVITY
        ),
        "max_angular_velocity_deg": float(
            np.rad2deg(gyro.max())
        ),
        "peak_energy": float(e.max()),
        "mean_energy": float(integral / duration),
        "energy_integral": float(integral),
        "rms_energy": float(rms_energy),
        "energy_std": float(e.std()),
        "angular_displacement_deg": float(
            np.rad2deg(np.trapezoid(gyro, t))
        ),
    }