import numpy as np
import pytest

from src.detector import assess_security


def test_identical_keys_are_below_threshold():
    alice = np.tile([0, 1], 50)
    bob = alice.copy()

    result = assess_security(alice, bob, seed=42)

    assert result["status"] == "BELOW_THRESHOLD"
    assert result["sample_qber"] == 0.0
    assert result["mismatches"] == 0


def test_completely_different_keys_trigger_high_error_rate():
    alice = np.zeros(100, dtype=int)
    bob = np.ones(100, dtype=int)

    result = assess_security(alice, bob, seed=42)

    assert result["status"] == "HIGH_ERROR_RATE"
    assert result["sample_qber"] == 100.0
    assert result["mismatches"] == result["sample_size"]


def test_sample_size_matches_configured_fraction():
    alice = np.zeros(100, dtype=int)
    bob = alice.copy()

    result = assess_security(
        alice, bob, sample_fraction=0.20, seed=42
    )

    assert result["sample_size"] == 20
    assert result["total_sifted_bits"] == 100
    assert result["remaining_key_length"] == 80


def test_sampled_indices_are_unique_and_valid():
    alice = np.zeros(100, dtype=int)
    bob = alice.copy()

    result = assess_security(alice, bob, seed=42)

    indices = result["sampled_indices"]

    assert len(indices) == result["sample_size"]
    assert len(np.unique(indices)) == result["sample_size"]
    assert np.all(indices >= 0)
    assert np.all(indices < len(alice))


def test_disclosed_sample_matches_sampled_indices():
    alice = np.tile([0, 1], 50)
    bob = alice.copy()

    result = assess_security(alice, bob, seed=42)

    indices = result["sampled_indices"]

    assert np.array_equal(
        result["alice_disclosed_sample"], alice[indices]
    )
    assert np.array_equal(
        result["bob_disclosed_sample"], bob[indices]
    )


def test_remaining_keys_exclude_disclosed_sample():
    alice = np.tile([0, 1], 50)
    bob = alice.copy()

    result = assess_security(alice, bob, seed=42)

    remaining_indices = np.setdiff1d(
        np.arange(len(alice)),
        result["sampled_indices"]
    )

    assert np.array_equal(
        result["alice_remaining_key"], alice[remaining_indices]
    )
    assert np.array_equal(
        result["bob_remaining_key"], bob[remaining_indices]
    )
    assert result["remaining_key_length"] == len(remaining_indices)


def test_remaining_key_preserves_undisclosed_bit_errors():
    alice = np.zeros(100, dtype=int)
    bob = np.ones(100, dtype=int)

    result = assess_security(
        alice, bob, threshold=100, seed=42
    )

    assert result["status"] == "BELOW_THRESHOLD"
    assert np.all(result["alice_remaining_key"] == 0)
    assert np.all(result["bob_remaining_key"] == 1)


def test_threshold_equality_is_not_flagged():
    alice = np.zeros(100, dtype=int)
    bob = np.ones(100, dtype=int)

    result = assess_security(
        alice, bob, threshold=100, seed=42
    )

    assert result["sample_qber"] == 100.0
    assert result["status"] == "BELOW_THRESHOLD"


def test_threshold_above_observed_qber_is_not_flagged():
    alice = np.zeros(100, dtype=int)
    bob = alice.copy()

    result = assess_security(
        alice, bob, threshold=11, seed=42
    )

    assert result["status"] == "BELOW_THRESHOLD"


def test_same_seed_produces_same_sample():
    alice = np.tile([0, 1], 50)
    bob = alice.copy()

    first = assess_security(alice, bob, seed=123)
    second = assess_security(alice, bob, seed=123)

    assert np.array_equal(
        first["sampled_indices"], second["sampled_indices"]
    )
    assert np.array_equal(
        first["alice_remaining_key"], second["alice_remaining_key"]
    )


@pytest.mark.parametrize(
    "alice, bob",
    [
        ([0, 1], [0]),
        ([0, 1], [0, 1, 0]),
    ],
)
def test_detector_rejects_unequal_key_lengths(alice, bob):
    with pytest.raises(ValueError):
        assess_security(alice, bob)


def test_detector_rejects_empty_or_single_bit_keys():
    with pytest.raises(ValueError):
        assess_security([], [])

    with pytest.raises(ValueError):
        assess_security([0], [0])


def test_detector_rejects_two_dimensional_keys():
    alice = np.array([[0, 1], [1, 0]])
    bob = alice.copy()

    with pytest.raises(ValueError):
        assess_security(alice, bob)


@pytest.mark.parametrize(
    "alice, bob",
    [
        ([0, 2, 1], [0, 1, 1]),
        ([0, 1, 1], [0, -1, 1]),
        ([0, "1", 1], [0, 1, 1]),
    ],
)
def test_detector_rejects_invalid_key_bits(alice, bob):
    with pytest.raises(ValueError):
        assess_security(alice, bob)


@pytest.mark.parametrize("threshold", [-0.1, 100.1])
def test_detector_rejects_invalid_threshold(threshold):
    with pytest.raises(ValueError):
        assess_security([0, 1] * 10, [0, 1] * 10, threshold=threshold)


@pytest.mark.parametrize("fraction", [0, 1, -0.1, 1.1])
def test_detector_rejects_invalid_sample_fraction(fraction):
    with pytest.raises(ValueError):
        assess_security(
            [0, 1] * 10,
            [0, 1] * 10,
            sample_fraction=fraction
        )
