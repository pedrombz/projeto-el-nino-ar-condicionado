"""Extração de séries oficiais do IBGE via API SIDRA (v3 Agregados):
- PMC (Tabela 8883): Receita nominal e Volume de vendas (Móveis e eletrodomésticos; Eletrodomésticos) - CE e BR
- IPCA (Tabelas 1419 e 7060): Índice geral, Artigos de residência, Eletrodomésticos e equipamentos,
  Ar-condicionado (subitem 3201002) e Ventilador (subitem 3201013) - RM Fortaleza (N7[2301]) e Brasil (N1[1])
- PNAD Contínua Trimestral (Tabela 5436): Rendimento médio mensal real habitual - Fortaleza (N6[2304400]),
  RM Fortaleza (N7[2301]), Ceará (N3[23]) e Brasil (N1[1])
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import requests

from .config import DEFAULT_HEADERS, RAW_DIR

SIDRA_BASE = "https://servicodados.ibge.gov.br/api/v3/agregados"


def _fetch_json(url: str, timeout: int = 60) -> dict | list:
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def _months_range(start_ym: int, end_ym: int) -> str:
    """Gera string de períodos mensais YYYYMM|YYYYMM... para a API SIDRA."""
    periods = []
    y, m = divmod(start_ym, 100)
    end_y, end_m = divmod(end_ym, 100)
    while (y, m) <= (end_y, end_m):
        periods.append(f"{y}{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return "|".join(periods)


def _quarters_range(start_yq: int, end_yq: int) -> str:
    """Gera string de períodos trimestrais YYYYQQ|... para a API SIDRA."""
    periods = []
    y, q = divmod(start_yq, 100)
    end_y, end_q = divmod(end_yq, 100)
    while (y, q) <= (end_y, end_q):
        periods.append(f"{y}{q:02d}")
        q += 1
        if q > 4:
            q = 1
            y += 1
    return "|".join(periods)


def extract_ibge_pmc(output_dir: Path | None = None) -> dict:
    """Baixa PMC Tabela 8883 (2015-01 até o último mês disponível) para CE e Brasil."""
    out_dir = output_dir or (RAW_DIR / "ibge_pmc")
    out_dir.mkdir(parents=True, exist_ok=True)

    meta_8883 = _fetch_json(f"{SIDRA_BASE}/8883/metadados")
    fim_pmc = int(meta_8883["periodicidade"]["fim"])
    periodos = _months_range(201501, fim_pmc)

    # Variáveis:
    # 7169: Número-índice (2022=100)
    # 7170: Número-índice com ajuste sazonal (2022=100)
    # 11709: Variação M/M-12 (%)
    # 11711: Variação acumulada em 12 meses (%)
    # Classif 11046: 56735 (Receita nominal), 56736 (Volume de vendas)
    # Classif 85: 2759 (Móveis e eletrodomésticos), 31556 (Eletrodomésticos)
    url = (
        f"{SIDRA_BASE}/8883/periodos/{periodos}/variaveis/7169|7170|11709|11711"
        f"?localidades=N1[all]|N3[23]"
        f"&classificacao=11046[56735,56736]|85[2759,31556]"
    )
    data = _fetch_json(url, timeout=90)
    raw_file = out_dir / f"pmc_8883_ce_br_201501_{fim_pmc}.json"
    raw_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    # Também extrai comércio varejista total (Tabela 8880) para referência estadual/nacional
    meta_8880 = _fetch_json(f"{SIDRA_BASE}/8880/metadados")
    fim_8880 = int(meta_8880["periodicidade"]["fim"])
    url_total = (
        f"{SIDRA_BASE}/8880/periodos/{_months_range(201501, fim_8880)}/variaveis/7169|7170|11709"
        f"?localidades=N1[all]|N3[23]"
        f"&classificacao=11046[56735,56736]"
    )
    data_total = _fetch_json(url_total, timeout=90)
    raw_total = out_dir / f"pmc_8880_varejo_total_ce_br_201501_{fim_8880}.json"
    raw_total.write_text(json.dumps(data_total, ensure_ascii=False), encoding="utf-8")

    metadata = {
        "source": "IBGE - Pesquisa Mensal de Comércio (SIDRA API v3)",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "tables": {
            "8883": {
                "name": meta_8883["nome"],
                "period_start": 201501,
                "period_end": fim_pmc,
                "localidades": ["Brasil (N1[1])", "Ceará (N3[23])"],
                "activities": ["2759: Móveis e eletrodomésticos", "31556: Eletrodomésticos"],
                "url": url,
                "raw_file": str(raw_file.relative_to(RAW_DIR.parent.parent)),
            },
            "8880": {
                "name": meta_8880["nome"],
                "period_start": 201501,
                "period_end": fim_8880,
                "localidades": ["Brasil (N1[1])", "Ceará (N3[23])"],
                "url": url_total,
                "raw_file": str(raw_total.relative_to(RAW_DIR.parent.parent)),
            },
        },
    }
    (out_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


def extract_ibge_ipca(output_dir: Path | None = None) -> dict:
    """Baixa IPCA RM Fortaleza (N7[2301]) e Brasil (N1[1]):
    - Tabela 1419 (POF 2008-2009): 2015-01 a 2019-12
    - Tabela 7060 (POF 2017-2018): 2020-01 até o último mês disponível
    Categorias: 7169 (Geral), 7486 (Artigos de residência),
    7522 (Eletrodomésticos e equipamentos), 12434 (Ar-condicionado), 7530 (Ventilador).
    """
    out_dir = output_dir or (RAW_DIR / "ibge_ipca")
    out_dir.mkdir(parents=True, exist_ok=True)

    cats = "7169,7486,7522,12434,7530"
    vars_ipca = "63|69|2265|66"

    # Tabela 1419 (201501 - 201912)
    per_1419 = _months_range(201501, 201912)
    url_1419 = (
        f"{SIDRA_BASE}/1419/periodos/{per_1419}/variaveis/{vars_ipca}"
        f"?localidades=N1[all]|N7[2301]&classificacao=315[{cats}]"
    )
    data_1419 = _fetch_json(url_1419, timeout=90)
    file_1419 = out_dir / "ipca_1419_rmfortaleza_br_201501_201912.json"
    file_1419.write_text(json.dumps(data_1419, ensure_ascii=False), encoding="utf-8")

    # Tabela 7060 (202001 - último mês disponível)
    meta_7060 = _fetch_json(f"{SIDRA_BASE}/7060/metadados")
    fim_7060 = int(meta_7060["periodicidade"]["fim"])
    per_7060 = _months_range(202001, fim_7060)
    url_7060 = (
        f"{SIDRA_BASE}/7060/periodos/{per_7060}/variaveis/{vars_ipca}"
        f"?localidades=N1[all]|N7[2301]&classificacao=315[{cats}]"
    )
    data_7060 = _fetch_json(url_7060, timeout=90)
    file_7060 = out_dir / f"ipca_7060_rmfortaleza_br_202001_{fim_7060}.json"
    file_7060.write_text(json.dumps(data_7060, ensure_ascii=False), encoding="utf-8")

    # Diagnóstico imediato de preenchimento do subitem 12434 (Ar-condicionado)
    def count_non_missing(payload, cat_id="12434"):
        counts = {}
        for var_block in payload:
            if str(var_block.get("id")) != "63":
                continue
            for res in var_block.get("resultados", []):
                cat_dict = res["classificacoes"][0]["categoria"]
                if cat_id in cat_dict:
                    for s in res["series"]:
                        loc = s["localidade"]["nome"]
                        vals = [v for v in s["serie"].values() if v not in (None, "-", "...", "")]
                        counts[loc] = {"valid_months": len(vals), "total_months": len(s["serie"])}
        return counts

    metadata = {
        "source": "IBGE - IPCA (SIDRA API v3)",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "categories": {
            "7169": "Índice geral",
            "7486": "3.Artigos de residência",
            "7522": "3201.Eletrodomésticos e equipamentos",
            "12434": "3201002.Ar-condicionado",
            "7530": "3201013.Ventilador",
        },
        "tables": {
            "1419": {
                "period": "201501-201912",
                "url": url_1419,
                "raw_file": str(file_1419.relative_to(RAW_DIR.parent.parent)),
                "ar_condicionado_coverage": count_non_missing(data_1419),
            },
            "7060": {
                "period": f"202001-{fim_7060}",
                "url": url_7060,
                "raw_file": str(file_7060.relative_to(RAW_DIR.parent.parent)),
                "ar_condicionado_coverage": count_non_missing(data_7060),
            },
        },
    }
    (out_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


def extract_ibge_pnad_renda(output_dir: Path | None = None) -> dict:
    """Baixa rendimento médio mensal real (PNAD Contínua Trimestral, Tabela 5439)
    para Fortaleza (município), RM Fortaleza, Ceará e Brasil (2015T1 até último trimestre).
    A Tabela 5439 mantém continuidade integral (47 trimestres sem lacuna em 2020-2022).
    """
    out_dir = output_dir or (RAW_DIR / "ibge_pnad")
    out_dir.mkdir(parents=True, exist_ok=True)

    meta = _fetch_json(f"{SIDRA_BASE}/5439/metadados")
    fim_q = int(meta["periodicidade"]["fim"])
    periodos = _quarters_range(201501, fim_q)

    # Variável 5932: Rendimento médio mensal real habitualmente recebido no trabalho principal (R$)
    # Classificação 12029 (Posição na ocupação): 99383 (Total)
    url = (
        f"{SIDRA_BASE}/5439/periodos/{periodos}/variaveis/5932"
        f"?localidades=N1[all]|N3[23]|N7[2301]|N6[2304400]&classificacao=12029[99383]"
    )
    data = _fetch_json(url, timeout=90)
    raw_file = out_dir / f"pnad_5439_renda_real_fortaleza_ce_br_201501_{fim_q}.json"
    raw_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    # Conta trimestres válidos por localidade
    coverage = {}
    for s in data[0]["resultados"][0]["series"]:
        loc_key = f"{s['localidade']['nivel']['id']}_{s['localidade']['id']}_{s['localidade']['nome']}"
        vals = [v for v in s["serie"].values() if v not in (None, "-", "...", "")]
        coverage[loc_key] = {"valid_quarters": len(vals), "total_quarters": len(s["serie"])}

    metadata = {
        "source": "IBGE - PNAD Contínua Trimestral (SIDRA Tabela 5439)",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "period_start": 201501,
        "period_end": fim_q,
        "variable": "5932 - Rendimento médio mensal real habitualmente recebido no trabalho principal (R$)",
        "localidades": ["Brasil (N1[1])", "Ceará (N3[23])", "RM Fortaleza (N7[2301])", "Fortaleza (N6[2304400])"],
        "coverage": coverage,
        "url": url,
        "raw_file": str(raw_file.relative_to(RAW_DIR.parent.parent)),
    }
    (out_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return metadata


if __name__ == "__main__":
    print("=== PMC ===")
    print(json.dumps(extract_ibge_pmc(), indent=2, ensure_ascii=False))
    print("\n=== IPCA ===")
    print(json.dumps(extract_ibge_ipca(), indent=2, ensure_ascii=False))
    print("\n=== PNAD Renda ===")
    print(json.dumps(extract_ibge_pnad_renda(), indent=2, ensure_ascii=False))
