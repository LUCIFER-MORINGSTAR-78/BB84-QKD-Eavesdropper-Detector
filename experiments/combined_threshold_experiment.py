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

EVE_RATES = [0.0, 0.25, 0.50, 0.75, 1.0]
NOISE_LEVELS = [0.0, 0.05, 0.10, 0.15]
THRESHOLDS = [5.0, 7.5, 10.0, 11.0, 12.5, 15.0]

SAMPLE_FRACTION = 0.20


def apply_depolarizing_noise(circuit, probability, seed):
    """Apply a single-qubit depolarizing Pauli channel."""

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
    """Run Alice -> Eve -> noisy channel -> Bob."""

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

    output_dir = Path("results")
    graph_dir = output_dir / "graphs"

    output_dir.mkdir(exist_ok=True)
    graph_dir.mkdir(parents=True, exist_ok=True)

    total_combinations = len(EVE_RATES) * len(NOISE_LEVELS)

    print("\nCOMBINED EVE + NOISE THRESHOLD EXPERIMENT")
    print("=" * 90)
    print("Trials per combination:", TRIALS)
    print("Total combinations:", total_combinations)
    print("Thresholds:", THRESHOLDS)
    print("Total simulations:", total_combinations * TRIALS)

    for eve_index, eve_rate in enumerate(EVE_RATES):
        for noise_index, noise in enumerate(NOISE_LEVELS):

            scenario_name = (
                f"Eve {eve_rate * 100:.0f}% / "
                f"Noise {noise * 100:.0f}%"
            )

            print(f"\nRunning: {scenario_name}")

            trial_data = []

            for trial in range(TRIALS):
                seed = (
                    20261217
                    + eve_index * 1000000
                    + noise_index * 10000
                    + trial * 10
                )

                alice_key, bob_key, actual_qber = run_trial(
                    eve_rate,
                    noise,
                    seed
                )

                trial_data.append({
                    "alice_key": alice_key,
                    "bob_key": bob_key,
                    "actual_qber": actual_qber,
                    "seed": seed
                })

            for threshold in THRESHOLDS:
                detected_count = 0
                sample_qbers = []

                for data in trial_data:
                    detection = assess_security(
                        data["alice_key"],
                        data["bob_key"],
                        threshold=threshold,
                        sample_fraction=SAMPLE_FRACTION,
                        seed=data["seed"] + 6
                    )

                    sample_qbers.append(
                        detection["sample_qber"]
                    )

                    if detection["status"] == "HIGH_ERROR_RATE":
                        detected_count += 1

                detection_rate = detected_count / TRIALS * 100

                row = {
                    "eve_interception_percent": eve_rate * 100,
                    "noise_probability_percent": noise * 100,
                    "scenario": scenario_name,
                    "threshold_percent": threshold,
                    "trials": TRIALS,
                    "mean_actual_qber_percent": round(
                        np.mean([
                            item["actual_qber"] for item in trial_data
                        ]), 3
                    ),
                    "mean_sample_qber_percent": round(
                        np.mean(sample_qbers), 3
                    ),
                    "detected_trials": detected_count,
                    "missed_or_unflagged_trials": TRIALS - detected_count,
                    "detection_or_flag_rate_percent": round(
                        detection_rate, 2
                    )
                }

                all_results.append(row)

                print(
                    f"  Threshold {threshold:>4.1f}% | "
                    f"Flagged {detected_count:>3}/{TRIALS} | "
                    f"Rate {detection_rate:>6.2f}%"
                )

    csv_path = output_dir / "combined_threshold_results.csv"

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=all_results[0].keys()
        )
        writer.writeheader()
        writer.writerows(all_results)

    # Heatmaps: one for each threshold.
    for threshold in THRESHOLDS:
        matrix = np.zeros(
            (len(EVE_RATES), len(NOISE_LEVELS))
        )

        for row in all_results:
            if row["threshold_percent"] == threshold:
                eve_index = EVE_RATES.index(
                    row["eve_interception_percent"] / 100
                )

                noise_index = NOISE_LEVELS.index(
                    row["noise_probability_percent"] / 100
                )

                matrix[eve_index, noise_index] = (
                    row["detection_or_flag_rate_percent"]
                )

        fig, ax = plt.subplots(figsize=(8, 5))

        image = ax.imshow(
            matrix,
            aspect="auto",
            vmin=0,
            vmax=100
        )

        ax.set_xticks(range(len(NOISE_LEVELS)))
        ax.set_xticklabels([
            f"{value * 100:.0f}%" for value in NOISE_LEVELS
        ])

        ax.set_yticks(range(len(EVE_RATES)))
        ax.set_yticklabels([
            f"{value * 100:.0f}%" for value in EVE_RATES
        ])

        ax.set_xlabel("Depolarizing noise probability")
        ax.set_ylabel("Eve interception rate")
        ax.set_title(
            f"Detector Flag Rate at {threshold:.1f}% QBER Threshold"
        )

        for i in range(len(EVE_RATES)):
            for j in range(len(NOISE_LEVELS)):
                ax.text(
                    j,
                    i,
                    f"{matrix[i, j]:.1f}%",
                    ha="center",
                    va="center"
                )

        fig.colorbar(
            image,
            ax=ax,
            label="Flag rate (%)"
        )

        fig.tight_layout()

        graph_path = (
            graph_dir
            / f"combined_threshold_{str(threshold).replace('.', '_')}.png"
        )

        fig.savefig(graph_path, dpi=300)
        plt.close(fig)

    print("\nExperiment completed.")
    print("CSV:", csv_path)
    print("Six threshold heatmaps saved in:", graph_dir)


if __name__ == "__main__":
    run_experiment()
