"""HPLC chromatogram peak extraction for ZK circuit input."""

from scipy import signal


def extract_peaks(
    raw_chromatogram: list[float],
    time_axis: list[float],
    n_peaks: int = 10,
    scale_max: int = 1000,
) -> list[int]:
    """
    Detect top n_peaks from raw HPLC chromatogram signal.

    Uses scipy.signal.find_peaks with height > 0 and distance=5.
    Sorts by height descending, takes top n_peaks, pads with zeros,
    and normalises to integer range [0, scale_max].
    """
    if not raw_chromatogram:
        return [0] * n_peaks

    signal_array = list(raw_chromatogram)
    peak_indices, properties = signal.find_peaks(signal_array, height=0, distance=5)
    heights = properties.get("peak_heights", [])

    if len(peak_indices) == 0:
        return [0] * n_peaks

    peak_heights = sorted(
        [(float(h), int(idx)) for idx, h in zip(peak_indices, heights)],
        key=lambda item: item[0],
        reverse=True,
    )
    top_heights = [h for h, _ in peak_heights[:n_peaks]]

    while len(top_heights) < n_peaks:
        top_heights.append(0.0)

    max_height = max(top_heights) if max(top_heights) > 0 else 1.0
    scaled = [int(round((h / max_height) * scale_max)) for h in top_heights]
    return scaled


def validate_against_gold_standard(
    lab_peaks: list[int],
    gold_peaks: list[int],
    threshold: int = 10,
) -> bool:
    """
    Pre-validate before generating ZK proof.

    Checks all adjacent deltas: abs(lab[i] - lab[i+1]) <= threshold.
    Mirrors the ZK circuit constraint exactly.
    """
    if len(lab_peaks) < 2:
        return True

    for i in range(len(lab_peaks) - 1):
        if abs(lab_peaks[i] - lab_peaks[i + 1]) > threshold:
            return False
    return True


def peaks_to_circuit_input(peaks: list[int], threshold: int = 10) -> dict:
    """Format peaks array for snarkjs input.json."""
    return {
        "peaks": [str(p) for p in peaks],
        "threshold": str(threshold),
    }
