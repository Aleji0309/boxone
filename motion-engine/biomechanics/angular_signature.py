import numpy as np


def calculate_angular_signature(gyroscope):

    gyroscope = np.asarray(
        gyroscope,
        dtype=float,
    )

    if (
        gyroscope.ndim != 2
        or gyroscope.shape[1] != 3
        or len(gyroscope) < 3
    ):
        raise ValueError("Invalid gyroscope data")

    if not np.isfinite(gyroscope).all():
        raise ValueError("Invalid gyroscope values")

    centered = gyroscope - gyroscope.mean(axis=0)

    covariance = np.cov(
        centered,
        rowvar=False,
    )

    eigenvalues, eigenvectors = np.linalg.eigh(
        covariance
    )

    order = np.argsort(eigenvalues)[::-1]

    eigenvalues = eigenvalues[order]
    eigenvectors = eigenvectors[:, order]

    total_variance = eigenvalues.sum()

    if total_variance <= 0:
        raise ValueError("Invalid angular variance")

    principal_axis = eigenvectors[:, 0]

    projection = centered @ principal_axis

    explained_variance = (
        eigenvalues / total_variance
    )

    return {
        "principal_axis": principal_axis,
        "projection": projection,
        "eigenvalues": eigenvalues,
        "explained_variance": explained_variance,
        "dominance": float(explained_variance[0]),
    }
