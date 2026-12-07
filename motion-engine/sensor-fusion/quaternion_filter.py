import numpy as np
from scipy.spatial.transform import Rotation


def estimate_orientation(gyroscope, dt, initial_rotation=None):

    count = len(gyroscope)

    quaternions = np.zeros((count, 4))

    rotation = (
        Rotation.identity()
        if initial_rotation is None
        else initial_rotation
    )

    quaternions[0] = rotation.as_quat()

    for i in range(1, count):

        angular_velocity = (
            gyroscope[i - 1] + gyroscope[i]
        ) / 2

        rotation_vector = angular_velocity * dt[i]

        delta_rotation = Rotation.from_rotvec(
            rotation_vector
        )

        rotation = rotation * delta_rotation

        quaternions[i] = rotation.as_quat()

    return quaternions


def quaternion_to_angles(quaternions):

    rotations = Rotation.from_quat(quaternions)

    return rotations.as_euler(
        "xyz",
        degrees=True
    )