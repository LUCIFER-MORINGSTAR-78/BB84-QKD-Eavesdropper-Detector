import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from src.alice import generate_bits, generate_bases as alice_generate_bases, prepare_qubits
from src.bob import generate_bases as bob_generate_bases, measure_qubits, extract_measured_bits
from src.eve import intercept_resend
from src.bb84_protocol import sift_key
from src.detector import assess_security
from src.qber import calculate_qber


TRIALS = 30
NUMBER_OF_QUBITS = 1000
THRESHOLD = 11.0

EVE_RATES = [0, 25, 50, 75, 100]
SAMPLE_FRACTIONS = [10, 20, 30, 40, 50]


def run_trial(eve_percent, sample_percent, seed):
    bits = generate_bits(NUMBER_OF_QUBITS, seed=seed)

    alice_bases = alice_generate_bases(
        NUMBER_OF_QUBITS,
        seed=seed + 1
    )

    alice_circuit = prepare_qubits(bits, alice_bases)

    eve_result = intercept_resend(
        alice_circuit,
        seed=seed + 2,
        intercept_rate=eve_percent / 100
    )

    bob_bases = bob_generate_bases(
        NUMBER_OF_QUBITS,
        seed=seed + 3
    )

    counts, _ = measure_qubits(
        eve_result["resend_circuit"],
        bob_bases,
        shots=1,
        seed=seed + 4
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

    detection = assess_security(
        alice_key,
        bob_key,
        threshold=THRESHOLD,
        sample_fraction=sample_percent / 100,
        seed=seed + 5
    )

    return {
        "actual_qber": actual_qber,
        "sample_qber": detection["sample_qber"],
        "detected": detection["status"] == "HIGH_ERROR_RATE",
        "remaining_key_bits": detection["remaining_key_length"],
        "sample_bits": detection["sample_size"]
    }


def main():
    rows = []

    print("\nSAMPLE SIZE SENSITIVITY EXPERIMENT")
    print("=" * 85)

    for sample_percent in SAMPLE_FRACTIONS:
        for eve_percent in EVE_RATES:

            trial_results = []

            for trial in range(TRIALS):
                seed = (
                    20261216
                    + sample_percent * 100000
                    + eve_percent * 1000
                    + trial * 10
                )

                trial_results.append(
                    run_trial(
                        eve_percent,
                        sample_percent,
                        seed
                    )
                )

            detections = sum(
                item["detected"] for item in trial_results
            )

            detection_rate = detections / TRIALS * 100

            row = {
                "sample_fraction_percent": sample_percent,
                "eve_interception_percent": eve_percent,
                "trials": TRIALS,
                "threshold_percent": THRESHOLD,
                "mean_actual_qber": round(
                    np.mean([x["actual_qber"] for x in trial_results]), 3
                ),
                "mean_sample_qber": round(
                    np.mean([x["sample_qber"] for x in trial_results]), 3
                ),
                "detected_trials": detections,
                "missed_trials": TRIALS - detections,
                "detection_rate_percent": round(detection_rate, 2),
                "mean_remaining_key_bits": round(
                    np.mean([
                        x["remaining_key_bits"]
                        for x in trial_results
                    ]),
                    2
                )
            }

            rows.append(row)

            print(
                f"Sample {sample_percent:>2}% | "
                f"Eve {eve_percent:>3}% | "
                f"Detection {detection_rate:>6.2f}% | "
                f"False alarms/misses: "
                f"{TRIALS - detections:>2}"
                if eve_percent > 0
                else
                f"Sample {sample_percent:>2}% | "
                f"Eve   0% | "
                f"False alarm rate "
                f"{detection_rate:>6.2f}%"
            )

    results_dir = Path("results")
    graph_dir = results_dir / "graphs"

    results_dir.mkdir(exist_ok=True)
    graph_dir.mkdir(exist_ok=True)

    csv_path = results_dir / "sample_size_results.csv"

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=rows[0].keys()
        )
        writer.writeheader()
        writer.writerows(rows)

    matrix = np.zeros(
        (len(SAMPLE_FRACTIONS), len(EVE_RATES))
    )

    for row in rows:
        i = SAMPLE_FRACTIONS.index(
            row["sample_fraction_percent"]
        )
        j = EVE_RATES.index(
            row["eve_interception_percent"]
        )
        matrix[i, j] = row["detection_rate_percent"]

    graph_path = graph_dir / "sample_size_detection_heatmap.png"

    fig, ax = plt.subplots(figsize=(10, 6))

    image = ax.imshow(
        matrix,
        cmap="viridis",
        vmin=0,
        vmax=100,
        aspect="auto"
    )

    ax.set_xticks(range(len(EVE_RATES)))
    ax.set_xticklabels([f"{x}%" for x in EVE_RATES])
    ax.set_yticks(range(len(SAMPLE_FRACTIONS)))
    ax.set_yticklabels([f"{x}%" for x in SAMPLE_FRACTIONS])

    ax.set_xlabel("Eve interception rate")
    ax.set_ylabel("Disclosed sample fraction")
    ax.set_title("BB84 Detector: Sample Size vs Detection Rate")

    for i in range(len(SAMPLE_FRACTIONS)):
        for j in range(len(EVE_RATES)):
            ax.text(
                j,
                i,
                f"{matrix[i, j]:.1f}%",
                ha="center",
                va="center",
                color="white"
            )

    fig.colorbar(
        image,
        ax=ax,
        label="Detection rate (%)"
    )

    fig.tight_layout()
    fig.savefig(graph_path, dpi=300)
    plt.close(fig)

    print("\nGenerated files:")
    print(csv_path)
    print(graph_path)


if __name__ == "__main__":
    main()
