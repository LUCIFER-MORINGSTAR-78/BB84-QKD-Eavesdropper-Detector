import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


def intercept_resend(
    alice_circuit,
    eve_bases=None,
    seed=None,
    intercept_rate=1.0
):
    """
    Simulate a BB84 intercept-resend attack.

    Only the selected fraction of qubits is intercepted.
    All other qubits pass through without disturbance.
    """

    number_of_qubits = alice_circuit.num_qubits

    if number_of_qubits == 0:
        raise ValueError("Alice's circuit must contain qubits.")

    if not 0.0 <= intercept_rate <= 1.0:
        raise ValueError("Interception rate must be between 0 and 1.")

    rng = np.random.default_rng(seed)

    # Generate Eve's measurement bases.
    if eve_bases is None:
        eve_bases = rng.choice(
            ["Z", "X"],
            size=number_of_qubits
        )
    else:
        eve_bases = np.asarray(eve_bases)

    if len(eve_bases) != number_of_qubits:
        raise ValueError("Eve's basis count must match the qubit count.")

    if not all(basis in ("Z", "X") for basis in eve_bases):
        raise ValueError("Eve's bases must contain only Z or X.")

    # Select an exact number of qubits at random.
    intercept_count = int(
        np.floor(intercept_rate * number_of_qubits + 0.5)
    )

    intercepted_indices = np.sort(
        rng.choice(
            number_of_qubits,
            size=intercept_count,
            replace=False
        )
    )

    intercepted_mask = np.zeros(number_of_qubits, dtype=bool)
    intercepted_mask[intercepted_indices] = True

    # -1 means Eve did not measure that qubit.
    eve_bits = np.full(number_of_qubits, -1, dtype=int)

    eve_counts = {}
    eve_circuit = None

    # Eve measures only intercepted qubits.
    if len(intercepted_indices) > 0:

        eve_circuit = QuantumCircuit(
            number_of_qubits,
            len(intercepted_indices)
        )

        eve_circuit.compose(alice_circuit, inplace=True)
        eve_circuit.barrier()

        for classical_index, qubit in enumerate(intercepted_indices):

            if eve_bases[qubit] == "X":
                eve_circuit.h(qubit)

            eve_circuit.measure(qubit, classical_index)

        simulator = AerSimulator(method="stabilizer")

        result = simulator.run(
            eve_circuit,
            shots=1,
            seed_simulator=seed
        ).result()

        eve_counts = result.get_counts()

        # Convert Qiskit's reversed bitstring into intercepted-index order.
        bitstring = next(iter(eve_counts)).replace(" ", "")[::-1]

        measured_bits = np.array(
            [int(bit) for bit in bitstring]
        )

        eve_bits[intercepted_indices] = measured_bits

    # Preserve Alice's original states for untouched qubits.
    resend_circuit = alice_circuit.copy()

    # Replace only the states Eve intercepted.
    for qubit in intercepted_indices:

        resend_circuit.reset(qubit)

        if eve_bits[qubit] == 1:
            resend_circuit.x(qubit)

        if eve_bases[qubit] == "X":
            resend_circuit.h(qubit)

    return {
        "eve_bits": eve_bits,
        "eve_bases": eve_bases,
        "intercepted_mask": intercepted_mask,
        "intercepted_indices": intercepted_indices,
        "intercepted_count": len(intercepted_indices),
        "intercept_rate": intercept_rate,
        "resend_circuit": resend_circuit,
        "eve_circuit": eve_circuit,
        "eve_counts": eve_counts
    }
