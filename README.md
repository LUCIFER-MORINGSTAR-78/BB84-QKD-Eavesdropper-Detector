# BB84 Quantum Key Distribution and Eavesdropper Detector

An educational simulation of the BB84 quantum key distribution protocol using Qiskit. The project models Alice and Bob, simulates an intercept-resend eavesdropping attack, introduces quantum channel noise, and evaluates a QBER-based disturbance detector.

## 1. Project overview

BB84 is a quantum key distribution protocol proposed by Charles Bennett and Gilles Brassard in 1984. It uses quantum states prepared in two conjugate bases to allow two parties to establish a shared key and detect disturbances in the quantum channel.

This project implements a software simulation using Qiskit and Qiskit Aer.

### Objectives

- Generate Alice's random bits and Z/X preparation bases.
- Prepare and measure BB84 qubits.
- Perform basis sifting between Alice and Bob.
- Simulate partial and full Eve intercept-resend attacks.
- Introduce depolarizing channel noise.
- Calculate the Quantum Bit Error Rate (QBER).
- Evaluate a sample-based disturbance detector.
- Study sample-size and threshold sensitivity.
- Compare measured QBER with the theoretical model used by the simulation.

## 2. Features

- BB84 qubit preparation and measurement.
- Random basis selection and key sifting.
- Configurable Eve interception rates.
- Depolarizing channel noise.
- Combined Eve and channel-noise experiments.
- QBER calculation and sample-based disturbance assessment.
- Repeated trials and statistical analysis.
- CSV results and high-resolution graphs.
- Unit and integration tests.

## 3. BB84 workflow

1. Alice generates random bits and independently selects a Z or X basis for each bit.
2. Alice prepares qubits according to the bit values and bases.
3. The qubits pass through a simulated quantum channel. Eve may intercept and resend selected qubits; channel noise may also be applied.
4. Bob independently selects a measurement basis for each qubit and measures the received qubits.
5. Alice and Bob compare basis choices and retain only positions where their bases match.
6. A random sample of the sifted bits is disclosed and compared to estimate QBER.
7. The detector compares sample QBER with a configurable threshold. The disclosed sample is excluded from the remaining key.

## 4. QBER and theoretical model

The Quantum Bit Error Rate is the percentage of compared bits that disagree:

\[
QBER = \frac{\text{Number of mismatches}}{\text{Number of compared bits}}\times 100
\]

For the ideal random-basis intercept-resend model used here:

\[
Q_E = 0.25r
\]

where \(r\) is the fraction of qubits intercepted.

For the depolarizing channel model used in this project:

\[
Q_N = 0.5p
\]

where \(p\) is the depolarizing probability. The combined model is:

\[
Q_{\mathrm{combined}} = Q_E + Q_N - 2Q_EQ_N
\]

These equations describe this simulation's assumptions; they are not a general security proof for all attacks or real-world channels.

## 5. Detector design and interpretation

The default experimental configuration is a 20% sample fraction and an 11% QBER threshold.

| Detector status | Meaning |
|---|---|
| `BELOW_THRESHOLD` | Observed sample QBER is at or below the configured threshold. |
| `HIGH_ERROR_RATE` | Observed sample QBER exceeds the configured threshold. |

The 11% threshold is an illustrative project setting, not a universal BB84 security guarantee. `BELOW_THRESHOLD` does not prove that a key is secure. `HIGH_ERROR_RATE` indicates excessive observed disturbance but does not prove that Eve caused it; channel noise and implementation imperfections can also increase QBER.

## 6. Project structure

```text
BB84-QKD-Eavesdropper-Detector/
|-- src/
|   |-- alice.py
|   |-- bob.py
|   |-- bb84_protocol.py
|   |-- eve.py
|   |-- qber.py
|   `-- detector.py
|-- experiments/
|   |-- interception_experiment.py
|   |-- repeated_trials.py
|   |-- channel_noise_experiment.py
|   |-- combined_attack_noise_experiment.py
|   |-- detector_evaluation.py
|   |-- sample_size_experiment.py
|   |-- threshold_sensitivity_experiment.py
|   |-- combined_threshold_experiment.py
|   `-- plot_results.py
|-- tests/
|   |-- test_alice.py
|   |-- test_bob.py
|   |-- test_bb84_protocol.py
|   |-- test_qber.py
|   |-- test_eve.py
|   |-- test_detector.py
|   `-- test_integration.py
|-- results/
|   |-- graphs/
|   `-- experimental CSV files
|-- docs/
|-- requirements.txt
`-- README.md
```

## 7. Technologies

| Technology | Purpose |
|---|---|
| Python 3.12 | Main programming language |
| Qiskit 2.6.3 | Quantum circuit construction |
| Qiskit Aer 0.18.4 | Quantum circuit simulation |
| NumPy 2.5.5 | Random generation and numerical operations |
| Matplotlib 3.11.2 | Experimental graphs |
| pytest 9.2.0 | Automated testing |

## 8. Installation

### Prerequisites

- Python 3.12
- Conda or another Python environment manager

Clone the repository after it has been published:

```powershell
git clone https://github.com/LUCIFER-MORINGSTAR-78/BB84-QKD-Eavesdropper-Detector.git
cd BB84-QKD-Eavesdropper-Detector
```

The repository URL above is the intended project location.

Create and activate the Conda environment:

```powershell
conda create -n bb84-qkd python=3.12 -y
conda activate bb84-qkd
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## 9. Running the experiments

Run these commands from the project root with the `bb84-qkd` environment activated.

### Experiment 1 — Eve interception

```powershell
python -m experiments.interception_experiment
```

Evaluates interception rates of 0%, 25%, 50%, 75%, and 100%.

### Experiment 2 — Repeated interception trials

```powershell
python -m experiments.repeated_trials
```

Measures QBER variation across repeated trials.

### Experiment 3 — Channel noise

```powershell
python -m experiments.channel_noise_experiment
```

Studies different depolarizing noise probabilities.

### Experiment 4 — Combined Eve and channel noise

```powershell
python -m experiments.combined_attack_noise_experiment
```

Evaluates combined intercept-resend and channel-noise effects.

### Experiment 5 — Detector evaluation

```powershell
python -m experiments.detector_evaluation
```

Evaluates detector flag rates under different Eve interception rates.

### Experiment 6 — Sample-size sensitivity

```powershell
python -m experiments.sample_size_experiment
```

Studies how the sample fraction affects detection performance.

### Experiment 7 — Threshold sensitivity

```powershell
python -m experiments.threshold_sensitivity_experiment
```

Evaluates different thresholds under Eve attacks and channel noise.

### Experiment 8 — Combined threshold evaluation

```powershell
python -m experiments.combined_threshold_experiment
```

Evaluates combinations of Eve interception rates, channel noise probabilities, and detector thresholds.

The experiment scripts save their CSV results and graphs under `results/`. Some experiments perform thousands of simulations and may take longer to finish.

`plot_results.py` is a legacy plotting utility containing hard-coded recorded interception results. Its plotting and file-writing workflow runs only when explicitly executed, because it is protected by a `main()` function and an `if __name__ == "__main__": main()` guard. It is separate from the primary experiment commands.

## 10. Representative experimental results

### Interception experiment

| Eve interception | Measured QBER | Theoretical QBER |
|---:|---:|---:|
| 0% | 0.00% | 0.00% |
| 25% | 5.60% | 6.25% |
| 50% | 14.26% | 12.50% |
| 75% | 19.55% | 18.75% |
| 100% | 24.37% | 25.00% |

The measured QBER increases as the fraction of intercepted qubits increases. Finite sample sizes cause deviations from theoretical expectations.

### Detector evaluation

| Eve interception | Detection rate |
|---:|---:|
| 0% | 0.00% |
| 25% | 10.00% |
| 50% | 73.33% |
| 75% | 96.67% |
| 100% | 100.00% |

These rates are from 30 trials per interception rate, with a 20% sample fraction and an 11% threshold. They are experimental observations, not guaranteed detection probabilities.

### Combined Eve and noise validation

Two separate experiments investigate the combined effects of Eve interception and channel noise:

- **Combined attack and noise experiment (**`combined_attack_noise_experiment.py`**):** Evaluates 25 scenarios using five Eve interception rates and five channel-noise probabilities, with 20 trials per scenario. Results are saved in `results/combined_attack_noise_results.csv`.
- **Combined threshold evaluation (**`combined_threshold_experiment.py`**):** Evaluates 20 scenarios using five Eve interception rates and four channel-noise probabilities, with 200 trials per scenario. It also evaluates six detector thresholds. For the actual-QBER comparison against the theoretical model, the maximum absolute difference was approximately **0.24 percentage points**, and the average absolute difference was approximately **0.07 percentage points**.

These are experimental observations for the tested simulation configurations, not a general security proof or guarantee of detector performance.

## 11. Automated tests

Run the complete test suite:

```powershell
python -m pytest -q
```

Verified result:

```text
91 passed
```

Tests cover Alice's bit and basis generation, qubit preparation, Bob's measurement, basis sifting, QBER calculation, Eve's intercept-resend behaviour, detector validation and sampling, and complete workflow integration and reproducibility.

## 12. Limitations and future work

This is an educational software simulation, not a complete production-grade QKD implementation.

Current limitations:

- No physical quantum hardware or real quantum communication channel.
- Idealized state preparation and measurement.
- No complete finite-key security analysis or formal security proof.
- No implemented authenticated classical communication.
- No complete error correction or information reconciliation.
- No privacy amplification.
- No comprehensive modelling of photon loss or detector imperfections.

Possible future improvements include finite-key statistical analysis, error correction, privacy amplification, realistic channel-loss and detector models, alternative eavesdropping strategies, and suitable hardware experiments.

## 13. Security interpretation

QBER indicates disturbance but cannot independently identify its cause. A high QBER may result from eavesdropping, channel noise, or implementation imperfections. A low observed sample QBER does not establish that the remaining key is secure.

A practical BB84 implementation requires additional protocol steps, authenticated classical communication, and an appropriate security proof.
