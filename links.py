"""QC-01. Synthetic BB84 contact yield, in bits. No security claim."""

import csv
import hashlib
import io
from itertools import combinations, product
import math
import zipfile


SOURCE_HZ = 500_000_000
FIG5_MD5 = "840ea08bf010513ead020cfc4adb8331"


def _quantity(x):
    if type(x) not in (int, float) or not math.isfinite(x) or x < 0:
        raise ValueError("expected a finite nonnegative quantity")
    return x


def buffer_seconds(gb):
    """Four stored random bits per emitted pulse, decimal gigabytes."""
    return _quantity(gb) * 8e9 / (4 * SOURCE_HZ)


def _entropy(q):
    if q <= 0:
        return 0.0
    if q >= 0.5:
        return 1.0
    return -q * math.log2(q) - (1 - q) * math.log2(1 - q)


def yield_bits(duration_s, loss_db, error):
    """Count a contiguous data block after removing pilot time exactly once."""
    return _estimate(duration_s, loss_db, error, finite=True)


def _estimate(duration_s, loss_db, error, *, finite):
    if _quantity(error) > 1:
        raise ValueError("error must be a probability")
    pulses = math.floor(_quantity(duration_s) * SOURCE_HZ)
    signal = 10 ** (-_quantity(loss_db) / 10)
    accidental = (1 - signal) * 1e-7
    clicks = signal + accidental
    sifted = math.floor(pulses * clicks * 0.5)
    tested = sifted // 5
    if not tested:
        return 0
    qber = (signal * error + 0.5 * accidental) / clicks
    margin = math.sqrt(math.log(1e9) / (2 * tested)) if finite else 0
    fraction = 1 - _entropy(qber + margin) - 1.16 * _entropy(qber)
    return max(0, math.floor((sifted - tested) * fraction))


def run(seed):
    """Fixed grid. Seed accepted for the common experiment interface."""
    rows = []
    eligible = []
    grid = product((4, 8, 16), (28, 31, 34, 37, 40), (0.005, .02, .04, .06, .08, .09, .095))
    for total, (gb, loss, error) in enumerate(grid, 1):
        seconds = buffer_seconds(gb)
        bits = yield_bits(seconds, loss, error)
        row = dict(buffer_gb=gb, duration_s=seconds, loss_db=loss,
                   intrinsic_error=error, yield_bits=bits, bits_per_second=bits / seconds,
                   zero_margin_bits=_estimate(seconds, loss, error, finite=False))
        if error == 0.005 and loss in (28, 34, 40):
            rows.append(row)
        if bits > 0:
            eligible.append(row)
    reversals = 0
    witness = None
    for a, b in combinations(eligible, 2):
        baseline = a["zero_margin_bits"] - b["zero_margin_bits"]
        finite = a["yield_bits"] - b["yield_bits"]
        if baseline * finite < 0:
            reversals += 1
            if witness is None:
                witness = [a, b]
    return dict(model="ideal-photon-proxy-v1", source_hz=SOURCE_HZ,
                rows=rows, positive_rows=len(eligible), grid_size=total,
                positive_pairs=math.comb(len(eligible), 2), strict_reversals=reversals,
                first_reversal=witness)


def read_fig5a(raw, *, sha256=None):
    """Check Zenodo 8101679 identity and return raw CSV cells without extraction.

    The published MD5 is an archive consistency check. Supply a separately
    pinned SHA-256 for replay. Units must be established before numeric use.
    """
    if type(raw) is not bytes or len(raw) > 512_000:
        raise ValueError("expected a bounded archive in bytes")
    digest = hashlib.sha256(raw).hexdigest()
    if sha256 is not None and digest != sha256:
        raise ValueError("archive SHA-256 mismatch")
    if hashlib.md5(raw, usedforsecurity=False).hexdigest() != FIG5_MD5:
        raise ValueError("archive differs from published MD5")
    tables = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for gb in (4, 8, 16):
            name = f"satqkd_sim_data/Fig5/Fig5a/Fig5a_LeftAxis_{gb}GB.csv"
            files = [f for f in archive.infolist() if f.filename == name]
            if len(files) != 1 or not 0 < files[0].file_size <= 32_768:
                raise ValueError(f"invalid or ambiguous member {name}")
            body = archive.read(files[0]).decode("utf-8-sig")
            rows = list(csv.reader(io.StringIO(body), strict=True))
            if len(rows) < 2:
                raise ValueError("missing figure data")
            tables[str(gb)] = rows
    return {"zenodo_record": "8101679", "sha256": digest, "csv_by_gb": tables}
