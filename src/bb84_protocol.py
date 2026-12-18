import numpy as np


def sift_key(alice_bits, alice_bases, bob_bits, bob_bases):
    """
    Perform BB84 basis sifting.

    Retain bits only when Alice and Bob used the same basis.
    Bit values are not publicly revealed during sifting.
    """
    alice_bits = np.asarray(alice_bits)
    alice_bases = np.asarray(alice_bases)
    bob_bits = np.asarray(bob_bits)
    bob_bases = np.asarray(bob_bases)

    lengths = {
        len(alice_bits),
        len(alice_bases),
        len(bob_bits),
        len(bob_bases)
    }

    if len(lengths) != 1:
        raise ValueError("All input arrays must have equal lengths.")

    if not all(bit in (0, 1) for bit in alice_bits):
        raise ValueError("Alice's bits must contain only 0 or 1.")

    if not all(bit in (0, 1) for bit in bob_bits):
        raise ValueError("Bob's bits must contain only 0 or 1.")

    if not all(basis in ("Z", "X") for basis in alice_bases):
        raise ValueError("Alice's bases must contain only Z or X.")

    if not all(basis in ("Z", "X") for basis in bob_bases):
        raise ValueError("Bob's bases must contain only Z or X.")

    matching_indices = np.where(alice_bases == bob_bases)[0]

    alice_key = alice_bits[matching_indices]
    bob_key = bob_bits[matching_indices]

    return {
        "matching_indices": matching_indices,
        "alice_key": alice_key,
        "bob_key": bob_key,
        "sifted_length": len(matching_indices)
    }
