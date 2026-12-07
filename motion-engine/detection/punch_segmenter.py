import numpy as np


def segment_punches(
    time,
    energy,
    start_threshold=0.80,
    end_threshold=0.35,
    min_duration=0.30,
    max_duration=3.0,
    quiet_duration=0.12,
):
    segments = []

    active = False
    start = None
    quiet_start = None

    for i in range(len(energy)):

        if not active:

            if energy[i] >= start_threshold:
                active = True
                start = i
                quiet_start = None

        else:

            if energy[i] <= end_threshold:

                if quiet_start is None:
                    quiet_start = i

                quiet_time = time[i] - time[quiet_start]

                if quiet_time >= quiet_duration:

                    end = quiet_start
                    duration = time[end] - time[start]

                    if min_duration <= duration <= max_duration:

                        segments.append({
                            "start_index": start,
                            "end_index": end,
                            "start_time": float(time[start]),
                            "end_time": float(time[end]),
                            "duration": float(duration),
                            "peak_energy": float(
                                np.max(energy[start:end + 1])
                            ),
                        })

                    active = False
                    start = None
                    quiet_start = None

            else:
                quiet_start = None

    return segments