import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from qiskit_aer.noise import pauli_error

from src.alice import generate_bits, generate_bases, prepare_qubits
from src.bob import generate_bases as bob_generate_bases
from src.bob import measure_qubits, extract_measured_bits
from src.eve import intercept_resend
from src.bb84_protocol import sift_key
from src.qber import calculate_qber


EVE_RATES = [0.0, 0.25, 0.50, 0.75, 1.0]
NOISE_LEVELS = [0.0, 0.02, 0.05, 0.10, 0.15]


def run_combined_experiment(
    number_of_qubits=1000,
    trials=20,
    base_seed=9000
):
    summaries = []

    for eve_index, eve_rate in enumerate(EVE_RATES):

        for noise_index, noise_probability in enumerate(NOISE_LEVELS):

            qber_values = []
            sifted_values = []
            error_values = []

            print(
                f"\nEve: {eve_rate:.0%} | "
                f"Channel noise: {noise_probability:.0%}"
            )

            channel = pauli_error([
                ("I", 1 - 3 * noise_probability / 4),
                ("X", noise_probability / 4),
                ("Y", noise_probability / 4),
                ("Z", noise_probability / 4)
            ])

            noise_instruction = channel.to_instruction()

            for trial in range(trials):

                seed = (
                    base_seed
                    + eve_index * 100000
                    + noise_index * 1000
                    + trial * 10
                )

                # Alice generates and prepares the BB84 states.
                alice_bits = generate_bits(number_of_qubits, seed)
                alice_bases = generate_bases(
                    number_of_qubits,
                    seed + 1
                )

                alice_circuit = prepare_qubits(
                    alice_bits,
                    alice_bases
                )

                # Eve intercepts the requested fraction.
                eve = intercept_resend(
                    alice_circuit,
                    seed=seed + 2,
                    intercept_rate=eve_rate
                )

                # Apply channel noise after Eve's resend operation.
                received_circuit = eve["resend_circuit"].copy()

                for qubit in range(number_of_qubits):
                    received_circuit.append(
                        noise_instruction,
                        [qubit]
                    )

                # Bob chooses independent measurement bases.
                bob_bases = bob_generate_bases(
                    number_of_qubits,
                    seed + 3
                )

                counts, _ = measure_qubits(
                    received_circuit,
                    bob_bases,
                    shots=1,
                    seed=seed + 4
                )

                bob_bits = extract_measured_bits(counts)

                # Alice and Bob retain matching-basis positions.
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
                if total_sifted > 0 else float("nan")
            )

            # Theoretical combined error probability.
            eve_qber = eve_rate * 0.25
            noise_qber = noise_probability * 0.50

            expected_qber = (
                eve_qber
                + noise_qber
                - 2 * eve_qber * noise_qber
            ) * 100

            summaries.append({
                "eve_interception_rate": int(eve_rate * 100),
                "noise_probability": int(noise_probability * 100),
                "trials": trials,
                "transmitted_per_trial": number_of_qubits,
                "mean_sifted_bits": float(np.mean(sifted_values)),
                "mean_qber": mean_qber,
                "std_qber": std_qber,
                "pooled_qber": pooled_qber,
                "theoretical_qber": expected_qber
            })

            print(
                f"Measured mean QBER: {mean_qber:.2f}% | "
                f"Expected: {expected_qber:.2f}%"
            )

    return summaries


def save_results(summaries):
    results_dir = Path("results")
    graph_dir = results_dir / "graphs"

    graph_dir.mkdir(parents=True, exist_ok=True)

    csv_path = results_dir / "combined_attack_noise_results.csv"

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

    measured_matrix = np.zeros(
        (len(EVE_RATES), len(NOISE_LEVELS))
    )

    theoretical_matrix = np.zeros_like(measured_matrix)

    for row in summaries:
        i = EVE_RATES.index(
            row["eve_interception_rate"] / 100
        )
        j = NOISE_LEVELS.index(
            row["noise_probability"] / 100
        )

        measured_matrix[i, j] = row["mean_qber"]
        theoretical_matrix[i, j] = row["theoretical_qber"]

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    images = []

    for ax, matrix, title in [
        (axes[0], measured_matrix, "Measured Mean QBER"),
        (axes[1], theoretical_matrix, "Theoretical QBER")
    ]:
        image = ax.imshow(
            matrix,
            origin="lower",
            aspect="auto",
            vmin=0,
            vmax=max(25, float(np.max(matrix)))
        )

        images.append(image)

        ax.set_title(title)
        ax.set_xlabel("Channel Noise Probability (%)")
        ax.set_ylabel("Eve Interception Rate (%)")

        ax.set_xticks(range(len(NOISE_LEVELS)))
        ax.set_xticklabels(
            [f"{int(level * 100)}%" for level in NOISE_LEVELS]
        )

        ax.set_yticks(range(len(EVE_RATES)))
        ax.set_yticklabels(
            [f"{int(rate * 100)}%" for rate in EVE_RATES]
        )

        for i in range(matrix.shape[0]):
            for j in range(matrix.shape[1]):
                ax.text(
                    j,
                    i,
                    f"{matrix[i, j]:.1f}%",
                    ha="center",
                    va="center"
                )

    fig.colorbar(
        images[0],
        ax=axes,
        label="QBER (%)",
        shrink=0.85
    )

    fig.suptitle(
        "BB84: Combined Eavesdropping and Channel Noise",
        fontsize=14
    )

    fig.tight_layout()

    graph_path = graph_dir / "combined_attack_noise_heatmap.png"
    fig.savefig(graph_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print("\n========== COMBINED EXPERIMENT SUMMARY ==========")
    print("Rows: Eve interception rate")
    print("Columns: Channel noise probability")
    print("\nMeasured mean QBER (%)")

    print(
        "Eve/Noise  "
        + "".join(f"{int(level * 100):>10}%" for level in NOISE_LEVELS)
    )

    for i, rate in enumerate(EVE_RATES):
        print(
            f"{int(rate * 100):>3}%       "
            + "".join(f"{value:>10.2f}" for value in measured_matrix[i])
        )

    print("=================================================")
    print("\nCSV:", csv_path.resolve())
    print("Heatmap:", graph_path.resolve())
    print("\nCombined experiment evidence saved successfully.")


if __name__ == "__main__":
    results = run_combined_experiment(
        number_of_qubits=1000,
        trials=20,
        base_seed=9000
    )

    save_results(results)
