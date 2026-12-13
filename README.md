# QC-01 · Satellite quantum links

[Quantum lab](https://github.com/alvarovillalbaa/quantum) · [Study results](https://github.com/alvarovillalbaa/quantum/blob/main/docs/synthesis/findings.md)

[Scheduling](https://github.com/alvarovillalbaa/quantum-network-optimization) uses these pass yields. [Resource estimation](https://github.com/alvarovillalbaa/quantum-resource-estimation) compares memory settings.

Can a finite sample change which contact would deliver the most key material?
The first experiment compares modeled yields with and without a statistical
margin, using identical loss, time, error, source rate and sampling cost.

Run locally from this directory with Python 3.12.

```sh
python3.12 -B -c 'import links; print(links.run(420067))'
python3.12 -B -m unittest discover -s tests/unit
```

## What the simulator counts

For each trial supply the **remaining data time in seconds** after pilot
overhead, effective block loss in dB and intrinsic polarization error as a
probability. The output of `yield_bits` is an integer count of modeled bits.
Combine a series of slots into one block only as a sensitivity approximation.

- Use the 500 MHz clock and four stored random bits per pulse from
  [Sidhu et al., §III C](https://arxiv.org/pdf/2301.13209#page=6).
  An 8 decimal GB store holds 64 billion bits and supports 32 seconds of
  transmission. The published memory budget describes a decoy source.
  We use this as a fixed equipment constraint on an idealized source.
- Model a single photon per clock tick. For loss L, signal detection
  probability is `s = 10^(-L/10)`. A missed photon gives a random background
  click with joint probability `b = (1-s) × 10^-7`. The resulting error rate
  is `q = (s × error + b/2)/(s+b)`.
- Round pulses and expected sifted counts down. Reserve one fifth of the
  50% basis matches for testing, rounded down to k. With zero tests return
  zero yield. Otherwise let n be the remaining count.
- Set the finite margin to `m = sqrt(ln(10^9)/(2k))`. The zero-margin control
  keeps the same k. With binary entropy h saturated at one for arguments
  at least 0.5, return `max(0, floor(n × (1 − h(q+m) − 1.16 h(q))))`.

The test allocation, reconciliation factor and Hoeffding-style margin are
scenario parameters. This model uses expected counts and a scalar error.
It omits source statistics, decoy estimation, time-varying attenuation within
a block, correlations in parameter estimation, and authentication. The
margin supplies **no composable security guarantee**. See the more stringent
requirements of [finite-key analysis](https://arxiv.org/abs/1103.4130).
The pilot cannot establish real satellite yield.

## First comparison and follow-up

The deterministic grid crosses 4, 8 and 16 GB with 28, 31, 34, 37 and 40 dB
and 0.5%, 2%, 4%, 6%, 8%, 9% and 9.5% intrinsic error. The seed is accepted
for compatibility. The summary retains nine reference rows and counts strict
rank reversals among all pairs with two positive finite yields. Ties count
in the denominator. The first example follows grid order. The grid was
chosen during exploration, so its counts describe this grid only.

For a higher-fidelity comparison use [SatQuMA v2.0.0](https://github.com/cnqo-qcomms/SatQuMA/releases/tag/v2.0.0)
and the [published simulation archive](https://zenodo.org/records/8101679)
by Jasminder S. Sidhu, v1.1.0, CC BY 4.0. `read_fig5a(raw)` accepts the
archive as bytes, checks the published MD5, returns its SHA-256 and reads
only the three left-axis CSV files in memory. [The projection](fig5a.json)
keeps 120 rows of buffer size, maximum elevation, system loss and simulated
secret key length, in the original order. [The extractor](reference.py)
pins the observed SHA-256. With the original zip on stdin it emits the
projection. The original model optimizes decoy parameters and integrates a
changing channel. Its central loss is only a stress input to our proxy.
The [comparison](docs/results/optics-v1/foundation.json) exposes disagreement
with all 16 published zero-yield cases. Use whole published entries for
scheduling. Treat the proxy as a sensitivity study only.
