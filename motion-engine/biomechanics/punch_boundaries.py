import numpy as np

GRAVITY = 9.80665
ANGULAR_REFERENCE = np.deg2rad(180)


def refine_punch_boundaries(
    time,
    linear_acceleration,
    gyroscope,
    start_time,
    end_time,
    search_window=0.20,
):

    acceleration_magnitude = np.linalg.norm(
        linear_acceleration,
        axis=1,
    )

    angular_magnitude = np.linalg.norm(
        gyroscope,
        axis=1,
    )

    cost = (
        (acceleration_magnitude / GRAVITY) ** 2
        + (angular_magnitude / ANGULAR_REFERENCE) ** 2
    )

    def find_boundary(target):

        candidates = np.flatnonzero(
            np.abs(time - target) <= search_window
        )

        if len(candidates) == 0:
            raise ValueError("No boundary candidates")

        index = candidates[
            np.argmin(cost[candidates])
        ]

        return int(index)

    start_index = find_boundary(start_time)
    end_index = find_boundary(end_time)

    if end_index <= start_index:
        raise ValueError("Invalid refined boundaries")

    return {
        "start_index": start_index,
        "end_index": end_index,
        "start_time": float(time[start_index]),
        "end_time": float(time[end_index]),
        "start_cost": float(cost[start_index]),
        "end_cost": float(cost[end_index]),
        "duration": float(
            time[end_index] - time[start_index]
        ),
        "cost": cost,
    }