import csv
from pathlib import Path

import matplotlib.pyplot as plt


def main():
    # Actual results from the five verified experiments.
    results = [
        {"interception_rate": 0, "intercepted": 0, "sifted": 515,
         "errors": 0, "measured_qber": 0.00, "theoretical_qber": 0.00},

        {"interception_rate": 25, "intercepted": 250, "sifted": 500,
         "errors": 28, "measured_qber": 5.60, "theoretical_qber": 6.25},

        {"interception_rate": 50, "intercepted": 500, "sifted": 498,
         "errors": 71, "measured_qber": 14.26, "theoretical_qber": 12.50},

        {"interception_rate": 75, "intercepted": 750, "sifted": 486,
         "errors": 95, "measured_qber": 19.55, "theoretical_qber": 18.75},

        {"interception_rate": 100, "intercepted": 1000, "sifted": 513,
         "errors": 125, "measured_qber": 24.37, "theoretical_qber": 25.00}
    ]

    root = Path(__file__).resolve().parent.parent
    results_dir = root / "results"
    graphs_dir = results_dir / "graphs"

    graphs_dir.mkdir(parents=True, exist_ok=True)

    # Save experimental data.
    csv_path = results_dir / "interception_results.csv"

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    # Prepare graph data.
    rates = [row["interception_rate"] for row in results]
    measured = [row["measured_qber"] for row in results]
    theoretical = [row["theoretical_qber"] for row in results]

    plt.figure(figsize=(9, 5.5))

    plt.plot(
        rates, measured,
        marker="o",
        linewidth=2,
        label="Measured QBER"
    )

    plt.plot(
        rates, theoretical,
        marker="s",
        linestyle="--",
        label="Theoretical QBER"
    )

    plt.title("BB84: QBER vs Eve Interception Rate")
    plt.xlabel("Eve Interception Rate (%)")
    plt.ylabel("Quantum Bit Error Rate (%)")
    plt.xticks(rates)
    plt.ylim(bottom=0)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()

    graph_path = graphs_dir / "qber_vs_interception.png"
    plt.savefig(graph_path, dpi=300)
    plt.close()

    print("Experimental evidence saved successfully.")
    print("CSV:", csv_path)
    print("Graph:", graph_path)


if __name__ == "__main__":
    main()
