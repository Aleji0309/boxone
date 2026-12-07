import numpy as np
from scipy.signal import correlate, find_peaks


def calculate_autocorrelation(signal):

    signal = np.asarray(signal, dtype=float)

    if len(signal) < 2:
        raise ValueError("Insufficient samples")

    centered = signal - np.mean(signal)

    correlation = correlate(
        centered,
        centered,
        mode="full",
        method="fft",
    )

    correlation = correlation[len(signal) - 1:]

    if correlation[0] <= 0:
        raise ValueError("Invalid signal variance")

    return correlation / correlation[0]


def detect_periods(
    signal,
    frequency,
    min_period=0.2,
    max_period=3.0,
):

    correlation = calculate_autocorrelation(signal)

    lags = np.arange(len(correlation)) / frequency

    peaks, _ = find_peaks(
        correlation,
        prominence=0.05,
    )

    valid_peaks = peaks[
        (lags[peaks] >= min_period)
        & (lags[peaks] <= max_period)
        & (correlation[peaks] > 0)
    ]

    periods = [
        {
            "period": float(lags[peak]),
            "correlation": float(correlation[peak]),
        }
        for peak in valid_peaks
    ]

    periods.sort(
        key=lambda item: item["correlation"],
        reverse=True,
    )

    return {
        "lags": lags,
        "correlation": correlation,
        "periods": periods,
    }