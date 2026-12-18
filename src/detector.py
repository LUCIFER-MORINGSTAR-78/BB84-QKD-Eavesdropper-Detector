import numpy as np

from src.qber import calculate_qber


def assess_security(
    alice_key,
    bob_key,
    threshold=11.0,
    sample_fraction=0.20,
    seed=None
):
    """
    Estimate QBER using a randomly disclosed sample of sifted bits.

    Bits disclosed for testing are excluded from the remaining key.
    The threshold is an educational decision threshold, not a
    complete BB84 security proof.
    """

    alice_key = np.asarray(alice_key)
    bob_key = np.asarray(bob_key)

    if alice_key.ndim != 1 or bob_key.ndim != 1:
        raise ValueError("Both keys must be one-dimensional.")

    if len(alice_key) != len(bob_key):
        raise ValueError("Both keys must have equal lengths.")

    if len(alice_key) < 2:
        raise ValueError("At least two sifted bits are required.")

    if not np.all(np.isin(alice_key, [0, 1])):
        raise ValueError("Alice's key must contain only 0 or 1.")

    if not np.all(np.isin(bob_key, [0, 1])):
        raise ValueError("Bob's key must contain only 0 or 1.")

    if not 0 <= threshold <= 100:
        raise ValueError("Threshold must be between 0 and 100.")

    if not 0 < sample_fraction < 1:
        raise ValueError("Sample fraction must be greater than 0 and less than 1.")

    total_bits = len(alice_key)

    sample_size = round(total_bits * sample_fraction)
    sample_size = max(1, min(sample_size, total_bits - 1))

    rng = np.random.default_rng(seed)

    sampled_indices = np.sort(
        rng.choice(
            total_bits,
            size=sample_size,
            replace=False
        )
    )

    remaining_mask = np.ones(total_bits, dtype=bool)
    remaining_mask[sampled_indices] = False

    # These sample bits are publicly disclosed for comparison.
    alice_sample = alice_key[sampled_indices]
    bob_sample = bob_key[sampled_indices]

    qber_result = calculate_qber(
        alice_sample,
        bob_sample
    )

    observed_qber = qber_result["qber_percentage"]

    if observed_qber > threshold:
        status = "HIGH_ERROR_RATE"
        decision = (
            "Excessive disturbance detected. "
            "Do not accept the key based on this assessment."
        )
    else:
        status = "BELOW_THRESHOLD"
        decision = (
            "Observed sample QBER is below the configured threshold. "
            "This does not prove that the key is secure."
        )

    return {
        "status": status,
        "decision": decision,
        "threshold": threshold,
        "sample_fraction": sample_fraction,
        "total_sifted_bits": total_bits,
        "sample_size": sample_size,
        "mismatches": qber_result["mismatches"],
        "sample_qber": observed_qber,
        "sampled_indices": sampled_indices,
        "alice_disclosed_sample": alice_sample,
        "bob_disclosed_sample": bob_sample,
        "alice_remaining_key": alice_key[remaining_mask],
        "bob_remaining_key": bob_key[remaining_mask],
        "remaining_key_length": int(np.sum(remaining_mask))
    }
