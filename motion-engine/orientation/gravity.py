import numpy as np
from scipy.spatial.transform import Rotation

GRAVITY = 9.80665


def initial_orientation(acceleration):

    magnitude = np.linalg.norm(acceleration)

    if magnitude < 1e-8:
        raise ValueError("Invalid gravity reference")

    measured = acceleration / magnitude

    reference = np.array([0.0, 0.0, 1.0])

    rotation, _ = Rotation.align_vectors(
        reference.reshape(1, 3),
        measured.reshape(1, 3),
    )

    return rotation


def compensate_gravity(acceleration, quaternions):

    rotations = Rotation.from_quat(quaternions)

    global_acceleration = rotations.apply(acceleration)

    gravity = np.array([0.0, 0.0, GRAVITY])

    linear_acceleration = global_acceleration - gravity

    return linear_acceleration