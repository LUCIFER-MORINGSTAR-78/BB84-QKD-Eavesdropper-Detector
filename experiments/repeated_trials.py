import csv
import io
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from experiments.interception_experiment import run_experiment


def run_repeated_experiments(
    number_of_qubits=1000,
    trials=30,
    base_seed=1000
):
    rates = [0.0, 0.25, 0.50, 0.75, 1.0]
    summaries = []

    for rate_index, rate in enumerate(rates):
        qber_values = []
        sifted_values = []
        error_values = []

        print(f"\nRunning Eve interception rate: {rate:.0%}")

        for trial in range(trials):
            seed = base_seed + rate_index * 10000 + trial * 10

            # Suppress individual experiment output.
            with redirect_stdout(io.StringIO()):
                result = run_experiment(
                    number_of_qubits=number_of_qubits,
                    intercept_rate=rate,
                    seed=seed
                )

            qber_values.append(result["qber_percentage"])
            sifted_values.append(result["sifted_bits"])
            error_values.append(result["mismatches"])

        mean_qber = float(np.mean(qber_values))
        std_qber = float(np.std(qber_values, ddof=1))
        mean_sifted = float(np.mean(sifted_values))
        total_errors = int(np.sum(error_values))
        total_sifted = int(np.sum(sifted_values))

        pooled_qber = (
            total_errors / total_sifted * 100
            if total_sifted > 0 else float("nan")
        )

        theoretical_qber = rate * 25

        summaries.append({
            "interception_rate": int(rate * 100),
            "trials": trials,
            "transmitted_per_trial": number_of_qubits,
            "mean_sifted_bits": mean_sifted,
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

    csv_path = results_dir / "repeated_interception_results.csv"

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(summaries[0].keys())
        )
        writer.writeheader()
        writer.writerows(summaries)

    rates = [row["interception_rate"] for row in summaries]
    means = [row["mean_qber"] for row in summaries]
    stds = [row["std_qber"] for row in summaries]
    theoretical = [row["theoretical_qber"] for row in summaries]

    plt.figure(figsize=(9, 6))

    plt.errorbar(
        rates,
        means,
        yerr=stds,
        marker="o",
        capsize=5,
        linewidth=2,
        label="Measured mean QBER ± 1 SD"
    )

    plt.plot(
        rates,
        theoretical,
        marker="s",
        linestyle="--",
        label="Theoretical QBER"
    )

    plt.title("BB84 QBER vs Eve Interception Rate")
    plt.xlabel("Eve Interception Rate (%)")
    plt.ylabel("Quantum Bit Error Rate (%)")
    plt.xticks(rates)
    plt.ylim(bottom=0)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    graph_path = graph_dir / "qber_vs_interception_repeated.png"
    plt.savefig(graph_path, dpi=300)
    plt.close()

    print("\n========== REPEATED EXPERIMENT SUMMARY ==========")
    print(
        f"{'Eve Rate':<12}"
        f"{'Mean QBER':<14}"
        f"{'Std Dev':<12}"
        f"{'Expected':<12}"
        f"{'Mean Sifted'}"
    )

    for row in summaries:
        print(
            f"{row['interception_rate']:<12}%"
            f"{row['mean_qber']:<14.2f}"
            f"{row['std_qber']:<12.2f}"
            f"{row['theoretical_qber']:<12.2f}"
            f"{row['mean_sifted_bits']:.1f}"
        )

    print("==================================================")
    print("\nCSV:", csv_path.resolve())
    print("Graph:", graph_path.resolve())
    print("\nRepeated experimental evidence saved successfully.")


if __name__ == "__main__":
    results = run_repeated_experiments(
        number_of_qubits=1000,
        trials=30,
        base_seed=1000
    )

    save_results(results)
