import pytest

from src.qber import calculate_qber


def test_calculate_qber_with_zero_errors():
    result = calculate_qber([0, 1, 1, 0], [0, 1, 1, 0])

    assert result["mismatches"] == 0
    assert result["total_bits"] == 4
    assert result["qber"] == 0.0
    assert result["qber_percentage"] == 0.0


def test_calculate_qber_with_partial_errors():
    result = calculate_qber([0, 1, 1, 0], [1, 1, 0, 0])

    assert result["mismatches"] == 2
    assert result["total_bits"] == 4
    assert result["qber"] == 0.5
    assert result["qber_percentage"] == 50.0


def test_calculate_qber_with_all_errors():
    result = calculate_qber([0, 0, 1, 1], [1, 1, 0, 0])

    assert result["mismatches"] == 4
    assert result["total_bits"] == 4
    assert result["qber"] == 1.0
    assert result["qber_percentage"] == 100.0


def test_calculate_qber_with_single_mismatch():
    result = calculate_qber([0, 1, 0, 1], [0, 1, 1, 1])

    assert result["mismatches"] == 1
    assert result["qber"] == 0.25
    assert result["qber_percentage"] == 25.0


def test_calculate_qber_rejects_unequal_key_lengths():
    with pytest.raises(ValueError):
        calculate_qber([0, 1], [0])


def test_calculate_qber_rejects_empty_keys():
    with pytest.raises(ValueError):
        calculate_qber([], [])


@pytest.mark.parametrize(
    "alice_key, bob_key",
    [
        ([0, 2], [0, 1]),
        ([0, 1], [0, -1]),
        ([0, "1"], [0, 1]),
    ],
)
def test_calculate_qber_rejects_invalid_bits(alice_key, bob_key):
    with pytest.raises(ValueError):
        calculate_qber(alice_key, bob_key)
