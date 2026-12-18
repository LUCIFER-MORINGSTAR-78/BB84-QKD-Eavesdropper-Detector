import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from qiskit_aer.noise import pauli_error

from src.alice import generate_bits, generate_bases, prepare_qubits
from src.bob import generate_bases as bob_generate_bases
from src.bob import measure_qubits, extract_measured_bits
from src.bb84_protocol import sift_key
from src.qber import calculate_qber


def run_noise_experiment(
    number_of_qubits=1000,
    trials=30,
    base_seed=5000
):
    noise_levels = [0.0, 0.02, 0.05, 0.10, 0.15]
    summaries = []

    for level_index, noise_probability in enumerate(noise_levels):
        qber_values = []
        sifted_values = []
        error_values = []

        print(
            f"\nTesting depolarizing probability: "
            f"{noise_probability:.0%}"
        )

        # Single-qubit depolarizing channel represented as
        # a probabilistic mixture of Pauli operations.
        channel = pauli_error([
            ("I", 1 - 3 * noise_probability / 4),
            ("X", noise_probability / 4),
            ("Y", noise_probability / 4),
            ("Z", noise_probability / 4)
        ])

        noise_instruction = channel.to_instruction()

        for trial in range(trials):
            seed = base_seed + level_index * 10000 + trial * 10

            alice_bits = generate_bits(number_of_qubits, seed)
            alice_bases = generate_bases(number_of_qubits, seed + 1)

            alice_circuit = prepare_qubits(
                alice_bits,
                alice_bases
            )

            # Apply channel noise independently to each transmitted qubit.
            for qubit in range(number_of_qubits):
                alice_circuit.append(
                    noise_instruction,
                    [qubit]
                )

            bob_bases = bob_generate_bases(
                number_of_qubits,
                seed + 2
            )

            counts, _ = measure_qubits(
                alice_circuit,
                bob_bases,
                shots=1,
                seed=seed + 3
            )

            bob_bits = extract_measured_bits(counts)

            sifted = sift_key(
                alice_bits,
                alice_bases,
                bob_bits,
                bob_bases
            )

            qber = calculate_qber(
                sifted["alice_key"],
                sifted["bob_key"]
            )

            qber_values.append(qber["qber_percentage"])
            sifted_values.append(sifted["sifted_length"])
            error_values.append(qber["mismatches"])

        mean_qber = float(np.mean(qber_values))
        std_qber = float(np.std(qber_values, ddof=1))

        total_errors = int(np.sum(error_values))
        total_sifted = int(np.sum(sifted_values))

        pooled_qber = (
            total_errors / total_sifted * 100
            if total_sifted else float("nan")
        )

        theoretical_qber = noise_probability * 50

        summaries.append({
            "noise_probability": int(noise_probability * 100),
            "trials": trials,
            "transmitted_per_trial": number_of_qubits,
            "mean_sifted_bits": float(np.mean(sifted_values)),
            "mean_qber": mean_qber,
            "std_qber": std_qber,
            "pooled_qber": pooled_qber,
            "theoretical_qber": theoretical_qber
        })

        print(
            f"Mean QBER: {mean_qber:.2f}% | "
            f"Std Dev: {std_qber:.2f}% | "
            f"Expected: {theoretical_qber:.2f}%"
        )

    return summaries


def save_results(summaries):
    results_dir = Path("results")
    graph_dir = results_dir / "graphs"

    graph_dir.mkdir(parents=True, exist_ok=True)

    csv_path = results_dir / "channel_noise_results.csv"

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(summaries[0].keys())
        )
        writer.writeheader()
        writer.writerows(summaries)

    levels = [row["noise_probability"] for row in summaries]
    means = [row["mean_qber"] for row in summaries]
    stds = [row["std_qber"] for row in summaries]
    expected = [row["theoretical_qber"] for row in summaries]

    plt.figure(figsize=(9, 6))

    plt.errorbar(
        levels,
        means,
        yerr=stds,
        marker="o",
        capsize=5,
        linewidth=2,
        label="Measured mean QBER ± 1 SD"
    )

    plt.plot(
        levels,
        expected,
        marker="s",
        linestyle="--",
        label="Theoretical QBER"
    )

    plt.title("BB84 QBER vs Quantum Channel Noise")
    plt.xlabel("Depolarizing Probability (%)")
    plt.ylabel("Quantum Bit Error Rate (%)")
    plt.xticks(levels)
    plt.ylim(bottom=0)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    graph_path = graph_dir / "qber_vs_channel_noise.png"
    plt.savefig(graph_path, dpi=300)
    plt.close()

    print("\n========== CHANNEL NOISE SUMMARY ==========")
    print(
        f"{'Noise':<12}"
        f"{'Mean QBER':<14}"
        f"{'Std Dev':<12}"
        f"{'Expected':<12}"
        f"{'Mean Sifted'}"
    )

    for row in summaries:
        print(
            f"{row['noise_probability']:<12}%"
            f"{row['mean_qber']:<14.2f}"
            f"{row['std_qber']:<12.2f}"
            f"{row['theoretical_qber']:<12.2f}"
            f"{row['mean_sifted_bits']:.1f}"
        )

    print("============================================")
    print("\nCSV:", csv_path.resolve())
    print("Graph:", graph_path.resolve())
    print("\nChannel noise evidence saved successfully.")


if __name__ == "__main__":
    results = run_noise_experiment(
        number_of_qubits=1000,
        trials=30,
        base_seed=5000
    )

    save_results(results)
