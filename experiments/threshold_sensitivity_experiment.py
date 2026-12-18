import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from src.alice import generate_bits, generate_bases as alice_generate_bases, prepare_qubits
from src.bob import generate_bases as bob_generate_bases, measure_qubits, extract_measured_bits
from src.eve import intercept_resend
from src.bb84_protocol import sift_key
from src.qber import calculate_qber
from src.detector import assess_security


NUMBER_OF_QUBITS = 1000
TRIALS = 200

THRESHOLDS = [5.0, 7.5, 10.0, 11.0, 12.5, 15.0]

SCENARIOS = [
    {"name": "Clean channel", "eve": 0.0, "noise": 0.0},
    {"name": "Eve 25%", "eve": 0.25, "noise": 0.0},
    {"name": "Eve 50%", "eve": 0.50, "noise": 0.0},
    {"name": "Eve 75%", "eve": 0.75, "noise": 0.0},
    {"name": "Eve 100%", "eve": 1.0, "noise": 0.0},
    {"name": "Noise 5%", "eve": 0.0, "noise": 0.05},
    {"name": "Noise 10%", "eve": 0.0, "noise": 0.10},
    {"name": "Noise 15%", "eve": 0.0, "noise": 0.15},
]


def apply_depolarizing_noise(circuit, probability, seed):
    """
    Apply an independent single-qubit depolarizing channel
    using randomly selected Pauli gates.

    I probability = 1 - 3p/4
    X, Y, Z probabilities = p/4 each.
    """
    noisy_circuit = circuit.copy()

    if probability == 0:
        return noisy_circuit

    rng = np.random.default_rng(seed)

    paulis = ["I", "X", "Y", "Z"]
    probabilities = [
        1 - 3 * probability / 4,
        probability / 4,
        probability / 4,
        probability / 4
    ]

    errors = rng.choice(
        paulis,
        size=noisy_circuit.num_qubits,
        p=probabilities
    )

    for qubit, error in enumerate(errors):
        if error == "X":
            noisy_circuit.x(qubit)
        elif error == "Y":
            noisy_circuit.y(qubit)
        elif error == "Z":
            noisy_circuit.z(qubit)

    return noisy_circuit


def run_trial(eve_rate, noise_probability, seed):
    """Run one Alice-Eve-channel-Bob simulation."""

    bits = generate_bits(NUMBER_OF_QUBITS, seed=seed)

    alice_bases = alice_generate_bases(
        NUMBER_OF_QUBITS,
        seed=seed + 1
    )

    alice_circuit = prepare_qubits(bits, alice_bases)

    eve_result = intercept_resend(
        alice_circuit,
        seed=seed + 2,
        intercept_rate=eve_rate
    )

    channel_circuit = apply_depolarizing_noise(
        eve_result["resend_circuit"],
        noise_probability,
        seed + 3
    )

    bob_bases = bob_generate_bases(
        NUMBER_OF_QUBITS,
        seed=seed + 4
    )

    counts, _ = measure_qubits(
        channel_circuit,
        bob_bases,
        shots=1,
        seed=seed + 5
    )

    bob_bits = extract_measured_bits(counts)

    sifted = sift_key(
        bits,
        alice_bases,
        bob_bits,
        bob_bases
    )

    alice_key = sifted["alice_key"]
    bob_key = sifted["bob_key"]

    actual_qber = calculate_qber(
        alice_key,
        bob_key
    )["qber_percentage"]

    return alice_key, bob_key, actual_qber


def run_experiment():
    all_results = []

    print("\nBB84 THRESHOLD SENSITIVITY EXPERIMENT")
    print("=" * 95)
    print("Trials per scenario:", TRIALS)
    print("Thresholds:", THRESHOLDS)

    for scenario_index, scenario in enumerate(SCENARIOS):
        print(
            f"\nRunning {scenario['name']} | "
            f"Eve={scenario['eve'] * 100:.0f}% | "
            f"Noise={scenario['noise'] * 100:.0f}%"
        )

        trial_data = []

        for trial in range(TRIALS):
            seed = (
                20261216
                + scenario_index * 100000
                + trial * 10
            )

            alice_key, bob_key, actual_qber = run_trial(
                scenario["eve"],
                scenario["noise"],
                seed
            )

            trial_data.append({
                "alice_key": alice_key,
                "bob_key": bob_key,
                "actual_qber": actual_qber,
                "seed": seed
            })

        # Reuse each trial's sample positions for every threshold.
        for threshold in THRESHOLDS:
            detected_count = 0
            sample_qbers = []

            for data in trial_data:
                detection = assess_security(
                    data["alice_key"],
                    data["bob_key"],
                    threshold=threshold,
                    sample_fraction=0.20,
                    seed=data["seed"] + 6
                )

                sample_qbers.append(detection["sample_qber"])

                if detection["status"] == "HIGH_ERROR_RATE":
                    detected_count += 1

            rate = detected_count / TRIALS * 100

            row = {
                "scenario": scenario["name"],
                "eve_interception_percent": scenario["eve"] * 100,
                "noise_probability_percent": scenario["noise"] * 100,
                "threshold_percent": threshold,
                "trials": TRIALS,
                "mean_actual_qber_percent": round(
                    np.mean([d["actual_qber"] for d in trial_data]), 3
                ),
                "mean_sample_qber_percent": round(
                    np.mean(sample_qbers), 3
                ),
                "flagged_trials": detected_count,
                "unflagged_trials": TRIALS - detected_count,
                "flag_rate_percent": round(rate, 2)
            }

            all_results.append(row)

            print(
                f"  Threshold {threshold:>4.1f}% | "
                f"Flagged {detected_count:>3}/{TRIALS} | "
                f"Flag rate {rate:>6.2f}%"
            )

    output_dir = Path("results")
    graph_dir = output_dir / "graphs"

    output_dir.mkdir(exist_ok=True)
    graph_dir.mkdir(parents=True, exist_ok=True)

    csv_path = output_dir / "threshold_sensitivity_results.csv"

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=all_results[0].keys()
        )
        writer.writeheader()
        writer.writerows(all_results)

    # Plot detection performance for Eve-only scenarios.
    plt.figure(figsize=(10, 6))

    for scenario in SCENARIOS[:5]:
        rows = [
            row for row in all_results
            if row["scenario"] == scenario["name"]
        ]

        plt.plot(
            [row["threshold_percent"] for row in rows],
            [row["flag_rate_percent"] for row in rows],
            marker="o",
            linewidth=2,
            label=scenario["name"]
        )

    plt.xlabel("QBER decision threshold (%)")
    plt.ylabel("Detection rate (%)")
    plt.title("BB84 Detector: Threshold Sensitivity")
    plt.xticks(THRESHOLDS)
    plt.ylim(-5, 105)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    eve_graph = graph_dir / "threshold_sensitivity_eve.png"
    plt.savefig(eve_graph, dpi=300)
    plt.close()

    # Plot disturbance flags for noise-only scenarios.
    plt.figure(figsize=(10, 6))

    for scenario in SCENARIOS[5:]:
        rows = [
            row for row in all_results
            if row["scenario"] == scenario["name"]
        ]

        plt.plot(
            [row["threshold_percent"] for row in rows],
            [row["flag_rate_percent"] for row in rows],
            marker="o",
            linewidth=2,
            label=scenario["name"]
        )

    plt.xlabel("QBER decision threshold (%)")
    plt.ylabel("Disturbance flag rate (%)")
    plt.title("BB84 Detector: Response to Channel Noise Without Eve")
    plt.xticks(THRESHOLDS)
    plt.ylim(-5, 105)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    noise_graph = graph_dir / "threshold_sensitivity_noise.png"
    plt.savefig(noise_graph, dpi=300)
    plt.close()

    print("\nExperiment completed.")
    print("\nGenerated files:")
    print(csv_path)
    print(eve_graph)
    print(noise_graph)


if __name__ == "__main__":
    run_experiment()
