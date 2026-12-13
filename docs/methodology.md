# Metodologia do Projeto — Engenharia de Dados, Calibração e Desenho Analítico

## 1. Arquitetura do Pipeline de Dados

O pipeline segue fluxo unidirecional e totalmente reproduzível:

```
EXTRAÇÃO (src/extraction/)
  └──► data/raw/ e data/external/  (arquivos originais intocados + metadata.json)
        │
        ▼
TRANSFORMAÇÃO (src/transformation/)
  └──► data/processed/  (bases intermediárias por domínio + base_mensal_consolidada.parquet/.csv)
        │
        ▼
VALIDAÇÃO (src/validation/ + tests/)
  └──► reports/results/phase2_quality_report.json + climate_calibration_audit.json + pytest
```

**Reprodutibilidade:** Todos os scripts utilizam caminhos relativos derivados de `Path(__file__).resolve().parents[2]`, sem caminhos absolutos nem credenciais expostas.

---

## 2. Regras de Transformação e Tratamento de Qualidade (Fase 2)

### 2.1. Horizonte Temporal Fechado
- A data de coleta é **12 de dezembro de 2026**.
- A base analítica consolidada cobre exclusivamente **meses fechados observados: `2015-01` a `2026-11` (`143` meses)**.
- Dezembro/2026 (presente de forma parcial no Google Trends e na Selic) permanece na tabela intermediária com flag `trends_is_partial=True`, mas é excluído da base consolidada para evitar viés de mês incompleto.
- **Nenhum dado de 2027 é fabricado.** Projeções para 2027 serão avaliadas exclusivamente na Fase 4 como previsões com intervalos de confiança, separadas dos dados observados.

### 2.2. Classificação Oficial ENSO (NOAA CPC)
- A série `oni.ascii.txt` (`1950-01` a `2026-10`, trimestre `SON 2026`) é classificada **integralmente desde 1950** antes do recorte de `2015+`, evitando erro de borda em episódios iniciados em 2014.
- Critério oficial NOAA:
  - **El Niño:** sequência de ≥ 5 médias trimestrais móveis sobrepostas consecutivas com `ONI ≥ +0,5 °C`.
  - **La Niña:** sequência de ≥ 5 médias trimestrais móveis sobrepostas consecutivas com `ONI ≤ -0,5 °C`.
  - **Neutro:** demais meses.
- No recorte `2015-01` a `2026-10` (`142` meses com ONI publicado): **50 meses El Niño**, **30 meses La Niña** e **62 meses Neutro** (`2026-11` permanece `NaN` pois o trimestre `OND 2026` depende de dezembro/2026).

### 2.3. Tratamento e Calibração Climática de Fortaleza (INMET A305 + Complementares)
- **Auditoria da estação primária (`INMET A305 — Fortaleza`):**
  - Filtros horários de sanidade física aplicados: temperatura em `[15 °C, 45 °C]`, umidade em `[5%, 100%]`, precipitação em `[0 mm, 300 mm/h]`.
  - Critério diário: exige **≥ 18 horas válidas** no dia.
  - Critério mensal: exige **≥ 24 dias válidos** no mês. Meses abaixo desse limiar (como os de colapso parcial em mai–dez/2024 e jan/2025) recebem `NaN` nas colunas puras `a305_*`, evitando médias distorcidas por dias esparsos.
  - Resultado: **99 meses completos** da `A305` e **44 meses incompletos/ausentes** (incluindo todo o período `2024-05` a `2026-11`).
- **Calibração sazonal documentada para continuidade (`2015-01` a `2026-11`):**
  - Para **temperatura média, máxima, mínima, umidade e dias de calor**: utilizou-se reanálise **ECMWF ERA5 (Open-Meteo)** nas coordenadas exatas da A305 (`-3,8158; -38,5378`), aplicando correção de viés aditiva específica por mês do ano (`mês 1..12`), estimada exclusivamente sobre os dias válidos da A305.
  - Desempenho auditado nos 99 meses completos da A305 (`climate_calibration_audit.json`):
    - `temp_media`: `r = 0,9643`, `RMSE = 0,169 °C`, `MAE = 0,135 °C` (redução de `0,701 °C` bruto para `0,169 °C`);
    - `temp_min`: `r = 0,8958`, `RMSE = 0,367 °C`;
    - `temp_max`: `r = 0,7902`, `RMSE = 0,547 °C`;
    - `umidade_media`: `r = 0,9569`, `RMSE = 1,52 p.p.`.
  - Para **precipitação acumulada**: utilizou-se **NASA POWER (`PRECTOTCORR`)** com fator multiplicativo global calibrado nos 97 meses completos de chuva da A305 (`fator = 1,4991`; `r = 0,9678`, `RMSE = 35,8 mm`).
  - **Validação cruzada independente de superfície (`NOAA GSOD SBFZ` — Aeroporto Pinto Martins):** `r = 0,8978`, viés `+0,227 °C`, `RMSE = 0,355 °C` nos 99 meses completos.
  - **Controle de sensibilidade na Fase 4:** A base preserva simultaneamente `a305_temp_media` (pura, `n=99`), `era5_temp_media_cal` (homogênea, `n=143`) e `temp_media` (híbrida A305 + calibrada, `n=143`), permitindo confirmar que todos os resultados estatísticos são robustos à fonte climática.
- **Definição de anomalia térmica e dias de calor:**
  - `anomalia_temperatura` = desvio da temperatura média mensal em relação à média mensal do decênio `2015–2024` (referência interna explícita; não se trata de normal WMO 1991–2020).
  - `dias_calor` = contagem de dias no mês com `T_max >= 32,0 °C` (~43,4% dos dias válidos da A305).
  - `dias_calor_extremo` = contagem de dias no mês com `T_max >= 32,9 °C` (~percentil `p90` empírico da A305).

### 2.4. Encadeamento do IPCA e Preservação de Lacunas
- As tabelas SIDRA `1419` (`2015–2019`, POF 2008–2009) e `7060` (`2020–2026/11`, POF 2017–2018) foram unificadas sem preenchimento artificial.
- O subitem `3201002.Ar-condicionado` na RM Fortaleza é preservado como `NaN` em `2015–2019` (ausente na cesta local da POF 2008–2009) e encadeado a partir de `2020-01 = 100` (`83` meses válidos).
- O preço real relativo do ar-condicionado é definido como `(ipca_ar_rmf_idx2020 / ipca_geral_rmf_idx2020) × 100`, permitindo testar diretamente se os preços subiram acima ou abaixo da inflação geral local (Pergunta 9).

### 2.5. Alinhamento de Frequência Trimestral (PNAD Contínua Renda)
- A renda real do trabalho (`PNAD 5439`) é trimestral (`2015T1` a `2026T3`). Ao trazê-la para a base mensal, repete-se o valor oficial do trimestre nos seus 3 meses correspondentes com flag `renda_freq_origem = "trimestral_repetido_pnad5439"` — evitando interpolações lineares que inventariam dinâmica mensal inexistente.
- A lacuna oficial de Fortaleza/RM Fortaleza em `2020T2–2022T1` permanece `NaN`; nos modelos econométricos de amostra integral (`2015–2026`), utiliza-se `renda_real_ce` (47/47 trimestres contínuos), com verificação de robustez em `renda_real_fortaleza`.

### 2.6. Política de Outliers
- Outliers são **auditados via critério IQR (`1,5 × IQR`)**, mas **não são removidos automaticamente**, pois a auditoria demonstrou que correspondem a choques reais relevantes para o problema de negócio:
  - `temp_media` (`2026-11`), `anomalia_temperatura` (`2016-03`, `2022-06`, `2024-01`) e `precipitacao` (`2022-03`, `596 mm` sob La Niña);
  - `interesse_ar` (`2023-11`, `2024-01`, `2026-11` — todos em picos de El Niño);
  - `volume_varejo` (`2020-04`, `2020-05` — choque pandêmico da COVID-19; `2026-05` — pico comercial);
  - `ipca_ar_rmf_mom` (`2020-10`, `2021-06` — choques de oferta/câmbio na pandemia).
- Na Fase 4, eventos como o choque de fechamento do varejo na COVID-19 (`2020-03` a `2020-06`) serão tratados com variáveis de controle (dummy pandêmica) e testes de robustez, jamais por exclusão silenciosa.

---

## 3. Protocolo Analítico para as Fases 3 e 4

- **Correlações e Defasagens (lags 0 a 3 meses):** Pearson e Spearman com valores-p, tamanho da amostra e controle de sazonalidade (séries dessazonalizadas/anomalias para evitar correlação espúria induzida pelo ciclo anual).
- **Comparação entre fases ENSO (`El Niño`, `La Niña`, `Neutro`):** Estatísticas descritivas (média, mediana, desvio-padrão, IC 95% via bootstrap em bloco / t-Student) estratificadas ou ajustadas por mês do ano (evitando comparar meses climaticamente distintos).
- **Regressão Múltipla e Séries Temporais:** Modelos OLS com erros-padrão HAC (Newey-West) para autocorrelação/heterocedasticidade, diagnóstico de VIF, teste de Breusch-Godfrey, decomposição STL e avaliação SARIMAX/previsão out-of-sample antes de qualquer projeção para 2027.
