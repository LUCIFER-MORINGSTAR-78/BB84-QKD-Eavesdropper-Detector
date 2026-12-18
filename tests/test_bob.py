import numpy as np
import pytest

from src.alice import prepare_qubits
from src.bob import measure_qubits, extract_measured_bits


def test_measure_qubits_returns_one_shot_result():
    circuit = prepare_qubits([0, 1, 1, 0], ["Z", "Z", "Z", "Z"])

    counts, measured_circuit = measure_qubits(
        circuit, ["Z", "Z", "Z", "Z"], shots=1, seed=42
    )

    assert sum(counts.values()) == 1
    assert measured_circuit.num_qubits == 4
    assert measured_circuit.num_clbits == 4


def test_bob_recovers_bits_when_using_matching_z_bases():
    expected_bits = [0, 1, 1, 0]
    circuit = prepare_qubits(expected_bits, ["Z"] * 4)

    counts, _ = measure_qubits(
        circuit, ["Z"] * 4, shots=1, seed=42
    )

    measured_bits = extract_measured_bits(counts)

    assert measured_bits.tolist() == expected_bits


def test_bob_recovers_bits_when_using_matching_x_bases():
    expected_bits = [1, 0, 1, 0]
    circuit = prepare_qubits(expected_bits, ["X"] * 4)

    counts, _ = measure_qubits(
        circuit, ["X"] * 4, shots=1, seed=42
    )

    measured_bits = extract_measured_bits(counts)

    assert measured_bits.tolist() == expected_bits


def test_measure_qubits_rejects_mismatched_basis_count():
    circuit = prepare_qubits([0, 1], ["Z", "X"])

    with pytest.raises(ValueError):
        measure_qubits(circuit, ["Z"], shots=1)


@pytest.mark.parametrize("invalid_bases", [["Z", "Y"], ["Z", "z"], ["Z", 1]])
def test_measure_qubits_rejects_invalid_bases(invalid_bases):
    circuit = prepare_qubits([0, 1], ["Z", "X"])

    with pytest.raises(ValueError):
        measure_qubits(circuit, invalid_bases, shots=1)


@pytest.mark.parametrize("invalid_shots", [0, -1])
def test_measure_qubits_rejects_invalid_shot_count(invalid_shots):
    circuit = prepare_qubits([0, 1], ["Z", "X"])

    with pytest.raises(ValueError):
        measure_qubits(circuit, ["Z", "X"], shots=invalid_shots)


def test_extract_measured_bits_reverses_qiskit_bitstring_order():
    counts = {"10": 1}

    measured_bits = extract_measured_bits(counts)

    assert np.array_equal(measured_bits, np.array([0, 1]))


def test_extract_measured_bits_rejects_multiple_shots():
    counts = {"00": 2}

    with pytest.raises(ValueError):
        extract_measured_bits(counts)


def test_extract_measured_bits_rejects_empty_counts():
    with pytest.raises(ValueError):
        extract_measured_bits({})
