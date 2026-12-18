from src.alice import generate_bits, generate_bases, prepare_qubits
from src.bob import generate_bases as bob_generate_bases
from src.bob import measure_qubits, extract_measured_bits
from src.eve import intercept_resend
from src.bb84_protocol import sift_key
from src.qber import calculate_qber


def run_experiment(
    number_of_qubits=1000,
    intercept_rate=1.0,
    seed=42
):
    # Generate Alice's random bits and bases.
    alice_bits = generate_bits(number_of_qubits, seed)
    alice_bases = generate_bases(number_of_qubits, seed + 1)

    # Alice prepares the quantum states.
    alice_circuit = prepare_qubits(alice_bits, alice_bases)

    # Eve intercepts the requested fraction of qubits.
    eve = intercept_resend(
        alice_circuit,
        seed=seed + 2,
        intercept_rate=intercept_rate
    )

    # Bob chooses measurement bases.
    bob_bases = bob_generate_bases(number_of_qubits, seed + 3)

    # Bob measures the received quantum states.
    counts, _ = measure_qubits(
        eve["resend_circuit"],
        bob_bases,
        shots=1,
        seed=seed + 4
    )

    bob_bits = extract_measured_bits(counts)

    # Alice and Bob perform basis sifting.
    sifted = sift_key(
        alice_bits,
        alice_bases,
        bob_bits,
        bob_bases
    )

    # Calculate QBER.
    qber = calculate_qber(
        sifted["alice_key"],
        sifted["bob_key"]
    )

    expected_qber = intercept_rate * 25

    result = {
        "transmitted_qubits": number_of_qubits,
        "intercept_rate": intercept_rate,
        "intercepted_count": eve["intercepted_count"],
        "sifted_bits": sifted["sifted_length"],
        "mismatches": qber["mismatches"],
        "qber_percentage": qber["qber_percentage"],
        "expected_qber": expected_qber
    }

    print("\n========== BB84 EXPERIMENT ==========")
    print("Transmitted qubits:", number_of_qubits)
    print("Requested interception:", f"{intercept_rate:.0%}")
    print("Actual intercepted:", eve["intercepted_count"])
    print("Sifted bits:", sifted["sifted_length"])
    print("Mismatches:", qber["mismatches"])
    print("Measured QBER:", f"{qber['qber_percentage']:.2f}%")
    print("Theoretical QBER:", f"{expected_qber:.2f}%")
    print("=====================================")

    return result


def run_all_experiments(number_of_qubits=1000, seed=42):
    rates = [0.0, 0.25, 0.50, 0.75, 1.0]

    results = []

    for index, rate in enumerate(rates):
        result = run_experiment(
            number_of_qubits=number_of_qubits,
            intercept_rate=rate,
            seed=seed + index
        )

        results.append(result)

    print("\n\n========== COMPARISON TABLE ==========")
    print(
        f"{'Eve Rate':<12}"
        f"{'Intercepted':<15}"
        f"{'Sifted':<12}"
        f"{'Errors':<10}"
        f"{'Measured QBER':<16}"
        f"{'Expected QBER'}"
    )

    for result in results:
        print(
            f"{result['intercept_rate']:<12.0%}"
            f"{result['intercepted_count']:<15}"
            f"{result['sifted_bits']:<12}"
            f"{result['mismatches']:<10}"
            f"{result['qber_percentage']:<16.2f}"
            f"{result['expected_qber']:.2f}%"
        )

    print("======================================")

    return results


if __name__ == "__main__":
    run_all_experiments()
