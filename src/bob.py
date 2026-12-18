import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


def generate_bases(number_of_bits, seed=None):
    """Generate Bob's random measurement bases."""
    rng = np.random.default_rng(seed)
    return rng.choice(["Z", "X"], size=number_of_bits)


def measure_qubits(alice_circuit, bob_bases, shots=1, seed=None):
    """
    Measure Alice's quantum states using Bob's chosen bases.

    Z basis: direct measurement.
    X basis: apply Hadamard, then measure.
    """
    if len(bob_bases) != alice_circuit.num_qubits:
        raise ValueError("Number of bases must match the qubit count.")

    if not all(basis in ("Z", "X") for basis in bob_bases):
        raise ValueError("Bases must contain only Z or X.")

    if shots < 1:
        raise ValueError("Shots must be at least 1.")

    circuit = alice_circuit.copy()

    circuit.barrier()

    for qubit, basis in enumerate(bob_bases):
        if basis == "X":
            circuit.h(qubit)

    circuit.measure_all()

    simulator = AerSimulator(method="stabilizer")

    result = simulator.run(
        circuit,
        shots=shots,
        seed_simulator=seed
    ).result()

    counts = result.get_counts()

    return counts, circuit

def extract_measured_bits(counts):
    """Convert a single-shot Qiskit result into q0-to-qN bit order."""
    if sum(counts.values()) != 1:
        raise ValueError("Expected exactly one measurement shot.")

    bitstring = next(iter(counts))
    bitstring = bitstring.replace(" ", "")

    return np.array([int(bit) for bit in bitstring[::-1]])
