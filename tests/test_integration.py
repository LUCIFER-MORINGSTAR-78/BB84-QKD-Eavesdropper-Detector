import numpy as np

from src.alice import generate_bits, generate_bases as alice_generate_bases
from src.alice import prepare_qubits
from src.bob import generate_bases as bob_generate_bases
from src.bob import measure_qubits, extract_measured_bits
from src.eve import intercept_resend
from src.bb84_protocol import sift_key
from src.qber import calculate_qber
from src.detector import assess_security


def run_bb84_workflow(number_of_qubits, eve_rate, seed):
    # Step 1: Alice generates random bits and bases.
    alice_bits = generate_bits(number_of_qubits, seed=seed)
    alice_bases = alice_generate_bases(
        number_of_qubits, seed=seed + 1
    )

    # Step 2: Alice prepares quantum states.
    alice_circuit = prepare_qubits(alice_bits, alice_bases)

    # Step 3: Eve optionally intercepts and resends qubits.
    eve_result = intercept_resend(
        alice_circuit,
        seed=seed + 2,
        intercept_rate=eve_rate,
    )

    # Step 4: Bob independently chooses measurement bases.
    bob_bases = bob_generate_bases(
        number_of_qubits, seed=seed + 3
    )

    # Step 5: Bob measures the received quantum states.
    bob_counts, _ = measure_qubits(
        eve_result["resend_circuit"],
        bob_bases,
        shots=1,
        seed=seed + 4,
    )
    bob_bits = extract_measured_bits(bob_counts)

    # Step 6: Alice and Bob perform basis sifting.
    sifted = sift_key(
        alice_bits,
        alice_bases,
        bob_bits,
        bob_bases,
    )

    # Step 7: Calculate QBER on the sifted keys.
    qber_result = calculate_qber(
        sifted["alice_key"],
        sifted["bob_key"],
    )

    # Step 8: Assess the sampled sifted key.
    detector_result = assess_security(
        sifted["alice_key"],
        sifted["bob_key"],
        threshold=11.0,
        sample_fraction=0.20,
        seed=seed + 5,
    )

    return {
        "eve_result": eve_result,
        "sifted": sifted,
        "qber": qber_result,
        "detector": detector_result,
    }


def test_complete_bb84_workflow_without_eavesdropper():
    result = run_bb84_workflow(
        number_of_qubits=2000,
        eve_rate=0.0,
        seed=100,
    )

    sifted = result["sifted"]
    qber = result["qber"]
    detector = result["detector"]

    assert sifted["sifted_length"] > 0
    assert np.array_equal(
        sifted["alice_key"], sifted["bob_key"]
    )
    assert qber["qber_percentage"] == 0.0
    assert detector["status"] == "BELOW_THRESHOLD"
    assert detector["sample_qber"] == 0.0


def test_complete_bb84_workflow_with_full_intercept_resend_attack():
    result = run_bb84_workflow(
        number_of_qubits=2000,
        eve_rate=1.0,
        seed=200,
    )

    sifted = result["sifted"]
    qber = result["qber"]
    detector = result["detector"]

    assert sifted["sifted_length"] > 0
    assert result["eve_result"]["intercepted_count"] == 2000

    # Full random-basis intercept-resend should produce
    # approximately 25% QBER in the sifted key.
    assert 15.0 <= qber["qber_percentage"] <= 35.0

    # The sampled QBER should exceed the configured 11% threshold.
    assert detector["status"] == "HIGH_ERROR_RATE"
    assert detector["sample_qber"] > detector["threshold"]

def test_integration_sifting_and_detector_key_separation():
    result = run_bb84_workflow(
        number_of_qubits=2000,
        eve_rate=0.0,
        seed=300,
    )

    sifted = result["sifted"]
    detector = result["detector"]

    # Sifted key length must equal the number of matching bases.
    assert sifted["sifted_length"] == len(
        sifted["matching_indices"]
    )

    # The sample and remaining key must partition the sifted key.
    assert (
        detector["sample_size"] + detector["remaining_key_length"]
        == sifted["sifted_length"]
    )

    # No sampled index may be repeated.
    assert len(np.unique(detector["sampled_indices"])) == (
        detector["sample_size"]
    )

    # The disclosed sample must not be part of the remaining key.
    assert len(detector["alice_remaining_key"]) == (
        detector["remaining_key_length"]
    )
    assert len(detector["bob_remaining_key"]) == (
        detector["remaining_key_length"]
    )


def test_complete_bb84_workflow_is_reproducible():
    first = run_bb84_workflow(
        number_of_qubits=500,
        eve_rate=0.5,
        seed=400,
    )

    second = run_bb84_workflow(
        number_of_qubits=500,
        eve_rate=0.5,
        seed=400,
    )

    assert np.array_equal(
        first["sifted"]["alice_key"],
        second["sifted"]["alice_key"],
    )
    assert np.array_equal(
        first["sifted"]["bob_key"],
        second["sifted"]["bob_key"],
    )
    assert first["qber"]["qber_percentage"] == (
        second["qber"]["qber_percentage"]
    )
    assert first["detector"]["status"] == (
        second["detector"]["status"]
    )
    assert np.array_equal(
        first["detector"]["sampled_indices"],
        second["detector"]["sampled_indices"],
    )
