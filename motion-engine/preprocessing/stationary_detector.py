import numpy as np

GRAVITY = 9.80665


def detect_stationary(
    acceleration,
    gyroscope,
    time,
    acceleration_tolerance=0.12 * GRAVITY,
    angular_threshold=np.deg2rad(10),
    min_duration=0.3,
    max_gap=0.03,
):
    acc_norm = np.linalg.norm(acceleration, axis=1)
    gyro_norm = np.linalg.norm(gyroscope, axis=1)

    acceleration_condition = (
        np.abs(acc_norm - GRAVITY)
        < acceleration_tolerance
    )

    gyroscope_condition = (
        gyro_norm < angular_threshold
    )

    candidates = (
        acceleration_condition & gyroscope_condition
    )

    stationary = np.zeros(len(time), dtype=bool)
    start = None

    for i in range(len(time)):
        gap = i > 0 and time[i] - time[i - 1] > max_gap

        if start is not None and (not candidates[i] or gap):
            if time[i - 1] - time[start] >= min_duration:
                stationary[start:i] = True

            start = None

        if candidates[i] and start is None:
            start = i

    if start is not None:
        if time[-1] - time[start] >= min_duration:
            stationary[start:] = True

    return stationary