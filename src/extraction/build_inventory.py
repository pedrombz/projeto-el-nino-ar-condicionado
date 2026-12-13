"""Gera o inventário consolidado e auditável das fontes coletadas na Fase 1."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

from .config import EXTERNAL_DIR, RAW_DIR, RESULTS_DIR


def build_phase1_inventory() -> pd.DataFrame:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Leitura dos metadados reais já gravados pelas extrações
    noaa_meta = json.loads((RAW_DIR / "noaa/metadata.json").read_text(encoding="utf-8"))
    inmet_meta = json.loads((RAW_DIR / "inmet/metadata.json").read_text(encoding="utf-8"))
    comp_meta = json.loads((EXTERNAL_DIR / "clima_complementar/metadata.json").read_text(encoding="utf-8"))
    gsod_meta = json.loads((EXTERNAL_DIR / "clima_complementar/gsod_sbfz/metadata.json").read_text(encoding="utf-8"))
    pmc_meta = json.loads((RAW_DIR / "ibge_pmc/metadata.json").read_text(encoding="utf-8"))
    ipca_meta = json.loads((RAW_DIR / "ibge_ipca/metadata.json").read_text(encoding="utf-8"))
    pnad_meta = json.loads((RAW_DIR / "ibge_pnad/metadata.json").read_text(encoding="utf-8"))
    macro_meta = json.loads((EXTERNAL_DIR / "ipeadata_macro/metadata.json").read_text(encoding="utf-8"))
    trends_meta = json.loads((RAW_DIR / "google_trends/metadata.json").read_text(encoding="utf-8"))

    rows = [
        {
            "Fonte": "INMET (Estação Automática A305)",
            "Variável": "Temperatura (média, máx, mín), umidade relativa, precipitação",
            "Frequência": "Horária (agregável para diária/mensal)",
            "Período disponível": "2015-01 a 2025-01 (98 meses >=90% válidos; falhas severas mai/2024–dez/2025; ausente em 2026)",
            "Granularidade": "Pontual — Fortaleza/CE (A305, -3.8158, -38.5378)",
            "Situação": "Parcialmente disponível",
            "Papel_na_pesquisa": "Série climática oficial primária (observação de superfície em Fortaleza)",
            "URL_principal": "https://portal.inmet.gov.br/uploads/dadoshistoricos/{ano}.zip",
        },
        {
            "Fonte": "NOAA NCEI GSOD (Estação 823980 — SBFZ)",
            "Variável": "Temperatura média, máxima e mínima de superfície (Aeroporto Pinto Martins)",
            "Frequência": "Diária",
            "Período disponível": "2015-01 a 2025-08 (127 meses com >=25 dias; 2026 indisponível HTTP 404)",
            "Granularidade": "Pontual — Fortaleza/CE (Aeroporto SBFZ)",
            "Situação": "Parcialmente disponível",
            "Papel_na_pesquisa": "Estação de superfície complementar para validação cruzada com A305 (r=0,899; RMSE=0,35°C)",
            "URL_principal": "https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{ano}/82398099999.csv",
        },
        {
            "Fonte": "Open-Meteo Archive (ECMWF ERA5)",
            "Variável": "Temperatura 2m (média, máx, mín), umidade relativa média, precipitação diária",
            "Frequência": "Diária",
            "Período disponível": "2015-01-01 a 2026-11-30 (4.352/4.352 dias — 100% contínuo)",
            "Granularidade": "Grade reanálise nas coordenadas da A305 (Fortaleza/CE)",
            "Situação": "Disponível",
            "Papel_na_pesquisa": "Série complementar documentada para imputação calibrada de lacunas da A305 e cobertura de 2026 (r=0,931 vs A305)",
            "URL_principal": comp_meta["open_meteo_era5"]["url"],
        },
        {
            "Fonte": "NASA POWER (MERRA-2 / CERES)",
            "Variável": "T2M, T2M_MAX, T2M_MIN, RH2M, PRECTOTCORR",
            "Frequência": "Diária",
            "Período disponível": "2015-01-01 a 2026-11-30 (4.352/4.352 dias — 100% contínuo)",
            "Granularidade": "Grade reanálise nas coordenadas da A305 (Fortaleza/CE)",
            "Situação": "Disponível",
            "Papel_na_pesquisa": "Série complementar oficial NASA para validação cruzada de precipitação (r=0,970) e umidade (r=0,955)",
            "URL_principal": comp_meta["nasa_power"]["url"],
        },
        {
            "Fonte": "NOAA CPC — Oceanic Niño Index (ONI)",
            "Variável": "Anomalia trimestral móvel de TSM na região Niño 3.4 e classificação oficial ENSO",
            "Frequência": "Mensal (médias trimestrais móveis sobrepostas DJF..NDJ)",
            "Período disponível": f"1950-01 a 2026-10 (SON 2026); recorte 2015-01 a 2026-10 ({noaa_meta['records_from_2015']} meses)",
            "Granularidade": "Global (Pacífico Equatorial — Niño 3.4)",
            "Situação": "Disponível",
            "Papel_na_pesquisa": "Variável explicativa oficial do fenômeno ENSO (El Niño, La Niña, Neutro)",
            "URL_principal": noaa_meta["url"],
        },
        {
            "Fonte": "IBGE — PMC (SIDRA Tabelas 8883 e 8880)",
            "Variável": "Índice de volume de vendas e receita nominal (2022=100, bruto e dessazonalizado) — Eletrodomésticos, Móveis e eletrodomésticos, Varejo total",
            "Frequência": "Mensal",
            "Período disponível": f"2015-01 a {str(pmc_meta['tables']['8883']['period_end'])[:4]}-{str(pmc_meta['tables']['8883']['period_end'])[4:]} (142 meses)",
            "Granularidade": "Estadual (Ceará — N3[23]) e Nacional (Brasil — N1[1])",
            "Situação": "Disponível",
            "Papel_na_pesquisa": "Proxy oficial estadual de demanda/receita de eletrodomésticos (não atribuível exclusivamente a Fortaleza nem isolado em ar-condicionado)",
            "URL_principal": "https://servicodados.ibge.gov.br/api/v3/agregados/8883/metadados",
        },
        {
            "Fonte": "IBGE — IPCA Geral e Eletrodomésticos (SIDRA 1419 e 7060)",
            "Variável": "Variação mensal, acumulada no ano, 12 meses e peso: Índice geral, Artigos de residência, Eletrodomésticos e equipamentos, Ventilador",
            "Frequência": "Mensal",
            "Período disponível": "2015-01 a 2026-11 (143 meses contínuos)",
            "Granularidade": "Região Metropolitana de Fortaleza (N7[2301]) e Brasil (N1[1])",
            "Situação": "Disponível",
            "Papel_na_pesquisa": "Inflação geral local (RM Fortaleza) e benchmark de eletrodomésticos e bens substitutos (ventilador)",
            "URL_principal": "https://servicodados.ibge.gov.br/api/v3/agregados/7060/metadados",
        },
        {
            "Fonte": "IBGE — IPCA Subitem Ar-condicionado (3201002; SIDRA 1419 e 7060)",
            "Variável": "Variação mensal, acumulada no ano, 12 meses e peso do subitem 3201002.Ar-condicionado",
            "Frequência": "Mensal",
            "Período disponível": "RM Fortaleza: 2020-01 a 2026-11 (83 meses; ausente em 2015–2019 na POF 2008–09). Brasil: 2015-01 a 2026-11 (143 meses)",
            "Granularidade": "Região Metropolitana de Fortaleza (N7[2301]) e Brasil (N1[1])",
            "Situação": "Parcialmente disponível",
            "Papel_na_pesquisa": "Índice oficial de preços específicos de ar-condicionado em Fortaleza (2020–2026) e Brasil (2015–2026)",
            "URL_principal": "https://servicodados.ibge.gov.br/api/v3/agregados/7060/metadados",
        },
        {
            "Fonte": "Google Trends (API pública web)",
            "Variável": "Índice relativo de interesse de busca (0–100): ar condicionado, comprar, inverter, convencional, 9000/12000/18000 BTUs, instalação",
            "Frequência": "Mensal",
            "Período disponível": "2015-01 a 2026-12 (144 meses; dez/2026 parcial)",
            "Granularidade": "Estadual (Ceará — BR-CE) e Nacional (BR). Filtro temporal municipal para Fortaleza indisponível na plataforma",
            "Situação": "Parcialmente disponível",
            "Papel_na_pesquisa": "Proxy de intenção/interesse de busca do consumidor (não representa vendas efetivas); única fonte contínua para comparar interesse por tecnologia e BTUs",
            "URL_principal": "https://trends.google.com.br/trends/",
        },
        {
            "Fonte": "IBGE — PNAD Contínua Trimestral (SIDRA Tabela 5439)",
            "Variável": "Rendimento médio mensal real habitual do trabalho principal (R$)",
            "Frequência": "Trimestral",
            "Período disponível": "Ceará e Brasil: 2015T1–2026T3 (47/47 trimestres). Fortaleza e RM Fortaleza: 39/47 trimestres (lacuna 2020T2–2022T1 por coleta telefônica na pandemia)",
            "Granularidade": "Municipal (Fortaleza N6), RM Fortaleza (N7), Estadual (Ceará N3) e Brasil (N1)",
            "Situação": "Parcialmente disponível",
            "Papel_na_pesquisa": "Variável econômica de controle de renda real do trabalho",
            "URL_principal": "https://servicodados.ibge.gov.br/api/v3/agregados/5439/metadados",
        },
        {
            "Fonte": "IPECE (Relatórios PIB Trimestral, Conjuntura e Enfoque Econômico)",
            "Variável": "PIB trimestral do Ceará, boletins conjunturais e análise do comércio varejista cearense (base PMC-IBGE)",
            "Frequência": "Trimestral / Irregular (PDFs)",
            "Período disponível": "Séries em relatórios PDF até 2T/2026 (PIB/Conjuntura) e 3T/2025 (Enfoque Comércio Varejista); sem API aberta ou planilhas CSV/XLSX contínuas",
            "Granularidade": "Estadual (Ceará)",
            "Situação": "Parcialmente disponível",
            "Papel_na_pesquisa": "Contextualização macroeconômica estadual (não gera série tabular mensal própria sem extração manual de PDFs)",
            "URL_principal": "https://www.ipece.ce.gov.br/pib-trimestral/",
        },
        {
            "Fonte": "Eletros / Suframa (Relatórios Semestrais 1S/2026)",
            "Variável": "Produção e saída física mensal da ZFM (AC Split System NCM 8415.10.11, AC Janela 8415.10.19, condensadoras/evaporadoras) e variação semestral de vendas da indústria",
            "Frequência": "Mensal (ZFM 2022–06/2026) e Semestral (vendas indústria 2022–1S/2026) em PDF",
            "Período disponível": "2022-01 a 2026-06 (54 meses para produção/saída ZFM em PDF); anterior a 2022 não publicado na página atual",
            "Granularidade": "Nacional (Produção/Saída ZFM e vendas da indústria ao varejo nacional)",
            "Situação": "Parcialmente disponível",
            "Papel_na_pesquisa": "Contexto nacional de oferta industrial e ciclos de estoque (nunca atribuído a Fortaleza)",
            "URL_principal": "https://eletros.org.br/",
        },
        {
            "Fonte": "IPEADATA (API OData4 — BCB/Macro)",
            "Variável": "Taxa de câmbio comercial USD/BRL venda (média mensal — BM12_ERV12) e Selic mensal (BM12_TJOVER12)",
            "Frequência": "Mensal",
            "Período disponível": f"2015-01 a {macro_meta['series']['usd_brl_venda_media']['last_date'][:7]} (USD/BRL) e {macro_meta['series']['selic_mensal']['last_date'][:7]} (Selic)",
            "Granularidade": "Nacional (Brasil)",
            "Situação": "Disponível",
            "Papel_na_pesquisa": "Controles macroeconômicos de custos de componentes importados (câmbio) e condições de crédito (Selic)",
            "URL_principal": "http://www.ipeadata.gov.br/api/odata4/",
        },
        {
            "Fonte": "Preços praticados pelo varejo (Mercado Livre, Buscapé, Zoom, PROCON Fortaleza)",
            "Variável": "Preços históricos nominais (R$) por modelo, marca, BTU (9k/12k/18k) e tecnologia (inverter vs convencional)",
            "Frequência": "Diária/Pontual (quando existente em plataformas comerciais)",
            "Período disponível": "Indisponível em série histórica pública 2015–2026",
            "Granularidade": "Produto / SKU no varejo",
            "Situação": "Indisponível",
            "Papel_na_pesquisa": "Lacuna documentada: Mercado Livre API retornou HTTP 403 (e só expõe anúncios atuais); Buscapé/Zoom têm histórico curto sem API aberta; PROCON não publica série histórica estruturada de ar-condicionado. Substituído de forma transparente pelo IPCA subitem 3201002 (Ar-condicionado) para dinâmica agregada de preços",
            "URL_principal": "https://api.mercadolibre.com/sites/MLB/search",
        },
    ]

    df = pd.DataFrame(rows)
    df.to_csv(RESULTS_DIR / "phase1_inventory.csv", index=False, encoding="utf-8-sig")
    (RESULTS_DIR / "phase1_inventory.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return df


if __name__ == "__main__":
    df_inv = build_phase1_inventory()
    print(f"Inventário gerado com {len(df_inv)} fontes.")
    print(df_inv[["Fonte", "Frequência", "Situação"]].to_string(index=False))
