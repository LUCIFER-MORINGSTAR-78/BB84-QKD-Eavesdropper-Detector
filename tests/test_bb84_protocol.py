import numpy as np
import pytest

from src.bb84_protocol import sift_key


def test_sift_key_retains_only_matching_bases():
    alice_bits = [0, 1, 0, 1, 1]
    alice_bases = ["Z", "X", "Z", "X", "Z"]
    bob_bits =   [0, 1, 1, 1, 0]
    bob_bases =  ["Z", "Z", "Z", "X", "X"]

    result = sift_key(alice_bits, alice_bases, bob_bits, bob_bases)

    assert result["matching_indices"].tolist() == [0, 2, 3]
    assert result["alice_key"].tolist() == [0, 0, 1]
    assert result["bob_key"].tolist() == [0, 1, 1]
    assert result["sifted_length"] == 3


def test_sift_key_all_bases_match():
    bits = [0, 1, 1, 0]
    bases = ["Z", "X", "Z", "X"]

    result = sift_key(bits, bases, bits, bases)

    assert result["sifted_length"] == 4
    assert result["alice_key"].tolist() == bits
    assert result["bob_key"].tolist() == bits


def test_sift_key_no_bases_match():
    alice_bits = [0, 1, 0, 1]
    alice_bases = ["Z", "Z", "X", "X"]
    bob_bits = [1, 0, 1, 0]
    bob_bases = ["X", "X", "Z", "Z"]

    result = sift_key(alice_bits, alice_bases, bob_bits, bob_bases)

    assert result["sifted_length"] == 0
    assert len(result["alice_key"]) == 0
    assert len(result["bob_key"]) == 0


def test_sift_key_preserves_errors_at_matching_positions():
    alice_bits = [0, 1, 0, 1]
    alice_bases = ["Z", "X", "Z", "X"]
    bob_bits = [1, 1, 0, 0]
    bob_bases = ["Z", "X", "X", "Z"]

    result = sift_key(alice_bits, alice_bases, bob_bits, bob_bases)

    assert result["alice_key"].tolist() == [0, 1]
    assert result["bob_key"].tolist() == [1, 1]


@pytest.mark.parametrize(
    "arguments",
    [
        ([0, 1], ["Z"], [0, 1], ["Z", "X"]),
        ([0], ["Z", "X"], [0], ["Z", "X"]),
    ],
)
def test_sift_key_rejects_mismatched_lengths(arguments):
    with pytest.raises(ValueError):
        sift_key(*arguments)


@pytest.mark.parametrize(
    "arguments",
    [
        ([0, 2], ["Z", "X"], [0, 1], ["Z", "X"]),
        ([0, 1], ["Z", "X"], [0, -1], ["Z", "X"]),
    ],
)
def test_sift_key_rejects_invalid_bits(arguments):
    with pytest.raises(ValueError):
        sift_key(*arguments)


@pytest.mark.parametrize(
    "arguments",
    [
        ([0, 1], ["Z", "Y"], [0, 1], ["Z", "X"]),
        ([0, 1], ["Z", "X"], [0, 1], ["Z", "z"]),
    ],
)
def test_sift_key_rejects_invalid_bases(arguments):
    with pytest.raises(ValueError):
        sift_key(*arguments)
