import numpy as np

GRAVITY = 9.80665
ANGULAR_REFERENCE = np.deg2rad(180)


def calculate_motion_energy(
    linear_acceleration,
    gyroscope,
    angular_reference=ANGULAR_REFERENCE,
):
    if angular_reference <= 0:
        raise ValueError("Invalid angular reference")

    acceleration_magnitude = np.linalg.norm(
        linear_acceleration, axis=1
    )

    angular_magnitude = np.linalg.norm(
        gyroscope, axis=1
    )

    normalized_acceleration = (
        acceleration_magnitude / GRAVITY
    )

    normalized_angular = (
        angular_magnitude / angular_reference
    )

    energy = np.sqrt(
        normalized_acceleration ** 2
        + normalized_angular ** 2
    )

    return {
        "acceleration_magnitude": acceleration_magnitude,
        "angular_magnitude": angular_magnitude,
        "normalized_acceleration": normalized_acceleration,
        "normalized_angular": normalized_angular,
        "energy": energy,
    }