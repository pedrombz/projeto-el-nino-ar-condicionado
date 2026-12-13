"""Extração de séries macroeconômicas de controle via API OData4 do IPEADATA:
- Câmbio comercial USD/BRL (média mensal de venda - BM12_ERV12 / BM12_ERC12)
- Taxa Selic mensal (% a.m. - BM12_TJOVER12)
Utilizadas como variáveis de controle de custos/oferta e crédito na análise de preços e demanda.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import requests

from .config import DEFAULT_HEADERS, EXTERNAL_DIR

IPEADATA_BASE = "http://www.ipeadata.gov.br/api/odata4"

SERIES = {
    "usd_brl_venda_media": {
        "code": "BM12_ERV12",
        "description": "Taxa de câmbio comercial para venda: real (R$) / dólar americano (US$) - média mensal",
    },
    "selic_mensal": {
        "code": "BM12_TJOVER12",
        "description": "Taxa de juros - Over / Selic - (% a.m.)",
    },
}


def extract_ipeadata_macro(output_dir: Path | None = None) -> dict:
    """Baixa séries macroeconômicas mensais do IPEADATA (2015-01 em diante)."""
    out_dir = output_dir or (EXTERNAL_DIR / "ipeadata_macro")
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = {
        "source": "IPEADATA - API OData4",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "series": {},
    }

    for key, cfg in SERIES.items():
        code = cfg["code"]
        url = (
            f"{IPEADATA_BASE}/ValoresSerie(SERCODIGO='{code}')"
            f"?$filter=VALDATA ge 2015-01-01T00:00:00Z"
        )
        try:
            resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=45)
            resp.raise_for_status()
            payload = resp.json()
            vals = payload.get("value", [])
            raw_file = out_dir / f"{key}_{code}.json"
            raw_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            valid_vals = [v for v in vals if v.get("VALVALOR") is not None]
            summary["series"][key] = {
                "code": code,
                "description": cfg["description"],
                "status": "downloaded",
                "url": url,
                "records": len(valid_vals),
                "first_date": valid_vals[0]["VALDATA"][:10] if valid_vals else None,
                "last_date": valid_vals[-1]["VALDATA"][:10] if valid_vals else None,
                "raw_file": str(raw_file.relative_to(EXTERNAL_DIR.parent.parent)),
            }
        except Exception as exc:
            summary["series"][key] = {
                "code": code,
                "description": cfg["description"],
                "status": "error",
                "error": str(exc),
            }

    (out_dir / "metadata.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(extract_ipeadata_macro(), indent=2, ensure_ascii=False))
