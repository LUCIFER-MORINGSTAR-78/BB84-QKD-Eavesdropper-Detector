# BB84 Quantum Key Distribution and Eavesdropper Detector

## Technical Report

**Project type:** Educational software simulation
**Protocol:** BB84 with intercept-resend disturbance experiments
**Simulation stack:** Python, Qiskit, Qiskit Aer, NumPy, and Matplotlib

## Table of Contents

1. [Abstract and scope](#1-abstract-and-scope)
2. [Protocol background and implementation](#2-protocol-background-and-implementation)
3. [System architecture and workflow](#3-system-architecture-and-workflow)
4. [QBER and theoretical combined-noise model](#4-qber-and-theoretical-combined-noise-model)
5. [Experimental setup and results](#5-experimental-setup-and-results)
   - [5.1 Eve interception](#51-eve-interception)
   - [5.2 Repeated interception trials](#52-repeated-interception-trials)
   - [5.3 Channel-noise experiment](#53-channel-noise-experiment)
   - [5.4 Combined attack and noise experiment](#54-combined-attack-and-noise-experiment)
   - [5.5 Detector evaluation](#55-detector-evaluation)
   - [5.6 Sample-size sensitivity](#56-sample-size-sensitivity)
   - [5.7 Threshold sensitivity](#57-threshold-sensitivity)
   - [5.8 Combined threshold evaluation](#58-combined-threshold-evaluation)
6. [Automated tests](#6-automated-tests)
7. [Installation and execution](#7-installation-and-execution)
8. [Reproducibility and interpretation](#8-reproducibility-and-interpretation)
9. [Limitations and future work](#9-limitations-and-future-work)
10. [Conclusion](#10-conclusion)
11. [Evidence and verification notes](#11-evidence-and-verification-notes)

## 1. Abstract and scope

This project simulates the BB84 quantum key distribution workflow and measures disturbance caused by a modeled intercept-resend adversary and a depolarizing channel. Alice prepares randomly selected bits in the Z or X basis; Bob measures in independently selected bases; Alice and Bob retain matching-basis positions; and the project computes the bit error rate on the sifted data. A detector samples part of that data and compares the sample QBER to a configured threshold.

The experiments are finite software simulations, not a practical QKD system or a security proof. Reported rates describe the tested settings and saved simulation outputs only. No physical quantum hardware or real communication link was tested.

## 2. Protocol background and implementation

### 2.1 Alice: random data and state preparation

Alice generates binary values and independently selects a preparation basis (`Z` or `X`) for each value. The implementation uses NumPy's random number generator; experiment scripts pass seeds to make the individual random streams reproducible. `prepare_qubits` creates a Qiskit circuit with one qubit per bit:

- The computational-basis state represents the bit: `|0>` for 0 and an X gate applied to `|0>` for 1.
- For an X-basis preparation, a Hadamard gate is applied to that state.

### 2.2 Bob: independent basis choice and measurement

Bob independently selects a Z or X measurement basis for each transmitted qubit. The measurement implementation copies the incoming circuit, applies a Hadamard before measuring qubits assigned to the X basis, then measures all qubits using Qiskit Aer with the stabilizer simulator. A single shot is used by the experiment workflows. The measured bit string is reversed when converted to an array so its order corresponds to qubit indices from q0 upward.

When Alice and Bob use the same basis on a position and no disturbance changes the state, Bob recovers Alice's bit in this idealized circuit model. A different basis can yield a random measurement outcome.

### 2.3 Basis reconciliation and key sifting

The `sift_key` operation compares Alice's and Bob's basis arrays and retains the bit values only at matching positions. It returns matching indices and both sifted arrays. It does not expose bit values as part of basis reconciliation. The ideal independently and uniformly chosen two-basis workflow retains about half of transmitted positions on average; each finite trial can differ from that expectation.

### 2.4 Eve intercept-resend attack

The Eve model selects an exact number of qubits by rounding the requested fraction of the circuit size, then samples that many distinct indices uniformly. For each intercepted qubit, Eve measures in a randomly selected Z or X basis and prepares a replacement state from her measurement result in that same basis. Unintercepted qubits pass through without modification.

If Eve's basis differs from Alice's basis, the measurement and resend can disturb the state. With random independent bases and full interception, the ideal expected sifted-key error rate is 25%. A partial attack scales that expectation linearly as `0.25r`, where `r` is the intercepted fraction. These are expectations for this modeled attack, not universal bounds on arbitrary adversaries.

### 2.5 Depolarizing channel noise

The channel-noise experiments apply independent single-qubit Pauli errors with probability distribution:

| Operation | Probability |
|---|---:|
| Identity (`I`) | `1 - 3p/4` |
| `X` | `p/4` |
| `Y` | `p/4` |
| `Z` | `p/4` |

Here `p` is the configured depolarizing probability. For Z-basis measurements, X and Y errors flip the measured bit; for X-basis measurements, Z and Y errors flip the measured bit. Combining these Pauli outcomes gives the model's expected channel-only bit-error probability of `p/2`. The combined attack experiment uses Qiskit Aer’s Pauli error channel; the threshold experiments sample Pauli operations directly according to the same distribution.

### 2.6 QBER calculation and sample-based detector

For equal-length keys with `N` compared bits and `M` mismatches, the implementation returns:

`QBER = M / N`

and reports the percentage as `100 * M / N`. The full-key QBER is computed for experimental analysis. The detector separately chooses a random sample from the sifted keys, calculates QBER on that sample, and excludes the disclosed sample positions from the remaining-key arrays. The default detector settings used by the main evaluation are a 20% sample fraction and an 11% threshold. The sample size is rounded and constrained to at least one bit and at most one less than the sifted-key length.

The detector flags `HIGH_ERROR_RATE` only when observed sample QBER is strictly greater than the threshold. Equality is reported as `BELOW_THRESHOLD`. That status is not a security certification; it only describes this sample's comparison with the configured decision value.

## 3. System architecture and workflow

The implementation is divided into small modules:

| Component | Responsibility |
|---|---|
| [`src/alice.py`](../src/alice.py) | Random bits/bases and state-preparation circuits |
| [`src/bob.py`](../src/bob.py) | Random measurement bases, Aer measurement, result bit-order conversion |
| [`src/eve.py`](../src/eve.py) | Partial or full intercept-resend operation |
| [`src/bb84_protocol.py`](../src/bb84_protocol.py) | Matching-basis reconciliation and sifted arrays |
| [`src/qber.py`](../src/qber.py) | Mismatch count and QBER |
| [`src/detector.py`](../src/detector.py) | Random sampling, threshold decision, and remaining-key separation |
| [`experiments/`](../experiments/) | Parameter sweeps, summaries, CSV generation, and plots |
| [`tests/`](../tests/) | Unit and workflow tests |
| [`results/`](../results/) | Saved CSV evidence and PNG plots |

The typical workflow is: Alice generates and encodes data; the channel path may apply Eve's attack, noise, or both; Bob measures; basis reconciliation produces sifted data; QBER is calculated; and, where applicable, the detector samples the sifted data. Experiment scripts aggregate trial outputs and save CSV and plot artifacts.

## 4. QBER and theoretical combined-noise model

Let `r` be Eve's interception fraction and `p` the channel depolarizing probability. The model uses:

`Q_E = 0.25r`
`Q_N = 0.5p`

If the attack and channel produce independent bit-error events, a bit is erroneous when exactly one of the two error events occurs. The combined model is therefore:

`Q_combined = Q_E(1 - Q_N) + Q_N(1 - Q_E)`
`Q_combined = Q_E + Q_N - 2 Q_E Q_N`

The experiment scripts express these probabilities as percentages when writing the theoretical-QBER column. This model assumes the random-basis intercept-resend model, the specified Pauli channel, and independent error contributions. It is not a general model of all quantum attacks or physical channels and does not establish protocol security.

## 5. Experimental setup and results

The eight primary experiments are described individually below. Unless stated otherwise, values in tables are read from the checked-in result CSVs, not newly generated runs. The primary Python workflows use 1,000 transmitted qubits per trial in the multi-trial experiments.

### 5.1 Eve interception

**Script:** [`experiments/interception_experiment.py`](../experiments/interception_experiment.py)
**Method:** One 1,000-qubit run at each of five interception rates: 0%, 25%, 50%, 75%, and 100%. The script prints the measured QBER and theoretical value. The checked-in dataset was written by the legacy plotting utility from its hard-coded recorded values; running the experiment module itself does not save these files.

| Eve interception | Measured QBER | Theoretical QBER |
|---:|---:|---:|
| 0% | 0.00% | 0.00% |
| 25% | 5.60% | 6.25% |
| 50% | 14.26% | 12.50% |
| 75% | 19.55% | 18.75% |
| 100% | 24.37% | 25.00% |

The saved measurements rise overall with interception and are close to, but not identical to, the theoretical expectations for these finite runs. Artifacts: [`results/interception_results.csv`](../results/interception_results.csv) and [`results/graphs/qber_vs_interception.png`](../results/graphs/qber_vs_interception.png). The legacy writer is [`experiments/plot_results.py`](../experiments/plot_results.py).

### 5.2 Repeated interception trials

**Script:** [`experiments/repeated_trials.py`](../experiments/repeated_trials.py)
**Method:** 30 trials per interception rate, 1,000 qubits per trial. Reports mean QBER, sample standard deviation (`ddof=1`), pooled QBER, and mean sifted-bit count.

| Eve interception | Mean QBER | Standard deviation | Pooled QBER | Theoretical QBER |
|---:|---:|---:|---:|---:|
| 0% | 0.00% | 0.00% | 0.00% | 0.00% |
| 25% | 6.20% | 0.97 pp | 6.20% | 6.25% |
| 50% | 12.33% | 1.64 pp | 12.33% | 12.50% |
| 75% | 18.99% | 1.39 pp | 18.99% | 18.75% |
| 100% | 24.63% | 1.65 pp | 24.63% | 25.00% |

The repeated means track the modeled expectations in this configuration. Artifacts: [`results/repeated_interception_results.csv`](../results/repeated_interception_results.csv) and [`results/graphs/qber_vs_interception_repeated.png`](../results/graphs/qber_vs_interception_repeated.png).

### 5.3 Channel-noise experiment

**Script:** [`experiments/channel_noise_experiment.py`](../experiments/channel_noise_experiment.py)
**Method:** Five noise probabilities (0%, 2%, 5%, 10%, and 15%), with 30 trials of 1,000 qubits at each probability. The script applies a Pauli-mixture channel and reports mean, standard deviation, pooled, and theoretical QBER.

| Noise probability | Mean measured QBER | Pooled QBER | Theoretical QBER |
|---:|---:|---:|---:|
| 0% | 0.00% | 0.00% | 0.00% |
| 2% | 0.99% | 0.99% | 1.00% |
| 5% | 2.45% | 2.45% | 2.50% |
| 10% | 4.67% | 4.66% | 5.00% |
| 15% | 7.76% | 7.76% | 7.50% |

Measured QBER rises overall with the configured noise and is consistent with the `p/2` expectation at the scale of these trial results. Artifacts: [`results/channel_noise_results.csv`](../results/channel_noise_results.csv) and [`results/graphs/qber_vs_channel_noise.png`](../results/graphs/qber_vs_channel_noise.png).

### 5.4 Combined attack and noise experiment

**Script:** [`experiments/combined_attack_noise_experiment.py`](../experiments/combined_attack_noise_experiment.py)
**Method:** 25 Eve/noise combinations: five Eve rates (0%, 25%, 50%, 75%, and 100%) crossed with five noise probabilities (0%, 2%, 5%, 10%, and 15%). Each combination uses 20 trials of 1,000 qubits; the experiment function defaults to `number_of_qubits=1000` and the executable invocation explicitly supplies that value. Eve is applied before the channel noise. The CSV includes mean and pooled measured QBER, standard deviation, and theoretical combined QBER. This is separate from the combined-threshold study in Section 5.8.

Mean measured QBER by Eve rate and channel-noise probability:

| Eve rate \ Noise | 0% | 2% | 5% | 10% | 15% |
|---:|---:|---:|---:|---:|---:|
| 0% | 0.00% | 0.84% | 2.28% | 4.96% | 7.82% |
| 25% | 6.26% | 7.03% | 8.68% | 10.59% | 12.91% |
| 50% | 12.45% | 13.42% | 14.05% | 16.22% | 18.15% |
| 75% | 19.56% | 19.29% | 20.30% | 22.79% | 23.03% |
| 100% | 25.05% | 25.91% | 26.53% | 27.46% | 28.49% |

The results show increased disturbance overall across the combined sweep, with finite-trial variation in individual cells. No maximum or average theoretical-deviation statistic is attributed to this experiment here. Artifacts: [`results/combined_attack_noise_results.csv`](../results/combined_attack_noise_results.csv) and [`results/graphs/combined_attack_noise_heatmap.png`](../results/graphs/combined_attack_noise_heatmap.png).

### 5.5 Detector evaluation

**Script:** [`experiments/detector_evaluation.py`](../experiments/detector_evaluation.py)
**Method:** 30 trials per Eve rate across five interception rates, using 1,000 qubits, a 20% disclosed sample, and an 11% threshold. The saved detection rate is the fraction of trials whose sampled QBER exceeds that threshold.

| Eve interception | Mean actual QBER | Detected / 30 | Detection rate |
|---:|---:|---:|---:|
| 0% | 0.000% | 0 / 30 | 0.00% |
| 25% | 6.409% | 3 / 30 | 10.00% |
| 50% | 12.224% | 22 / 30 | 73.33% |
| 75% | 18.766% | 29 / 30 | 96.67% |
| 100% | 25.487% | 30 / 30 | 100.00% |

Detection increased with interception in these data. These are empirical outcomes from 30 trials per rate, not guaranteed detection probabilities. Artifacts: [`results/detector_evaluation_results.csv`](../results/detector_evaluation_results.csv) and [`results/graphs/detector_detection_rate.png`](../results/graphs/detector_detection_rate.png).

### 5.6 Sample-size sensitivity

**Script:** [`experiments/sample_size_experiment.py`](../experiments/sample_size_experiment.py)
**Method:** Five sample fractions (10%, 20%, 30%, 40%, and 50%) crossed with five Eve rates, with 30 trials for each of the 25 cells. Each trial uses 1,000 qubits and an 11% threshold. Outputs include mean actual and sample QBER, detection counts/rates, and remaining-key lengths.

Detection rates at the configured 11% threshold:

| Sample fraction \ Eve rate | 0% | 25% | 50% | 75% | 100% |
|---:|---:|---:|---:|---:|---:|
| 10% | 0.00% | 6.67% | 63.33% | 100.00% | 100.00% |
| 20% | 0.00% | 0.00% | 83.33% | 100.00% | 100.00% |
| 30% | 0.00% | 3.33% | 70.00% | 100.00% | 100.00% |
| 40% | 0.00% | 0.00% | 66.67% | 100.00% | 100.00% |
| 50% | 0.00% | 0.00% | 70.00% | 100.00% | 100.00% |

The intermediate rates vary across finite trial sets and sample choices; this table does not establish monotonic performance with sample size. Larger samples also leave fewer undisclosed positions. Artifacts: [`results/sample_size_results.csv`](../results/sample_size_results.csv) and [`results/graphs/sample_size_detection_heatmap.png`](../results/graphs/sample_size_detection_heatmap.png).

### 5.7 Threshold sensitivity

**Script:** [`experiments/threshold_sensitivity_experiment.py`](../experiments/threshold_sensitivity_experiment.py)
**Method:** Eight scenarios (five Eve-only rates and three noise-only probabilities: 5%, 10%, and 15%), with 200 trials per scenario. The six thresholds are 5%, 7.5%, 10%, 11%, 12.5%, and 15%; each scenario's same trial data and sampled positions are evaluated at every threshold. The outputs contain 48 scenario-threshold rows.

At the 11% threshold, the saved flag rates are:

| Scenario | Mean actual QBER | Flag rate |
|---|---:|---:|
| No Eve | 0.000% | 0.00% |
| Eve 25% | 6.113% | 3.00% |
| Eve 50% | 12.520% | 65.00% |
| Eve 75% | 18.614% | 97.00% |
| Eve 100% | 25.104% | 99.50% |
| Noise 5%, no Eve | 2.539% | 0.00% |
| Noise 10%, no Eve | 5.114% | 0.00% |
| Noise 15%, no Eve | 7.517% | 13.00% |

As the decision threshold is lowered, the data show increased flagging in the tested scenarios; noise can also trigger a disturbance flag. Artifacts: [`results/threshold_sensitivity_results.csv`](../results/threshold_sensitivity_results.csv), [`results/graphs/threshold_sensitivity_eve.png`](../results/graphs/threshold_sensitivity_eve.png), and [`results/graphs/threshold_sensitivity_noise.png`](../results/graphs/threshold_sensitivity_noise.png).

### 5.8 Combined threshold evaluation

**Script:** [`experiments/combined_threshold_experiment.py`](../experiments/combined_threshold_experiment.py)
**Method:** 20 Eve/noise combinations formed by five Eve rates (0%, 25%, 50%, 75%, and 100%) and four noise probabilities (0%, 5%, 10%, and 15%). Each combination has 200 trials of 1,000 qubits. The same trial outcomes and seeded sample positions are then evaluated against six thresholds (5%, 7.5%, 10%, 11%, 12.5%, and 15%), producing 120 CSV rows and six threshold-specific heatmaps. Its comparison of **mean actual QBER** with the theoretical combined model yielded a maximum absolute difference of approximately **0.24 percentage points** and an average absolute difference of approximately **0.07 percentage points** over the 20 unique combinations. These deviation figures belong to this experiment only.

Mean actual QBER (%) by Eve rate and noise probability:

| Eve rate \ Noise | 0% | 5% | 10% | 15% |
|---:|---:|---:|---:|---:|
| 0% | 0.000 | 2.457 | 4.952 | 7.442 |
| 25% | 6.283 | 8.458 | 10.690 | 12.689 |
| 50% | 12.571 | 14.448 | 16.226 | 18.077 |
| 75% | 18.899 | 20.439 | 21.990 | 23.377 |
| 100% | 25.017 | 26.338 | 27.261 | 28.731 |

Flag rates (%) at the 11% threshold:

| Eve rate \ Noise | 0% | 5% | 10% | 15% |
|---:|---:|---:|---:|---:|
| 0% | 0.0 | 0.0 | 0.0 | 9.5 |
| 25% | 3.0 | 18.0 | 44.5 | 67.5 |
| 50% | 61.0 | 84.0 | 95.0 | 96.5 |
| 75% | 98.5 | 99.5 | 100.0 | 99.5 |
| 100% | 100.0 | 100.0 | 100.0 | 100.0 |

The flag rates are based on the 200 trials at each Eve/noise combination and threshold; they are empirical, not guarantees. Artifacts: [`results/combined_threshold_results.csv`](../results/combined_threshold_results.csv) and the six graphs [`combined_threshold_5_0.png`](../results/graphs/combined_threshold_5_0.png), [`combined_threshold_7_5.png`](../results/graphs/combined_threshold_7_5.png), [`combined_threshold_10_0.png`](../results/graphs/combined_threshold_10_0.png), [`combined_threshold_11_0.png`](../results/graphs/combined_threshold_11_0.png), [`combined_threshold_12_5.png`](../results/graphs/combined_threshold_12_5.png), and [`combined_threshold_15_0.png`](../results/graphs/combined_threshold_15_0.png).

## 6. Automated tests

In the project's `bb84-qkd` Conda environment (Python 3.12.16, Qiskit 2.6.3, Qiskit Aer 0.18.4, and pytest 9.2.0), the complete suite passed: **91 passed in 6.70 seconds**. The tests cover bit and basis generation, state preparation, measurement, basis sifting and validation, intercept-resend behavior, QBER validation, sample selection and threshold decisions, separation of disclosed sample bits from the remaining key, end-to-end workflows, and fixed-seed reproducibility.

This is software test evidence, not formal security verification, a proof of the BB84 protocol, or evidence of behavior on quantum hardware.

## 7. Installation and execution

The documented Conda setup creates the `bb84-qkd` environment with Python 3.12. The [`requirements.txt`](../requirements.txt) file pins the Python package dependencies; it does not specify the Python interpreter version.

```powershell
conda create -n bb84-qkd python=3.12 -y
conda activate bb84-qkd
python -m pip install -r requirements.txt
```

From the project root, run the eight primary experiments as modules:

```powershell
python -m experiments.interception_experiment
python -m experiments.repeated_trials
python -m experiments.channel_noise_experiment
python -m experiments.combined_attack_noise_experiment
python -m experiments.detector_evaluation
python -m experiments.sample_size_experiment
python -m experiments.threshold_sensitivity_experiment
python -m experiments.combined_threshold_experiment
```

Most multi-trial scripts write their CSV files and plots under `results/`. The interception experiment module prints its results; the checked-in interception CSV and graph are written by the legacy `experiments/plot_results.py` utility using hard-coded values. That utility performs file-writing operations when imported and is not one of the eight primary experiment commands.

Run the test suite with:

```powershell
python -m pytest -q
```

## 8. Reproducibility and interpretation

Experiment scripts define fixed base seeds and derive per-trial seeds from scenario indices, trial indices, or both. The core functions accept seeds for NumPy random generators and for Qiskit Aer simulation. This supports repeatable runs with a consistent software stack and execution path. Reproducibility should not be interpreted as statistical independence across thresholds where the implementation deliberately reuses each trial and its sample for threshold comparisons.

The checked-in CSVs are snapshots of a particular set of runs. Their finite samples can differ from analytic expectations. Standard deviation is reported in the repeated-interception and channel-noise summaries, while other experiments report means, pooled rates, flags, or threshold matrices according to their scripts. The reported detector detection and flag rates are conditional on the specified trial counts, channel settings, sample fraction, and threshold.

## 9. Limitations and future work

The implementation is an educational simulator and has the following limits:

- It has no physical quantum hardware or real quantum communication channel.
- State preparation and measurement are idealized; comprehensive device imperfections are not modeled.
- The channel model covers only the specified depolarizing Pauli distribution, not general loss or noise behavior.
- Eve is modeled as partial/full random-basis intercept-resend; other attacks are not evaluated.
- There is no full finite-key security analysis or formal security proof.
- Authenticated classical communication, full error correction/information reconciliation, and privacy amplification are not implemented.
- A sample QBER is a finite estimate and can differ from actual sifted-key QBER.
- The 11% threshold is an illustrative experimental parameter, not a universal security cutoff.

Future work could investigate finite-key confidence bounds, authenticated classical communication, error correction, privacy amplification, realistic loss and detector models, a broader range of adversarial strategies, and carefully scoped hardware experiments. Such extensions would require their own validation and security analysis.

## 10. Conclusion

The project implements an end-to-end educational BB84 simulation and supplies unit, integration, and experiment evidence for basis sifting, intercept-resend disturbance, Pauli channel noise, QBER estimation, and threshold-based sample flags. The saved experiments show measured disturbance increasing overall with Eve interception and channel noise under the configurations tested. The combined-threshold actual-QBER comparison is close to its stated theoretical model for the checked-in scenarios, but this agreement is limited to those simulations. Neither the detector nor the experimental results establish that a key is secure or that a disturbance was caused specifically by Eve.

## 11. Evidence and verification notes

- The source, experiment scripts, tests, README, requirements, and all eight CSV result files were inspected for this report. The repository's saved graph files were checked for presence and are linked above.
- The result CSV row counts are: interception 5; repeated interception 5; channel noise 5; combined attack/noise 25; detector evaluation 5; sample-size sensitivity 25; threshold sensitivity 48; and combined threshold 120.
- Recalculation from `combined_threshold_results.csv`, using one actual-QBER value per each of the 20 unique Eve/noise combinations and the combined theoretical model in the experiment, gives a maximum absolute difference of 0.239 percentage points and an average of 0.07105 percentage points. Rounded to two decimal places, these are approximately 0.24 and 0.07 percentage points.
- In the project's `bb84-qkd` Conda environment, the complete test suite passed: 91 passed in 6.70 seconds, using Python 3.12.16, Qiskit 2.6.3, Qiskit Aer 0.18.4, and pytest 9.2.0.
- No formal security verification, hardware experiment, or broader performance guarantee was found in the inspected project evidence.
