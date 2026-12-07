import numpy as np


def calculate_acceleration_geometry(acceleration):

    acceleration = np.asarray(
        acceleration,
        dtype=float,
    )

    if acceleration.ndim != 2 or acceleration.shape[1] != 3:
        raise ValueError("Invalid acceleration shape")

    if len(acceleration) < 3:
        raise ValueError("Insufficient samples")

    if not np.isfinite(acceleration).all():
        raise ValueError("Invalid acceleration values")

    centered = acceleration - acceleration.mean(axis=0)

    covariance = np.cov(
        centered,
        rowvar=False,
    )

    eigenvalues, eigenvectors = np.linalg.eigh(
        covariance
    )

    order = np.argsort(eigenvalues)[::-1]

    eigenvalues = np.maximum(
        eigenvalues[order],
        0,
    )

    eigenvectors = eigenvectors[:, order]

    total = eigenvalues.sum()

    if total < 1e-12:
        raise ValueError("Insufficient acceleration variance")

    explained = eigenvalues / total

    principal_axis = eigenvectors[:, 0]

    projection = centered @ principal_axis

    linearity = (
        (eigenvalues[0] - eigenvalues[1])
        / eigenvalues[0]
    )

    planarity = (
        (eigenvalues[1] - eigenvalues[2])
        / eigenvalues[0]
    )

    isotropy = (
        eigenvalues[2] / eigenvalues[0]
    )

    vertical_fraction = abs(principal_axis[2])

    elevation = np.rad2deg(
        np.arcsin(
            np.clip(vertical_fraction, 0, 1)
        )
    )

    return {
        "principal_axis": principal_axis,
        "explained_variance": explained,
        "dominance": float(explained[0]),
        "linearity": float(linearity),
        "planarity": float(planarity),
        "isotropy": float(isotropy),
        "axis_elevation_deg": float(elevation),
        "projection": projection,
    }