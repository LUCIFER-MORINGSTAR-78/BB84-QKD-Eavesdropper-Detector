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
TRIALS = 30
INTERCEPTION_RATES = [0.0, 0.25, 0.50, 0.75, 1.0]
THRESHOLD = 11.0
SAMPLE_FRACTION = 0.20


def run_detection_trial(interception_rate, seed):
    """Run one complete Alice-Eve-Bob trial and assess its sample QBER."""

    bits = generate_bits(NUMBER_OF_QUBITS, seed=seed)
    alice_bases = alice_generate_bases(
        NUMBER_OF_QUBITS,
        seed=seed + 1
    )

    alice_circuit = prepare_qubits(bits, alice_bases)

    eve_result = intercept_resend(
        alice_circuit,
        seed=seed + 2,
        intercept_rate=interception_rate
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
        sample_fraction=SAMPLE_FRACTION,
        seed=seed + 5
    )

    return {
        "interception_rate": interception_rate * 100,
        "intercepted_count": eve_result["intercepted_count"],
        "sifted_bits": len(alice_key),
        "actual_qber": actual_qber,
        "sample_qber": detection["sample_qber"],
        "detector_status": detection["status"],
        "detected": detection["status"] == "HIGH_ERROR_RATE"
    }


def run_evaluation():
    results = []

    print("\nBB84 DETECTOR EVALUATION")
    print("=" * 76)

    for rate_index, rate in enumerate(INTERCEPTION_RATES):
        trial_results = []

        for trial in range(TRIALS):
            seed = 20261216 + rate_index * 10000 + trial * 10

            result = run_detection_trial(
                interception_rate=rate,
                seed=seed
            )

            trial_results.append(result)

        detection_count = sum(
            result["detected"] for result in trial_results
        )

        detection_percentage = (
            detection_count / TRIALS
        ) * 100

        mean_actual_qber = np.mean([
            result["actual_qber"] for result in trial_results
        ])

        mean_sample_qber = np.mean([
            result["sample_qber"] for result in trial_results
        ])

        mean_sifted = np.mean([
            result["sifted_bits"] for result in trial_results
        ])

        summary = {
            "eve_interception_percent": rate * 100,
            "trials": TRIALS,
            "mean_sifted_bits": round(mean_sifted, 2),
            "mean_actual_qber_percent": round(mean_actual_qber, 3),
            "mean_sample_qber_percent": round(mean_sample_qber, 3),
            "detected_trials": detection_count,
            "missed_trials": TRIALS - detection_count,
            "detection_rate_percent": round(detection_percentage, 2),
            "threshold_percent": THRESHOLD
        }

        results.append(summary)

        print(
            f"Eve {rate * 100:>5.0f}% | "
            f"Actual QBER {mean_actual_qber:>6.2f}% | "
            f"Sample QBER {mean_sample_qber:>6.2f}% | "
            f"Detected {detection_count:>2}/{TRIALS} | "
            f"Detection rate {detection_percentage:>6.2f}%"
        )

    output_dir = Path("results")
    graph_dir = output_dir / "graphs"

    output_dir.mkdir(exist_ok=True)
    graph_dir.mkdir(parents=True, exist_ok=True)

    csv_path = output_dir / "detector_evaluation_results.csv"

    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    graph_path = graph_dir / "detector_detection_rate.png"

    rates = [row["eve_interception_percent"] for row in results]
    detection_rates = [
        row["detection_rate_percent"] for row in results
    ]

    plt.figure(figsize=(9, 5))
    plt.plot(
        rates,
        detection_rates,
        marker="o",
        linewidth=2
    )
    plt.axhline(
        100,
        linestyle="--",
        linewidth=1,
        label="100% detection"
    )
    plt.xlabel("Eve interception rate (%)")
    plt.ylabel("Detector detection rate (%)")
    plt.title(
        f"BB84 QBER Detector Performance "
        f"({TRIALS} trials per interception rate)"
    )
    plt.xticks(rates)
    plt.ylim(-5, 105)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(graph_path, dpi=300)
    plt.close()

    print("\nFiles generated:")
    print(csv_path)
    print(graph_path)

    return results


if __name__ == "__main__":
    run_evaluation()
