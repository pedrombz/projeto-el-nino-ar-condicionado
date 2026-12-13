"""Extração dos dados meteorológicos do INMET (Estação A305 - Fortaleza)
e fontes climáticas complementares oficiais (NASA POWER e Open-Meteo ERA5).
"""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
import requests

from .config import (
    DEFAULT_HEADERS,
    END_YEAR,
    EXTERNAL_DIR,
    FORTALEZA_LAT,
    FORTALEZA_LON,
    RAW_DIR,
    START_YEAR,
)

INMET_ZIP_TEMPLATE = "https://portal.inmet.gov.br/uploads/dadoshistoricos/{year}.zip"
INMET_STATIONS_AUTO_URL = "https://apitempo.inmet.gov.br/estacoes/T"
INMET_STATIONS_CONV_URL = "https://apitempo.inmet.gov.br/estacoes/M"
NASA_POWER_DAILY_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


class HTTPRangeFile(io.RawIOBase):
    """Arquivo somente leitura que lê trechos de um ZIP remoto via HTTP Range (206)."""

    def __init__(self, url: str, session: requests.Session | None = None):
        self.url = url
        self.session = session or requests.Session()
        head = self.session.head(url, headers=DEFAULT_HEADERS, timeout=30, allow_redirects=True)
        head.raise_for_status()
        if "Content-Length" not in head.headers:
            raise ValueError(f"Servidor não informou Content-Length para {url}")
        self.size = int(head.headers["Content-Length"])
        self.pos = 0

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        else:
            raise ValueError(f"whence inválido: {whence}")
        return self.pos

    def tell(self) -> int:
        return self.pos

    def read(self, n: int = -1) -> bytes:
        if self.pos >= self.size:
            return b""
        end = self.size - 1 if n < 0 else min(self.pos + n - 1, self.size - 1)
        resp = self.session.get(
            self.url,
            headers={**DEFAULT_HEADERS, "Range": f"bytes={self.pos}-{end}"},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.content
        self.pos += len(data)
        return data


def extract_inmet_a305(
    start_year: int = START_YEAR,
    end_year: int = END_YEAR,
    output_dir: Path | None = None,
) -> dict:
    """Extrai os CSVs horários da estação automática INMET A305 (Fortaleza)
    diretamente dos ZIPs anuais oficiais via HTTP Range, sem baixar o país inteiro.
    """
    out_dir = output_dir or (RAW_DIR / "inmet")
    out_dir.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    yearly_status = []

    for year in range(start_year, end_year + 1):
        url = INMET_ZIP_TEMPLATE.format(year=year)
        entry_info = {"year": year, "url": url, "status": "unavailable", "files": []}
        try:
            with zipfile.ZipFile(HTTPRangeFile(url, session)) as zf:
                matches = [
                    name
                    for name in zf.namelist()
                    if "A305" in name.upper() or "FORTALEZA" in name.upper()
                ]
                ce_matches = [name for name in zf.namelist() if "_CE_" in name.upper()]
                entry_info["ce_stations_count"] = len(ce_matches)
                if not matches:
                    entry_info["status"] = "station_absent_in_zip"
                    entry_info["ce_stations_sample"] = sorted(
                        Path(m).name for m in ce_matches
                    )
                else:
                    entry_info["status"] = "downloaded"
                    for member in matches:
                        target_name = Path(member).name
                        target_path = out_dir / target_name
                        with zf.open(member) as src, open(target_path, "wb") as dst:
                            dst.write(src.read())
                        entry_info["files"].append(
                            {
                                "zip_member": member,
                                "local_file": str(target_path.relative_to(RAW_DIR.parent.parent)),
                                "size_bytes": target_path.stat().st_size,
                            }
                        )
        except Exception as exc:
            entry_info["status"] = "error"
            entry_info["error"] = str(exc)

        yearly_status.append(entry_info)

    # Salva catálogo atual de estações do Ceará da API do INMET para rastreabilidade
    stations_summary = {}
    for label, url in [("automaticas", INMET_STATIONS_AUTO_URL), ("convencionais", INMET_STATIONS_CONV_URL)]:
        try:
            r = session.get(url, headers=DEFAULT_HEADERS, timeout=30)
            r.raise_for_status()
            ce_rows = [row for row in r.json() if str(row.get("SG_ESTADO", "")).upper() == "CE"]
            (out_dir / f"estacoes_ce_{label}.json").write_text(
                json.dumps(ce_rows, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            stations_summary[label] = len(ce_rows)
        except Exception as exc:
            stations_summary[label] = f"error: {exc}"

    metadata = {
        "source": "INMET - Instituto Nacional de Meteorologia (Dados Históricos Anuais)",
        "station_target": "A305 - FORTALEZA (CE)",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "ce_stations_catalog": stations_summary,
        "years": yearly_status,
    }
    (out_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


def extract_complementary_climate(
    lat: float = FORTALEZA_LAT,
    lon: float = FORTALEZA_LON,
    start_date: str = "2015-01-01",
    end_date: str = "2026-11-30",
    output_dir: Path | None = None,
) -> dict:
    """Extrai séries meteorológicas diárias complementares para Fortaleza:
    1) NASA POWER (reanalise MERRA-2/CERES, agência oficial NASA)
    2) Open-Meteo Archive (reanalise ECMWF ERA5)
    Utilizadas exclusivamente como séries complementares documentadas para
    auditoria de lacunas e cobertura de 2026 (quando A305 deixou de constar no ZIP).
    """
    out_dir = output_dir or (EXTERNAL_DIR / "clima_complementar")
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {"lat": lat, "lon": lon, "start_date": start_date, "end_date": end_date}

    # 1. NASA POWER
    nasa_params = {
        "parameters": "T2M,T2M_MAX,T2M_MIN,RH2M,PRECTOTCORR",
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start_date.replace("-", ""),
        "end": end_date.replace("-", ""),
        "format": "JSON",
    }
    try:
        r_nasa = requests.get(NASA_POWER_DAILY_URL, params=nasa_params, headers=DEFAULT_HEADERS, timeout=60)
        r_nasa.raise_for_status()
        nasa_file = out_dir / "nasa_power_fortaleza_daily_2015_2026.json"
        nasa_file.write_text(r_nasa.text, encoding="utf-8")
        payload = r_nasa.json()
        t2m = payload.get("properties", {}).get("parameter", {}).get("T2M", {})
        valid_days = [k for k, v in t2m.items() if v is not None and v > -900]
        results["nasa_power"] = {
            "status": "downloaded",
            "url": r_nasa.url,
            "valid_days": len(valid_days),
            "first_valid_day": min(valid_days) if valid_days else None,
            "last_valid_day": max(valid_days) if valid_days else None,
            "local_file": str(nasa_file.relative_to(EXTERNAL_DIR.parent.parent)),
        }
    except Exception as exc:
        results["nasa_power"] = {"status": "error", "error": str(exc)}

    # 2. Open-Meteo ERA5 Archive
    om_params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "daily": ",".join(
            [
                "temperature_2m_mean",
                "temperature_2m_max",
                "temperature_2m_min",
                "relative_humidity_2m_mean",
                "precipitation_sum",
            ]
        ),
        "timezone": "America/Fortaleza",
    }
    try:
        r_om = requests.get(OPEN_METEO_ARCHIVE_URL, params=om_params, headers=DEFAULT_HEADERS, timeout=60)
        r_om.raise_for_status()
        om_file = out_dir / "open_meteo_era5_fortaleza_daily_2015_2026.json"
        om_file.write_text(r_om.text, encoding="utf-8")
        payload = r_om.json()
        times = payload.get("daily", {}).get("time", [])
        temps = payload.get("daily", {}).get("temperature_2m_mean", [])
        valid_pairs = [t for t, v in zip(times, temps) if v is not None]
        results["open_meteo_era5"] = {
            "status": "downloaded",
            "url": r_om.url,
            "valid_days": len(valid_pairs),
            "first_valid_day": valid_pairs[0] if valid_pairs else None,
            "last_valid_day": valid_pairs[-1] if valid_pairs else None,
            "local_file": str(om_file.relative_to(EXTERNAL_DIR.parent.parent)),
        }
    except Exception as exc:
        results["open_meteo_era5"] = {"status": "error", "error": str(exc)}

    results["downloaded_at_utc"] = datetime.now(timezone.utc).isoformat()
    (out_dir / "metadata.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return results


if __name__ == "__main__":
    print("=== Extraindo INMET A305 ===")
    m_inmet = extract_inmet_a305()
    print(json.dumps(m_inmet, indent=2, ensure_ascii=False))
    print("\n=== Extraindo Clima Complementar (NASA POWER + ERA5) ===")
    m_comp = extract_complementary_climate()
    print(json.dumps(m_comp, indent=2, ensure_ascii=False))
