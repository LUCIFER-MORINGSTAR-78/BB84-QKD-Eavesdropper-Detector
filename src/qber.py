import numpy as np


def calculate_qber(alice_key, bob_key):
    """Calculate Quantum Bit Error Rate between sifted keys."""

    alice_key = np.asarray(alice_key)
    bob_key = np.asarray(bob_key)

    if len(alice_key) != len(bob_key):
        raise ValueError("Both keys must have equal lengths.")

    if len(alice_key) == 0:
        raise ValueError("Cannot calculate QBER for empty keys.")

    if not np.all(np.isin(alice_key, [0, 1])):
        raise ValueError("Alice's key must contain only 0 or 1.")

    if not np.all(np.isin(bob_key, [0, 1])):
        raise ValueError("Bob's key must contain only 0 or 1.")

    mismatches = int(np.sum(alice_key != bob_key))
    total_bits = len(alice_key)

    qber = mismatches / total_bits

    return {
        "mismatches": mismatches,
        "total_bits": total_bits,
        "qber": qber,
        "qber_percentage": qber * 100
    }
