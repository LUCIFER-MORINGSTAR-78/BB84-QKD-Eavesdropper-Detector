import numpy as np
from qiskit import QuantumCircuit


def generate_bits(number_of_bits, seed=None):
    """Generate random binary bits for Alice."""
    rng = np.random.default_rng(seed)
    return rng.integers(0, 2, size=number_of_bits)


def generate_bases(number_of_bits, seed=None):
    """Randomly select Z or X basis for each bit."""
    rng = np.random.default_rng(seed)
    return rng.choice(["Z", "X"], size=number_of_bits)


def prepare_qubits(bits, bases):
    """Encode Alice's bits into quantum states."""
    if len(bits) != len(bases):
        raise ValueError("The number of bits and bases must match.")

    if len(bits) == 0:
        raise ValueError("At least one bit is required.")

    if not all(bit in (0, 1) for bit in bits):
        raise ValueError("Bits must contain only 0 or 1.")

    if not all(basis in ("Z", "X") for basis in bases):
        raise ValueError("Bases must contain only Z or X.")

    circuit = QuantumCircuit(len(bits))

    for qubit, (bit, basis) in enumerate(zip(bits, bases)):
        if bit == 1:
            circuit.x(qubit)

        if basis == "X":
            circuit.h(qubit)

    return circuit
