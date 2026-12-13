"""Extração da série oficial do Oceanic Niño Index (ONI) da NOAA CPC."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import requests

from .config import DEFAULT_HEADERS, RAW_DIR

NOAA_ONI_ASCII_URL = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
NOAA_ONI_PAGE_URL = "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php"


def extract_noaa_oni(output_dir: Path | None = None) -> dict:
    """Baixa a série oficial ONI em texto puro da NOAA/CPC e gera metadados."""
    out_dir = output_dir or (RAW_DIR / "noaa")
    out_dir.mkdir(parents=True, exist_ok=True)

    resp = requests.get(NOAA_ONI_ASCII_URL, headers=DEFAULT_HEADERS, timeout=30)
    resp.raise_for_status()

    raw_file = out_dir / "oni.ascii.txt"
    raw_file.write_text(resp.text, encoding="utf-8")

    lines = [ln.strip() for ln in resp.text.splitlines() if ln.strip()]
    data_lines = lines[1:]  # pula cabeçalho SEAS YR TOTAL ANOM

    records_2015_plus = []
    for ln in data_lines:
        parts = ln.split()
        if len(parts) >= 4 and int(parts[1]) >= 2015:
            records_2015_plus.append(
                {
                    "season": parts[0],
                    "year": int(parts[1]),
                    "total_sst": float(parts[2]),
                    "anom": float(parts[3]),
                }
            )

    metadata = {
        "source": "NOAA Climate Prediction Center (CPC)",
        "url": NOAA_ONI_ASCII_URL,
        "documentation_url": NOAA_ONI_PAGE_URL,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_records_all_years": len(data_lines),
        "records_from_2015": len(records_2015_plus),
        "first_record_from_2015": records_2015_plus[0] if records_2015_plus else None,
        "last_record": records_2015_plus[-1] if records_2015_plus else None,
        "raw_file": str(raw_file.relative_to(RAW_DIR.parent.parent)),
    }
    meta_file = out_dir / "metadata.json"
    meta_file.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    meta = extract_noaa_oni()
    print(json.dumps(meta, indent=2, ensure_ascii=False))
