import numpy as np
import pytest

from src.alice import generate_bits, generate_bases, prepare_qubits


def test_generate_bits_returns_requested_length():
    bits = generate_bits(100, seed=42)

    assert len(bits) == 100
    assert np.all(np.isin(bits, [0, 1]))


def test_generate_bits_is_reproducible():
    first = generate_bits(100, seed=42)
    second = generate_bits(100, seed=42)

    assert np.array_equal(first, second)


def test_generate_bases_returns_valid_bases():
    bases = generate_bases(100, seed=42)

    assert len(bases) == 100
    assert set(bases).issubset({"Z", "X"})


def test_generate_bases_is_reproducible():
    first = generate_bases(100, seed=42)
    second = generate_bases(100, seed=42)

    assert np.array_equal(first, second)


def test_prepare_qubits_creates_correct_circuit():
    bits = [0, 1, 0, 1]
    bases = ["Z", "Z", "X", "X"]

    circuit = prepare_qubits(bits, bases)

    assert circuit.num_qubits == 4
    assert circuit.num_clbits == 0
    assert circuit.count_ops().get("x", 0) == 2
    assert circuit.count_ops().get("h", 0) == 2
    assert circuit.count_ops().get("measure", 0) == 0


def test_prepare_qubits_rejects_mismatched_lengths():
    with pytest.raises(ValueError):
        prepare_qubits([0, 1], ["Z"])


def test_prepare_qubits_rejects_empty_input():
    with pytest.raises(ValueError):
        prepare_qubits([], [])


@pytest.mark.parametrize("invalid_bits", [[0, 2], [0, -1], [0, "1"]])
def test_prepare_qubits_rejects_invalid_bits(invalid_bits):
    with pytest.raises(ValueError):
        prepare_qubits(invalid_bits, ["Z", "X"])


@pytest.mark.parametrize("invalid_bases", [["Z", "Y"], ["Z", "z"], ["Z", 1]])
def test_prepare_qubits_rejects_invalid_bases(invalid_bases):
    with pytest.raises(ValueError):
        prepare_qubits([0, 1], invalid_bases)
