import numpy as np


def calculate_trajectory_geometry(position):

    position = np.asarray(
        position,
        dtype=float,
    )

    if position.ndim != 2 or position.shape[1] != 3:
        raise ValueError("Invalid trajectory shape")

    if len(position) < 3:
        raise ValueError("Insufficient trajectory points")

    if not np.isfinite(position).all():
        raise ValueError("Invalid trajectory values")

    relative = position - position[0]

    distances = np.linalg.norm(
        relative,
        axis=1,
    )

    reach_index = int(np.argmax(distances))

    max_reach = distances[reach_index]

    displacement = np.diff(
        position,
        axis=0,
    )

    path_length = np.linalg.norm(
        displacement,
        axis=1,
    ).sum()

    outbound = position[:reach_index + 1]

    outbound_length = np.linalg.norm(
        np.diff(outbound, axis=0),
        axis=1,
    ).sum()

    straightness = (
        max_reach / outbound_length
        if outbound_length > 0
        else 0.0
    )

    direction = (
        relative[reach_index] / max_reach
        if max_reach > 0
        else np.zeros(3)
    )

    closure_error = np.linalg.norm(
        relative[-1]
    )

    return {
        "path_length": float(path_length),
        "max_reach": float(max_reach),
        "reach_index": reach_index,
        "straightness": float(straightness),
        "direction": direction,
        "vertical_range": float(
            np.ptp(position[:, 2])
        ),
        "horizontal_reach": float(
            np.linalg.norm(
                relative[:, :2],
                axis=1,
            ).max()
        ),
        "closure_error": float(closure_error),
        "relative_closure_error": (
            float(closure_error / max_reach)
            if max_reach > 0
            else np.nan
        ),
    }