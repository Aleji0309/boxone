import numpy as np
from scipy.integrate import cumulative_trapezoid


def estimate_trajectory(
    time,
    linear_acceleration,
    correct_drift=True,
):

    time = np.asarray(time, dtype=float)

    acceleration = np.asarray(
        linear_acceleration,
        dtype=float,
    )

    if len(time) < 3:
        raise ValueError("Insufficient samples")

    if acceleration.shape != (len(time), 3):
        raise ValueError("Invalid acceleration shape")

    if not np.isfinite(acceleration).all():
        raise ValueError("Invalid acceleration values")

    if not np.isfinite(time).all():
        raise ValueError("Invalid timestamps")

    if np.any(np.diff(time) <= 0):
        raise ValueError("Invalid time sequence")

    time = time - time[0]

    duration = time[-1]

    # First integration: acceleration -> velocity

    raw_velocity = cumulative_trapezoid(
        acceleration,
        time,
        axis=0,
        initial=0,
    )

    velocity = raw_velocity.copy()

    # Experimental endpoint velocity correction

    if correct_drift:

        fraction = time / duration

        drift = (
            fraction[:, None]
            * raw_velocity[-1]
        )

        velocity -= drift

    # Second integration: velocity -> position

    position = cumulative_trapezoid(
        velocity,
        time,
        axis=0,
        initial=0,
    )

    return {
        "time": time,
        "raw_velocity": raw_velocity,
        "velocity": velocity,
        "position": position,
        "duration": duration,
        "velocity_correction": float(
            np.linalg.norm(raw_velocity[-1])
        ),
    }