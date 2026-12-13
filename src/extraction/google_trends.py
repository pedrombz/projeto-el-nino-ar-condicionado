"""Extração de séries mensais do Google Trends para termos de ar-condicionado.

Observação metodológica:
- O Google Trends no Brasil disponibiliza séries temporais até o nível estadual (BR-CE),
  não oferecendo filtro de município/DMA para Fortaleza.
- Os valores representam índice relativo de interesse de pesquisa (escala 0-100),
  não volume efetivo de vendas.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import requests

from .config import DEFAULT_HEADERS, RAW_DIR

TRENDS_HOME = "https://trends.google.com/trends/?geo=BR"
TRENDS_EXPLORE = "https://trends.google.com/trends/api/explore"
TRENDS_MULTILINE = "https://trends.google.com/trends/api/widgetdata/multiline"

TIMEFRAME = "2015-01-01 2026-12-01"

INDIVIDUAL_TERMS = {
    "ar_condicionado": "ar condicionado",
    "comprar_ar_condicionado": "comprar ar condicionado",
    "ar_condicionado_inverter": "ar condicionado inverter",
    "ar_condicionado_convencional": "ar condicionado convencional",
    "ar_condicionado_9000_btus": "ar condicionado 9000",
    "ar_condicionado_12000_btus": "ar condicionado 12000",
    "ar_condicionado_18000_btus": "ar condicionado 18000",
    "instalacao_ar_condicionado": "instalação ar condicionado",
}

COMPARATIVE_BUNDLES = {
    "comparativo_btus": [
        "ar condicionado 9000",
        "ar condicionado 12000",
        "ar condicionado 18000",
    ],
    "comparativo_tecnologia": [
        "ar condicionado inverter",
        "ar condicionado convencional",
    ],
}


def _strip_google_prefix(text: str) -> dict:
    _, body = text.split("\n", 1)
    return json.loads(body)


def _fetch_multiline(
    session: requests.Session,
    keywords: list[str],
    geo: str,
    timeframe: str = TIMEFRAME,
    max_retries: int = 3,
) -> tuple[pd.DataFrame, dict]:
    req_obj = {
        "comparisonItem": [
            {"keyword": kw, "geo": geo, "time": timeframe} for kw in keywords
        ],
        "category": 0,
        "property": "",
    }
    for attempt in range(1, max_retries + 1):
        rexp = session.get(
            TRENDS_EXPLORE,
            params={"hl": "pt-BR", "tz": "180", "req": json.dumps(req_obj)},
            headers=DEFAULT_HEADERS,
            timeout=30,
        )
        if rexp.status_code == 429:
            time.sleep(5 * attempt)
            continue
        rexp.raise_for_status()
        payload = _strip_google_prefix(rexp.text)
        ts_widget = next(
            (w for w in payload.get("widgets", []) if w.get("id") == "TIMESERIES"),
            None,
        )
        if ts_widget is None:
            raise RuntimeError(f"Widget TIMESERIES ausente para {keywords} ({geo})")

        rmul = session.get(
            TRENDS_MULTILINE,
            params={
                "hl": "pt-BR",
                "tz": "180",
                "req": json.dumps(ts_widget["request"]),
                "token": ts_widget["token"],
            },
            headers=DEFAULT_HEADERS,
            timeout=30,
        )
        if rmul.status_code == 429:
            time.sleep(5 * attempt)
            continue
        rmul.raise_for_status()
        raw_ts = _strip_google_prefix(rmul.text)
        timeline = raw_ts.get("default", {}).get("timelineData", [])

        rows = []
        for pt in timeline:
            ts = int(pt["time"])
            dt = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-01")
            row = {
                "data": dt,
                "is_partial": bool(pt.get("isPartial", False)),
            }
            for idx, kw in enumerate(keywords):
                row[kw] = pt["value"][idx] if idx < len(pt["value"]) else None
            rows.append(row)
        return pd.DataFrame(rows), raw_ts

    raise RuntimeError(f"Falha após {max_retries} tentativas (HTTP 429) para {keywords} ({geo})")


def extract_google_trends(output_dir: Path | None = None) -> dict:
    """Baixa séries individuais e comparativas do Google Trends para BR-CE e BR."""
    out_dir = output_dir or (RAW_DIR / "google_trends")
    out_dir.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.get(TRENDS_HOME, headers=DEFAULT_HEADERS, timeout=20)

    metadata = {
        "source": "Google Trends (API pública de widgets web)",
        "timeframe_requested": TIMEFRAME,
        "granularity_note": (
            "No Brasil, o Google Trends oferece filtro temporal até o nível estadual (BR-CE), "
            "sem suporte a série histórica municipal para Fortaleza."
        ),
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "individual_series": {},
        "comparative_bundles": {},
    }

    # 1. Séries individuais em BR-CE e BR (principal)
    for geo in ["BR-CE", "BR"]:
        geo_tag = geo.lower().replace("-", "_")
        terms_to_fetch = (
            INDIVIDUAL_TERMS
            if geo == "BR-CE"
            else {"ar_condicionado": INDIVIDUAL_TERMS["ar_condicionado"]}
        )
        for slug, kw in terms_to_fetch.items():
            key = f"{slug}_{geo_tag}"
            try:
                df, _ = _fetch_multiline(session, [kw], geo=geo)
                csv_path = out_dir / f"trends_{key}.csv"
                df.to_csv(csv_path, index=False)
                metadata["individual_series"][key] = {
                    "keyword": kw,
                    "geo": geo,
                    "status": "downloaded",
                    "rows": int(len(df)),
                    "first_date": df["data"].iloc[0] if len(df) else None,
                    "last_date": df["data"].iloc[-1] if len(df) else None,
                    "non_zero_months": int((df[kw] > 0).sum()) if len(df) else 0,
                    "local_file": str(csv_path.relative_to(RAW_DIR.parent.parent)),
                }
            except Exception as exc:
                metadata["individual_series"][key] = {
                    "keyword": kw,
                    "geo": geo,
                    "status": "error",
                    "error": str(exc),
                }
            time.sleep(2.5)

    # 2. Bundles comparativos na mesma escala (BR-CE)
    for bundle_name, kw_list in COMPARATIVE_BUNDLES.items():
        try:
            df, _ = _fetch_multiline(session, kw_list, geo="BR-CE")
            csv_path = out_dir / f"trends_{bundle_name}_br_ce.csv"
            df.to_csv(csv_path, index=False)
            metadata["comparative_bundles"][bundle_name] = {
                "keywords": kw_list,
                "geo": "BR-CE",
                "status": "downloaded",
                "rows": int(len(df)),
                "first_date": df["data"].iloc[0] if len(df) else None,
                "last_date": df["data"].iloc[-1] if len(df) else None,
                "local_file": str(csv_path.relative_to(RAW_DIR.parent.parent)),
            }
        except Exception as exc:
            metadata["comparative_bundles"][bundle_name] = {
                "keywords": kw_list,
                "geo": "BR-CE",
                "status": "error",
                "error": str(exc),
            }
        time.sleep(2.5)

    (out_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


if __name__ == "__main__":
    print(json.dumps(extract_google_trends(), indent=2, ensure_ascii=False))
