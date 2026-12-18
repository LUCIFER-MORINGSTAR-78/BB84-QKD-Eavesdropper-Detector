import numpy as np
import pytest
from qiskit import QuantumCircuit

from src.alice import prepare_qubits
from src.eve import intercept_resend
from src.bob import measure_qubits, extract_measured_bits


def test_zero_interception_leaves_all_qubits_untouched():
    circuit = prepare_qubits([0, 1, 0, 1], ["Z"] * 4)

    result = intercept_resend(circuit, seed=42, intercept_rate=0.0)

    assert result["intercepted_count"] == 0
    assert not np.any(result["intercepted_mask"])
    assert result["intercepted_indices"].size == 0
    assert np.all(result["eve_bits"] == -1)
    assert result["eve_circuit"] is None
    assert result["eve_counts"] == {}
    assert result["resend_circuit"].count_ops().get("reset", 0) == 0


@pytest.mark.parametrize(
    "rate, expected_count",
    [
        (0.0, 0),
        (0.25, 3),
        (0.50, 5),
        (0.75, 8),
        (1.0, 10),
    ],
)
def test_interception_rate_selects_expected_number_of_qubits(
    rate, expected_count
):
    circuit = prepare_qubits([0] * 10, ["Z"] * 10)

    result = intercept_resend(
        circuit, seed=42, intercept_rate=rate
    )

    assert result["intercepted_count"] == expected_count
    assert len(result["intercepted_indices"]) == expected_count
    assert int(np.sum(result["intercepted_mask"])) == expected_count


def test_intercepted_indices_match_interception_mask():
    circuit = prepare_qubits([0, 1, 0, 1, 0, 1], ["Z"] * 6)

    result = intercept_resend(
        circuit, seed=42, intercept_rate=0.5
    )

    expected_indices = np.flatnonzero(result["intercepted_mask"])

    assert np.array_equal(
        result["intercepted_indices"], expected_indices
    )


def test_unintercepted_qubits_use_minus_one_sentinel():
    circuit = prepare_qubits([0] * 10, ["Z"] * 10)

    result = intercept_resend(
        circuit, seed=42, intercept_rate=0.5
    )

    untouched = ~result["intercepted_mask"]

    assert np.all(result["eve_bits"][untouched] == -1)


def test_intercepted_qubits_have_valid_measurement_bits():
    circuit = prepare_qubits([0] * 10, ["Z"] * 10)

    result = intercept_resend(
        circuit, seed=42, intercept_rate=0.5
    )

    intercepted = result["intercepted_mask"]

    assert np.all(np.isin(result["eve_bits"][intercepted], [0, 1]))


def test_interception_is_reproducible_with_fixed_seed():
    circuit = prepare_qubits([0, 1, 0, 1, 1, 0], ["Z"] * 6)

    first = intercept_resend(
        circuit, seed=123, intercept_rate=0.5
    )
    second = intercept_resend(
        circuit, seed=123, intercept_rate=0.5
    )

    assert np.array_equal(
        first["intercepted_indices"],
        second["intercepted_indices"]
    )
    assert np.array_equal(first["eve_bases"], second["eve_bases"])
    assert np.array_equal(first["eve_bits"], second["eve_bits"])


def test_eve_using_matching_z_basis_does_not_disturb_z_states():
    bits = [0, 1, 1, 0, 1, 0]
    circuit = prepare_qubits(bits, ["Z"] * len(bits))

    result = intercept_resend(
        circuit,
        eve_bases=["Z"] * len(bits),
        seed=42,
        intercept_rate=1.0,
    )

    bob_counts, _ = measure_qubits(
        result["resend_circuit"], ["Z"] * len(bits), seed=42
    )
    bob_bits = extract_measured_bits(bob_counts)

    assert bob_bits.tolist() == bits


def test_intercept_resend_introduces_expected_statistical_disturbance():
    number_of_qubits = 1000
    alice_bits = [0] * number_of_qubits

    circuit = prepare_qubits(
        alice_bits, ["Z"] * number_of_qubits
    )

    result = intercept_resend(
        circuit,
        eve_bases=["X"] * number_of_qubits,
        seed=42,
        intercept_rate=1.0,
    )

    bob_counts, _ = measure_qubits(
        result["resend_circuit"],
        ["Z"] * number_of_qubits,
        seed=99,
    )
    bob_bits = extract_measured_bits(bob_counts)

    qber = np.mean(bob_bits != np.array(alice_bits))

    # Wrong-basis intercept-resend should produce approximately 50% errors
    # when all Alice states are Z-basis states and Bob measures in Z.
    assert 0.40 <= qber <= 0.60


@pytest.mark.parametrize("invalid_rate", [-0.1, 1.1])
def test_intercept_resend_rejects_invalid_interception_rates(invalid_rate):
    circuit = prepare_qubits([0, 1], ["Z", "X"])

    with pytest.raises(ValueError):
        intercept_resend(circuit, intercept_rate=invalid_rate)


def test_intercept_resend_rejects_empty_circuit():
    circuit = QuantumCircuit()

    with pytest.raises(ValueError):
        intercept_resend(circuit)


def test_intercept_resend_rejects_mismatched_eve_basis_count():
    circuit = prepare_qubits([0, 1, 0], ["Z", "X", "Z"])

    with pytest.raises(ValueError):
        intercept_resend(circuit, eve_bases=["Z", "X"])


@pytest.mark.parametrize(
    "invalid_bases",
    [
        ["Z", "Y"],
        ["Z", "z"],
        ["Z", 1],
    ],
)
def test_intercept_resend_rejects_invalid_eve_bases(invalid_bases):
    circuit = prepare_qubits([0, 1], ["Z", "X"])

    with pytest.raises(ValueError):
        intercept_resend(circuit, eve_bases=invalid_bases)


def test_resend_circuit_resets_only_intercepted_qubits():
    circuit = prepare_qubits([0, 1, 0, 1, 0, 1], ["Z"] * 6)

    result = intercept_resend(
        circuit,
        eve_bases=["Z"] * 6,
        seed=42,
        intercept_rate=0.5,
    )

    reset_count = result["resend_circuit"].count_ops().get("reset", 0)

    assert reset_count == result["intercepted_count"]
