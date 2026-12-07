from pathlib import Path

import numpy as np
import pandas as pd

GRAVITY = 9.80665

REQUIRED_COLUMNS = [
    "time_us",
    "ax", "ay", "az",
    "gx", "gy", "gz",
]


def load_imu_data(file_path):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(path)

    data = pd.read_csv(path)

    missing = set(REQUIRED_COLUMNS) - set(data.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    data = data[REQUIRED_COLUMNS].copy()
    data = data.apply(pd.to_numeric, errors="raise")

    if len(data) < 2:
        raise ValueError("Insufficient samples")

    if not np.isfinite(data.to_numpy()).all():
        raise ValueError("Invalid IMU values")

    timestamps = data["time_us"].to_numpy(dtype=np.float64)

    time = (timestamps - timestamps[0]) / 1_000_000
    dt = np.diff(time, prepend=time[0])

    if np.any(dt[1:] <= 0):
        raise ValueError("Invalid timestamp sequence")

    acceleration = data[["ax", "ay", "az"]].to_numpy() * GRAVITY

    gyroscope = np.deg2rad(
        data[["gx", "gy", "gz"]].to_numpy()
    )

    return {
        "time": time,
        "dt": dt,
        "acceleration": acceleration,
        "gyroscope": gyroscope,
        "sample_count": len(data),
        "duration": time[-1],
        "frequency": (len(data) - 1) / time[-1],
    }