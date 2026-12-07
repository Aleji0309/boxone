import numpy as np
from scipy.signal import savgol_filter


def segment_directional_cycles(
    time,
    projection,
    frequency=100.0,
    threshold_ratio=0.20,
    min_duration=0.20,
    max_duration=3.0,
):

    time = np.asarray(time, dtype=float)
    projection = np.asarray(projection, dtype=float)

    uniform_time = np.arange(
        time[0],
        time[-1],
        1 / frequency,
    )

    signal = np.interp(
        uniform_time,
        time,
        projection,
    )

    smoothed = savgol_filter(
        signal,
        window_length=9,
        polyorder=2,
    )

    amplitude = np.percentile(
        np.abs(smoothed),
        90,
    )

    threshold = amplitude * threshold_ratio

    if threshold <= 0:
        raise ValueError("Invalid directional threshold")

    transitions = []
    state = 0

    for i, value in enumerate(smoothed):

        if value >= threshold and state != 1:

            transitions.append((i, 1))
            state = 1

        elif value <= -threshold and state != -1:

            transitions.append((i, -1))
            state = -1

    def build_cycles(initial_sign):

        cycles = []

        for i in range(len(transitions) - 2):

            start, sign = transitions[i]
            middle, middle_sign = transitions[i + 1]
            end, end_sign = transitions[i + 2]

            if sign != initial_sign:
                continue

            if middle_sign != -initial_sign:
                continue

            if end_sign != initial_sign:
                continue

            duration = (
                uniform_time[end]
                - uniform_time[start]
            )

            if not min_duration <= duration <= max_duration:
                continue

            cycles.append({
                "start_time": float(uniform_time[start]),
                "middle_time": float(uniform_time[middle]),
                "end_time": float(uniform_time[end]),
                "duration": float(duration),
            })

        return cycles

    return {
        "time": uniform_time,
        "signal": smoothed,
        "threshold": threshold,
        "positive_cycles": build_cycles(1),
        "negative_cycles": build_cycles(-1),
    }