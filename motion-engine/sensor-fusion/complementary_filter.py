import numpy as np
from scipy.spatial.transform import Rotation

GRAVITY = 9.80665


def fuse_orientation(
    acceleration,
    gyroscope,
    dt,
    initial_rotation,
    gain=1.0,
):

    count = len(acceleration)

    quaternions = np.zeros((count, 4))

    rotation = initial_rotation

    quaternions[0] = rotation.as_quat()

    vertical = np.array([0.0, 0.0, 1.0])

    for i in range(1, count):

        omega = (
            gyroscope[i - 1] + gyroscope[i]
        ) / 2

        delta = Rotation.from_rotvec(
            omega * dt[i]
        )

        rotation = rotation * delta

        acc = acceleration[i]

        magnitude = np.linalg.norm(acc)

        if magnitude > 1e-8:

            deviation = abs(magnitude - GRAVITY)

            if deviation < 0.15 * GRAVITY:

                measured = acc / magnitude

                predicted = rotation.inv().apply(
                    vertical
                )

                error = np.cross(
                    measured,
                    predicted
                )

                confidence = max(
                    0.0,
                    1.0 - deviation / (0.15 * GRAVITY)
                )

                correction = Rotation.from_rotvec(
                    gain * confidence * error * dt[i]
                )

                rotation = rotation * correction

        quaternions[i] = rotation.as_quat()

    return quaternions