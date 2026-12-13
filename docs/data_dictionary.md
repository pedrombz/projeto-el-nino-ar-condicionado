# Dicionário de Dados — Base Analítica Mensal Consolidada

**Arquivo principal:** `data/processed/base_mensal_consolidada.parquet` (e cópia `.csv`)  
**Cobertura temporal:** `2015-01-01` a `2026-11-01` (`143` meses fechados; `174` colunas no total, incluindo séries auxiliares de sensibilidade e recortes nacionais para contraste).  
**Regra geral de ausência:** Valores sem observação real são preservados como `NaN` — **nunca preenchidos automaticamente com zero**.

---

## 1. Dimensão Temporal e Sazonalidade de Fortaleza

| Nome da variável | Descrição | Unidade | Fonte | Frequência | Tipo de dado | Regras de transformação |
|---|---|---|---|---|---|---|
| `data` | Primeiro dia do mês de referência | `YYYY-MM-DD` | Calendário analítico | Mensal | `datetime64` | Chave primária única (`2015-01-01` a `2026-11-01`); dez/2026 excluído por ser parcial |
| `ano` | Ano civil de referência | Ano | Derivada (`data`) | Mensal | `int32` | `data.dt.year` |
| `mes` | Mês civil de referência (1 a 12) | Mês | Derivada (`data`) | Mensal | `int32` | `data.dt.month` |
| `trimestre` | Trimestre civil (1 a 4) | Trimestre | Derivada (`data`) | Mensal | `int32` | `data.dt.quarter` |
| `mes_sin`, `mes_cos` | Componentes harmônicos sazonais anuais | Adimensional (`[-1, 1]`) | Derivada (`mes`) | Mensal | `float64` | `sin(2π·mes/12)` e `cos(2π·mes/12)` para modelagem cíclica |
| `quadra_chuvosa` | Indicador da quadra chuvosa de Fortaleza (fev–mai) | Binário (`0/1`) | Derivada (`mes`) | Mensal | `int64` | `1` se `mes ∈ {2, 3, 4, 5}`, conforme climatologia FUNCEME/INMET |
| `periodo_seco` | Indicador do período mais seco/ventoso de Fortaleza (ago–nov) | Binário (`0/1`) | Derivada (`mes`) | Mensal | `int64` | `1` se `mes ∈ {8, 9, 10, 11}` |

---

## 2. Fenômeno ENSO (NOAA CPC)

| Nome da variável | Descrição | Unidade | Fonte | Frequência | Tipo de dado | Regras de transformação |
|---|---|---|---|---|---|---|
| `trimestre_oni` | Janela trimestral móvel do índice ONI (`DJF`..`NDJ`) | Texto | NOAA CPC (`oni.ascii.txt`) | Mensal | `string` | Mapeado ao mês central (`DJF→1`, ..., `SON→10`); `2026-11` é `NaN` (ainda não publicado) |
| `tsm_nino34` | Temperatura da superfície do mar média na região Niño 3.4 | °C | NOAA CPC | Mensal | `float64` | Valor oficial da coluna `TOTAL` |
| `oni` | Oceanic Niño Index (anomalia trimestral móvel na região Niño 3.4) | °C | NOAA CPC | Mensal | `float64` | Valor oficial da coluna `ANOM`; 142 meses válidos (`2015-01` a `2026-10`) |
| `fase_enso` | Fase oficial ENSO (`El Niño`, `La Niña`, `Neutro`) | Categórica | Derivada (`oni`) | Mensal | `string` | Regra oficial NOAA calculada sobre 1950–2026 antes do recorte: ≥5 trimestres consecutivos `≥ +0,5 °C` (`El Niño`) ou `≤ -0,5 °C` (`La Niña`) |
| `intensidade_enso` | Intensidade operacional do episódio (`Fraco`, `Moderado`, `Forte`, `Muito Forte`, `Neutro`) | Categórica | Derivada (`oni`, `fase_enso`) | Mensal | `string` | Limiares absolutos NOAA: `0,5–0,99` Fraco; `1,0–1,49` Moderado; `1,5–1,99` Forte; `≥ 2,0` Muito Forte |

---

## 3. Clima de Fortaleza (INMET A305 + Calibração Documentada ERA5 / NASA POWER / GSOD)

| Nome da variável | Descrição | Unidade | Fonte | Frequência | Tipo de dado | Regras de transformação |
|---|---|---|---|---|---|---|
| `fonte_clima` | Flag de origem dos indicadores climáticos consolidados do mês | Categórica | ETL Climático | Mensal | `string` | `inmet_a305` (99 meses com ≥24 dias válidos) ou `reanalise_calibrada_era5_nasa` (44 meses de falha/ausência da A305) |
| `a305_dias_validos` | Quantidade de dias com ≥18 horas válidas na estação INMET A305 | Dias | INMET A305 | Mensal | `int64` | Contagem direta após filtros de sanidade física |
| `a305_temp_media`, `a305_temp_max`, `a305_temp_min`, `a305_umidade_media`, `a305_precipitacao` | Séries puras observadas na estação INMET A305 (sem imputação) | °C, %, mm | INMET A305 | Horária → Mensal | `float64` | Agregadas apenas em meses com ≥24 dias válidos (99 meses temp/umid; 97 meses prec); `NaN` nos demais |
| `era5_temp_media_cal` | Temperatura média mensal ERA5 calibrada sazonalmente (todos os 143 meses) | °C | Open-Meteo / ECMWF ERA5 | Diária → Mensal | `float64` | Viés aditivo mensal calibrado nos 99 meses completos da A305 (`r=0,964`, `RMSE=0,169 °C`); usada para teste de sensibilidade |
| `gsod_temp_media` | Temperatura média mensal de superfície do Aeroporto Pinto Martins (SBFZ) | °C | NOAA NCEI GSOD (`823980`) | Diária → Mensal | `float64` | Conversão `°F → °C`; validação cruzada independente até ago/2025 (`r=0,898`, `RMSE=0,355 °C`) |
| `temp_media` | Temperatura média mensal consolidada de Fortaleza | °C | INMET A305 / ERA5 cal. | Mensal | `float64` | A305 pura quando `a305_dias_validos >= 24`; ERA5 calibrada sazonalmente nas lacunas |
| `temp_max` | Média mensal das temperaturas máximas diárias de Fortaleza | °C | INMET A305 / ERA5 cal. | Mensal | `float64` | Idem (`r=0,790`, `RMSE=0,547 °C` na validação) |
| `temp_min` | Média mensal das temperaturas mínimas diárias de Fortaleza | °C | INMET A305 / ERA5 cal. | Mensal | `float64` | Idem (`r=0,896`, `RMSE=0,367 °C` na validação) |
| `amplitude_termica` | Amplitude térmica média diária no mês | °C | Derivada | Mensal | `float64` | `temp_max - temp_min` |
| `umidade_media` | Umidade relativa média mensal do ar em Fortaleza | % | INMET A305 / ERA5 cal. | Mensal | `float64` | Idem (`r=0,957`, `RMSE=1,52 p.p.` na validação), limitada em `[0, 100]` |
| `precipitacao` | Precipitação acumulada mensal em Fortaleza | mm | INMET A305 / NASA POWER cal. | Mensal | `float64` | A305 pura quando ≥24 dias válidos de chuva; NASA POWER multiplicada por fator calibrado `1,4991` nas lacunas (`r=0,968`) |
| `anomalia_temperatura` | Desvio da temperatura média mensal em relação à normal climatológica de referência | °C | Derivada (`temp_media`) | Mensal | `float64` | `temp_media - media_mensal(2015–2024)` por mês civil |
| `anomalia_temp_max` | Desvio da temperatura máxima média mensal em relação à referência 2015–2024 | °C | Derivada (`temp_max`) | Mensal | `float64` | `temp_max - media_mensal_max(2015–2024)` por mês civil |
| `dias_calor` | Número de dias no mês com temperatura máxima diária ≥ 32,0 °C | Dias | INMET A305 / ERA5 cal. | Diária → Mensal | `float64` | Contagem diária com limiar físico `T_max >= 32,0 °C` (~43% dos dias na A305) |
| `dias_calor_extremo` | Número de dias no mês com temperatura máxima diária ≥ 32,9 °C | Dias | INMET A305 / ERA5 cal. | Diária → Mensal | `float64` | Contagem diária no limiar `p90` empírico da A305 (`T_max >= 32,9 °C`) |

---

## 4. Interesse de Pesquisa (Google Trends — Proxy de Demanda)

| Nome da variável | Descrição | Unidade | Fonte | Frequência | Tipo de dado | Regras de transformação |
|---|---|---|---|---|---|---|
| `interesse_ar` (`interesse_ar_ce`) | Interesse relativo de busca por `"ar condicionado"` no Ceará (`BR-CE`) | Índice (`0–100`) | Google Trends | Mensal | `int64` | Índice relativo de busca (não é venda efetiva); 143/143 meses fechados válidos |
| `interesse_ar_br` | Interesse relativo de busca por `"ar condicionado"` no Brasil (`BR`) | Índice (`0–100`) | Google Trends | Mensal | `int64` | Referência nacional para contraste |
| `interesse_comprar_ce`, `interesse_inverter_ce`, `interesse_convencional_ce`, `interesse_9000_ce`, `interesse_12000_ce`, `interesse_18000_ce`, `interesse_instalacao_ce` | Séries individuais (escala própria `0–100` por termo) em `BR-CE` | Índice (`0–100`) | Google Trends | Mensal | `int64` | Grafia natural brasileira sem hífen para evitar esparsidade artificial |
| `comp_btu_9000_ce`, `comp_btu_12000_ce`, `comp_btu_18000_ce` | Painel comparativo na **mesma escala `0–100`** entre 9.000, 12.000 e 18.000 BTUs (`BR-CE`) | Índice (`0–100`) | Google Trends | Mensal | `int64` | Consulta conjunta única para comparação direta de participação relativa (Pergunta 13) |
| `comp_tec_inverter_ce`, `comp_tec_convencional_ce` | Painel comparativo na **mesma escala `0–100`** entre inverter e convencional (`BR-CE`) | Índice (`0–100`) | Google Trends | Mensal | `int64` | Consulta conjunta única para comparação direta de tecnologia (Pergunta 12) |

---

## 5. Varejo Estadual e Nacional (IBGE PMC — Tabelas 8883 e 8880)

| Nome da variável | Descrição | Unidade | Fonte | Frequência | Tipo de dado | Regras de transformação |
|---|---|---|---|---|---|---|
| `volume_varejo` (`pmc_volume_eletro_ce_idx`) | Índice de volume de vendas de **Eletrodomésticos** no Ceará (sem ajuste sazonal) | Índice (`2022=100`) | IBGE PMC (`8883`, atv. `31556`) | Mensal | `float64` | 142 meses válidos (`2015-01` a `2026-10`; nov/2026 ainda não divulgado); recorte estadual (CE) |
| `receita_varejo` (`pmc_receita_eletro_ce_idx`) | Índice de receita nominal de vendas de **Eletrodomésticos** no Ceará | Índice (`2022=100`) | IBGE PMC (`8883`, atv. `31556`) | Mensal | `float64` | Idem |
| `pmc_volume_eletro_ce_idx_sa`, `pmc_volume_eletro_ce_yoy_pct`, `pmc_volume_eletro_ce_acum12m_pct` | Volume de Eletrodomésticos no Ceará: dessazonalizado, variação `M/M-12` e acumulado 12m | Índice / `%` | IBGE PMC (`8883`) | Mensal | `float64` | Variáveis SIDRA `7170`, `11709` e `11711` |
| `pmc_{volume|receita}_{mov_eletro|eletro|varejo_total}_{ce|br}_{idx|idx_sa|yoy_pct|acum12m_pct}` | Demais desagregações da PMC para Móveis e eletrodomésticos (`2759`), Varejo restrito total (`8880`) e recorte Brasil (`N1`) | Índice / `%` | IBGE PMC (`8883`, `8880`) | Mensal | `float64` | Padronização direta do JSON SIDRA v3 |

---

## 6. Preços Oficiais e Inflação (IBGE IPCA — Tabelas 1419 e 7060)

| Nome da variável | Descrição | Unidade | Fonte | Frequência | Tipo de dado | Regras de transformação |
|---|---|---|---|---|---|---|
| `ipca` (`ipca_geral_rmf_mom`) | Variação mensal do IPCA Geral na Região Metropolitana de Fortaleza | `% a.m.` | IBGE IPCA (`1419`+`7060`, `N7[2301]`) | Mensal | `float64` | Concatenação `1419` (2015–2019) + `7060` (2020–2026/11); 143/143 meses |
| `ipca_ar_rmf_mom`, `ipca_ar_rmf_acum12m`, `ipca_ar_rmf_peso` | Variação mensal, acumulada em 12m e peso do subitem **`3201002.Ar-condicionado`** na RM Fortaleza | `%` | IBGE IPCA (`7060`, `N7[2301]`) | Mensal | `float64` | **83 meses válidos (`2020-01` a `2026-11`)**; `NaN` preservado em `2015–2019` (ausente na POF 2008–09) |
| `ipca_ar_rmf_idx2020` | Número-índice encadeado de preços de **Ar-condicionado na RM Fortaleza** | Índice (`2020-01=100`) | Derivada (`ipca_ar_rmf_mom`) | Mensal | `float64` | Encadeamento composto `∏(1 + r_t/100)` normalizado para `2020-01 = 100` |
| `ipca_ar_rmf_real_rel_geral_idx2020` | Preço real relativo do Ar-condicionado frente ao IPCA Geral na RM Fortaleza | Índice (`2020-01=100`) | Derivada | Mensal | `float64` | `(ipca_ar_rmf_idx2020 / ipca_geral_rmf_idx2020) × 100`; valores > 100 indicam alta acima da inflação geral |
| `ipca_ar_br_mom`, `ipca_ar_br_idx2015`, `ipca_ar_br_idx2020` | Subitem `3201002.Ar-condicionado` no Brasil (série completa 2015–2026) | `%` / Índice | IBGE IPCA (`1419`+`7060`, `N1[1]`) | Mensal | `float64` | 143/143 meses válidos; usado como contraste nacional |
| `ipca_{eletro|artigos_resid|ventilador}_{rmf|br}_{mom|acum12m|idx2015|idx2020}` | Séries equivalentes para Eletrodomésticos (`7522`), Artigos de residência (`7486`) e Ventilador (`7530`) | `%` / Índice | IBGE IPCA (`1419`+`7060`) | Mensal | `float64` | 143/143 meses válidos em RM Fortaleza e Brasil |
| `preco_ar` | Preço nominal médio (R$) praticado no varejo de Fortaleza por SKU | R$ | Indisponível | — | `float64` | **Integralmente `NaN`** (mantida conforme Seção 6 para registrar formalmente a ausência de série histórica pública de preços em R$) |

---

## 7. Controles Econômicos (Renda PNAD, Câmbio e Selic) e Contexto Industrial Nacional (ZFM/Eletros)

| Nome da variável | Descrição | Unidade | Fonte | Frequência | Tipo de dado | Regras de transformação |
|---|---|---|---|---|---|---|
| `renda` (`renda_real_ce`) | Rendimento médio mensal real habitual do trabalho principal — Ceará | R$ (reais constantes) | IBGE PNAD Contínua (`5439`) | Trimestral → Mensal | `float64` | 47/47 trimestres (`2015T1–2026T3`) repetidos nos 3 meses do trimestre (sem interpolação artificial); out–nov/2026 `NaN` |
| `renda_real_fortaleza`, `renda_real_rmf`, `renda_real_br` | Rendimento médio mensal real — Município Fortaleza, RM Fortaleza e Brasil | R$ | IBGE PNAD Contínua (`5439`) | Trimestral → Mensal | `float64` | Fortaleza/RM possuem lacuna oficial `NaN` em `2020T2–2022T1` (pandemia) |
| `renda_freq_origem` | Flag de rastreabilidade da frequência original da renda | Texto | ETL IBGE | Mensal | `string` | `trimestral_repetido_pnad5439` |
| `cambio_usd_brl`, `cambio_mom_pct`, `cambio_yoy_pct` | Taxa de câmbio comercial USD/BRL (média mensal de venda) e variações | R$/US$ e `%` | IPEADATA (`BM12_ERV12`) | Mensal | `float64` | 143/143 meses válidos (`2015-01` a `2026-11`) |
| `selic_mensal_pct`, `selic_anualizada_pct` | Taxa de juros Selic mensal e equivalente anualizada composta | `% a.m.` / `% a.a.` | IPEADATA (`BM12_TJOVER12`) | Mensal | `float64` | `((1 + selic_m/100)^12 - 1) × 100`; 143/143 meses válidos |
| `zfm_split_producao`, `zfm_split_saida`, `zfm_janela_producao`, `zfm_janela_saida`, `zfm_ac_total_producao`, `zfm_ac_total_saida` | Produção e saída física mensal da Zona Franca de Manaus — AC Split (`NCM 8415.10.11`) e AC Janela (`8415.10.19`) | Unidades físicas | Eletros / Suframa (PDF `1S/2026`) | Mensal | `float64` | Extraídas via `pypdf` e conferidas nos totais oficiais (`54` meses: `2022-01` a `2026-06`; `NaN` fora desse intervalo). **Contexto estritamente nacional.** |
