"""Tests for src/peaks_extractor.py."""

from src.peaks_extractor import (
    extract_peaks,
    peaks_to_circuit_input,
    validate_against_gold_standard,
)


def test_extract_peaks_returns_exactly_n_peaks():
    signal = [0, 0, 1, 0, 5, 0, 3, 0, 2, 0, 4]
    time_axis = list(range(len(signal)))
    peaks = extract_peaks(signal, time_axis, n_peaks=10)
    assert len(peaks) == 10


def test_extract_peaks_values_in_range_0_to_scale_max():
    signal = [0, 0, 1, 0, 5, 0, 3, 0, 2, 0, 4]
    time_axis = list(range(len(signal)))
    peaks = extract_peaks(signal, time_axis, n_peaks=10, scale_max=1000)
    assert all(0 <= p <= 1000 for p in peaks)


def test_extract_peaks_pads_with_zeros_when_fewer_peaks_found():
    signal = [0, 0, 1, 0, 0]
    time_axis = list(range(len(signal)))
    peaks = extract_peaks(signal, time_axis, n_peaks=10)
    assert len(peaks) == 10
    assert peaks.count(0) >= 9


def test_validate_gold_standard_passes_identical_peaks():
    peaks = [100, 105, 108, 102, 100, 95, 98, 101, 99, 100]
    assert validate_against_gold_standard(peaks, peaks, threshold=10) is True


def test_validate_gold_standard_fails_large_delta():
    peaks = [100, 500, 300, 400, 500, 600, 700, 800, 900, 1000]
    assert validate_against_gold_standard(peaks, peaks, threshold=10) is False


def test_peaks_to_circuit_input_returns_string_values():
    peaks = [123, 456, 789, 0, 0, 0, 0, 0, 0, 0]
    result = peaks_to_circuit_input(peaks, threshold=10)
    assert result["threshold"] == "10"
    assert all(isinstance(v, str) for v in result["peaks"])
    assert result["peaks"][0] == "123"
