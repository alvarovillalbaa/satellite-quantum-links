"""Project the CC BY 4.0 Zenodo simulation archive onto the pass grid, in memory."""

import json
import sys
from pathlib import Path

from links import buffer_seconds, read_fig5a, yield_bits

SHA = "6f287876626049693e106bd707d3847a37284a6e9125b9ea2f5dd85705b222bd"
SOURCE = Path(__file__).with_name("fig5a.json")


def project(data):
    archive = read_fig5a(data, sha256=SHA)
    rows = []
    for gb, csv in archive["csv_by_gb"].items():
        if len(csv) != 41:
            raise ValueError("unexpected pass count")
        for raw in csv[1:]:
            r = dict(zip(csv[0], map(float, raw), strict=True))
            if (r["dt"] * 2 != buffer_seconds(int(gb)) or r["QBERI"] != 0.005
                    or r["fs"] != 5e8 or r["SKL"] < 0 or not r["SKL"].is_integer()):
                raise ValueError("unexpected pass parameters")
            rows.append([int(gb), r["maxElev"], r["SysLoss"], int(r["SKL"])])
    return {"source": "J. S. Sidhu, SatQKD_sim_data v1.1.0, Fig 5a, CC BY 4.0",
            "url": "https://zenodo.org/records/8101679", "archive_sha256": SHA,
            "columns": ["decimal_GB", "max_elevation_deg", "system_loss_dB", "SKL_bits"],
            "rows": rows}


def compare():
    data = json.loads(SOURCE.read_bytes())
    if data["archive_sha256"] != SHA or len(data["rows"]) != 120:
        raise ValueError("wrong archive projection")
    deltas = []
    for gb, elevation, loss, skl in data["rows"]:
        proxy = yield_bits(buffer_seconds(gb), loss, 0.005)
        deltas.append((proxy, skl))
    return {"n": len(deltas), "mean_absolute_difference_bits":
            sum(abs(x - y) for x, y in deltas) / len(deltas),
            "positive_proxy_zero_source": sum(x > 0 and y == 0 for x, y in deltas),
            "zero_proxy_positive_source": sum(x == 0 and y > 0 for x, y in deltas),
            "source_positive": sum(y > 0 for x, y in deltas),
            "archive_sha256": SHA}


if __name__ == "__main__":
    print(json.dumps(project(sys.stdin.buffer.read(512001)), separators=(",", ":")))
