# Impacto do El Niño no Mercado de Ar-Condicionado em Fortaleza (2015–2027)

![Python](https://img.shields.io/badge/Python-3.14-1B365D?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit%20%2B%20Plotly-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Statsmodels](https://img.shields.io/badge/Modelagem-OLS--HAC%20%7C%20STL%20%7C%20SARIMAX-16A085?style=flat-square)
![Tests](https://img.shields.io/badge/Pytest-12%2F12%20passing-2E7D32?style=flat-square&logo=pytest&logoColor=white)
![Data](https://img.shields.io/badge/Dados%20Reais-Jan%2F2015%20%E2%80%93%20Nov%2F2026-D64541?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-0F766E?style=flat-square)

> **Pesquisa quantitativa aplicada à Inteligência de Mercado** — analisando 12 anos de dados reais (`143` meses fechados, `jan/2015` a `nov/2026`) de **8+ fontes oficiais** para quantificar como o calor de Fortaleza e os ciclos do fenômeno **El Niño–Oscilação Sul (ENSO)** impactam a procura e os preços de aparelhos de ar-condicionado no Ceará.  
> *Nenhum dado de 2027 foi fabricado: projeções futuras são apresentadas exclusivamente como cenários condicionais `SARIMAX`, separados da base observada.*

![Dashboard Executivo — Visão Geral](reports/linkedin_post_el_nino_2026/04_dashboard_el_nino_procura.png)

---

## Em 30 Segundos (Resumo Executivo para Recrutadores)

| Indicador / Descoberta | Resultado Real Observado | Significância / Evidência |
|---|---|---|
| **Efeito do calor na procura (`OLS-HAC`)** | **`+13,7%`** nas buscas no Ceará para cada **`+1 °C`** de anomalia térmica em Fortaleza | `R² = 0,894`, `p = 0,00002` (robusto na `INMET A305` pura: `r = +0,536`) |
| **Indicador antecedente (`Lead Time`)** | **`NOAA ONI` antecede a procura em 2 meses** (`lag 2: r = +0,511`) vs calor local imediato (`lag 0: r = +0,470`) | `p < 0,0001` (mantém `r = +0,509` mesmo excluindo 2026) |
| **Diferença El Niño vs La Niña** | Busca dessazonalizada **`+14,5 p.p.`** maior em El Niño (`+5,9%`) que em La Niña (`-8,5%`) | `Kruskal-Wallis p < 0,0001`; `HAC El Niño vs Neutro p = 0,031` |
| **Impacto de 2026 no Ceará** | **Ano recorde de procura (`51,6` jan–nov; pico `100` em nov/26, `+72%` YoY)** + PMC Eletro CE **`+9,3%` YoY** | El Niño 2026 (`ONI +2,73`) + nov/26 com `29,18 °C` e `30/30` dias ≥32 °C |
| **Paradoxo dos preços (`IPCA RM Fortaleza`)** | `IPCA Ar-condicionado` subiu **`+31,3%`** vs **`+48,4%`** do IPCA Geral (`2020–2026`; **`-11,6%` reais**) | Em 2026 caiu `-0,26%` (jan–nov) por excesso de estoque pós-boom da ZFM (`12,2 mi` em 2024–25) |
| **Previsão *Out-of-Sample* (`12 meses`)** | `SARIMA` (`MAPE = 6,62%`) e `SARIMAX + ONI lag 2` (`MAPE = 7,71%`) bateram o Sazonal Naive (`8,08%`) | Validação `nov/2025–out/2026` + 2 cenários condicionais para 2027 |

### Competências Técnicas Demonstradas
- **Engenharia de Dados (`src/extraction/`, `src/transformation/`, `src/validation/`):** Coleta reproduzível via APIs públicas (`IBGE SIDRA v3`, `NOAA CPC`, `Open-Meteo ERA5`, `NASA POWER`, `IPEADATA OData4`, `Google Trends`), leitura seletiva de ZIPs remotos do INMET via `HTTP Range (206)` (evitando download de ~1,2 GB), extração programática de tabelas de PDFs oficiais da Eletros/Suframa via `pypdf` com validação unitária, armazenamento em `Parquet`/`CSV`, 11 regras automatizadas de qualidade e `12/12` testes `pytest` (ETL + todas as 6 páginas do dashboard).
- **Auditoria Real de Qualidade e Calibração:** Identificação da falha estrutural da estação automática `INMET A305` em 2024–2026 e da quebra da cesta do IPCA de Fortaleza em 2020; calibração sazonal aditiva do `ECMWF ERA5` sobre os 99 meses completos da `A305` (`r = 0,964`, `RMSE = 0,169 °C`) e validação cruzada com a estação de superfície do Aeroporto Pinto Martins (`NOAA GSOD SBFZ`, `RMSE = 0,355 °C`).
- **Estatística, Econometria e Séries Temporais (`src/modeling/`):** Correlações Pearson/Spearman (nível e dessazonalizadas), bootstrap em bloco (IC 95%), Kruskal-Wallis, Mann-Whitney, regressões múltiplas `OLS` com erros-padrão **Newey-West HAC**, diagnósticos de `VIF`, Breusch-Godfrey, estabilidade temporal (`2015–2020` vs `2021–2026`), decomposição `STL` e backtest `SARIMA`/`SARIMAX`.
- **Storytelling e Inteligência de Mercado (`dashboard/app.py`, `reports/`):** 15 figuras analíticas + 4 slides executivos de 2026 + dashboard interativo em **Streamlit + Plotly** com tradução dos modelos em plano acionável para estoque, compras na ZFM e precificação.

---

## 1. Problema de Negócio e Objetivo

Fortaleza (CE) apresenta clima equatorial quente o ano inteiro, mas com oscilações relevantes de anomalia térmica e chuvas moduladas pelo **El Niño–Oscilação Sul (ENSO)**. Para varejistas e distribuidores de climatização, compreender **se, quanto e com qual antecedência** o aquecimento associado ao El Niño eleva a procura e pressiona os preços é crítico para:

1. Antecipar pedidos junto à **Zona Franca de Manaus (ZFM)** antes da ruptura de estoque;
2. Evitar sobre-estocagem pós-pico (como o ajuste ocorrido no 1º semestre de 2026);
3. Proteger margens diante de choques cambiais (`USD/BRL`) e sazonalidade de preços.

---

## 2. Destaque 2026: A Chegada do El Niño e o Recorde de Procura no Ceará

O ano de **2026** ilustra perfeitamente a dinâmica do estudo em **dois atos distintos**:

| Janela (Mesma Base) | 2023 | 2024 | 2025 | **2026** | Variação 2026 vs 2025 |
|---|---:|---:|---:|---:|---:|
| **Google Trends Ceará (`jan–nov`, 0–100)** | 42,7 | 48,6 | 46,5 | **51,6** | **`+11,2%` (recorde histórico)** |
| — *1º Semestre (`jan–jun`, clima neutro)* | 36,8 | 53,3 | 46,8 | **45,8** | `-2,1%` |
| — *2º Semestre (`jul–nov`, El Niño forte)* | 49,8 | 43,0 | 46,0 | **58,6** | **`+27,4%` (nov/26 = `100`, `+72,4%`)** |
| **Google Trends Brasil (`jan–nov`, 0–100)** | 37,4 | 37,9 | 34,5 | **35,3** | `+2,4%` |
| **IBGE PMC Eletrodomésticos Ceará (`jan–out`, 2022=100)** | 105,4 | 111,0 | 111,1 | **121,8** | **`+9,3%` YoY médio** |
| **IPCA Ar-Condicionado RM Fortaleza (`jan–nov`)** | +5,2% | +7,7% | -3,0% | **`-0,26%`** | *IPCA Geral RMF `+5,06%` no período* |

![2026 em Dois Atos no Ceará](reports/linkedin_post_el_nino_2026/01_chegada_el_nino_e_procura_2026.png)

![2026 Recorde no Ceará vs Brasil](reports/linkedin_post_el_nino_2026/02_recorde_2026_ceara_vs_brasil.png)

---

## 3. Respostas às 16 Perguntas de Negócio

<details>
<summary><strong>Clique para expandir as respostas completas (Clima, Demanda, Preços e Inteligência de Mercado)</strong></summary>

| # | Pergunta de Negócio | Resposta Baseada nos Dados Reais |
|---|---|---|
| **1** | Como as temperaturas de Fortaleza evoluíram (`2015–2026`)? | Média geral de `27,35 °C` (máx. `31,74 °C`; mín. `24,26 °C`), com tendência linear positiva de **`+0,204 °C/década`** na anomalia térmica. |
| **2** | Quais foram os períodos de maior anomalia térmica? | **`jan/2024` (`+1,18 °C`, El Niño 2023–24)**, **`mar/2016` (`+1,08 °C`, El Niño 2015–16)** e **`nov/2026` (`+1,02 °C`, `29,18 °C`, 30/30 dias ≥32 °C, El Niño 2026)**. |
| **3** | El Niño coincidiu com temperaturas acima da média em Fortaleza? | **Sim, com efeito mais forte após 2–3 meses:** `ONI` correlaciona-se com a anomalia térmica local em `lag 0` (`r = +0,183, p = 0,030`) e atinge **`r = +0,346 (p = 0,00003)` em `lag 3`**. Diferença média El Niño vs La Niña: `+0,20 °C`. |
| **4** | Existe relação estatística entre temperatura e interesse por ar-condicionado? | **Sim, robusta e estável:** `r = +0,526` (nível), `r = +0,470` (dessazonalizado) e **`r = +0,536 (p < 0,0001)` na `INMET A305` pura (`n=99`)**. No modelo `OLS-HAC` (`R² = 0,894`), `+1 °C` associa-se a **`+13,7%`** na busca (`p = 0,00002`). |
| **5** | Quais meses apresentam maior procura? | **Novembro** lidera nas buscas (`Google Trends BR-CE`; vale em **julho**); **dezembro** lidera no volume da `PMC Eletrodomésticos CE` (vale em **fevereiro**). Janela de pico: **outubro a janeiro**. |
| **6** | O aumento da temperatura antecede o aumento da procura? | **A temperatura local age no mesmo mês (`lag 0: r = +0,470`, caindo para `0,098` em `lag 1`).** Porém, o **índice oceânico `ONI` antecede a procura em 2 meses (`lag 2: r = +0,511, rho = +0,529, p < 0,0001`)**. |
| **7** | Existe diferença na demanda entre El Niño, La Niña e neutralidade? | **Sim na busca específica (`BR-CE`):** El Niño fica **`+5,93%`** acima da tendência sazonal contra **`-8,53%`** em La Niña (**`+14,5 p.p.`**, `Kruskal-Wallis p < 0,0001`). Na `PMC Eletrodomésticos CE` agregada, não há diferença significativa (`p = 0,752`). |
| **8** | Os preços aumentaram durante os episódios de El Niño? | **Não de forma uniforme:** houve repique real no El Niño **2023–2024** (`+6,5%` reais na RMF), mas a maior alta mensal média ocorreu na **La Niña 2020–2022 (`+1,11% a.m.`)** por choque cambial/pandêmico, enquanto em **2025–2026** o excesso de estoques derrubou preços (`Kruskal-Wallis p = 0,343`). |
| **9** | Os aumentos de preços foram superiores à inflação geral? | **Não.** Entre `2020-01` e `2026-11` na RM Fortaleza, `IPCA Ar-condicionado` acumulou **`+31,26%`** contra **`+48,40%`** do `IPCA Geral` (**`-11,55%` reais**). No Brasil (`2015–2026`), `+52,82%` vs `+88,17%` (`-18,79%` reais). |
| **10** | Existe associação entre crescimento da procura e elevação dos preços? | **Depende do horizonte e do ciclo de oferta:** no mês isolado (`MoM`), não há relação (`r = +0,050, p = 0,651`). No acumulado 12m (`P1`, `R² = 0,628`), controlando Selic e inflação geral, o choque de busca é positivo e significativo (`β = +0,126, p = 0,028`), mas dominado por estoques ZFM e repasse cambial (`câmbio lag 3: r = +0,410`). |
| **11** | Os preços apresentam comportamento sazonal? | **Sim (moderado):** na RM Fortaleza (`2020–2026`), **outubro** concentra a maior alta mensal média (pré-calor extremo/pré-Black Friday) e **maio–junho** as maiores quedas médias. |
| **12** | Há diferenças entre aparelhos convencionais e inverter? | **Na busca declarada (`BR-CE`, `2020–2026`):** `inverter` concentra **`97,3%`** das pesquisas comparativas contra `2,7%` de `convencional` *(ressalva: buscas genéricas sem menção à tecnologia podem incluir modelos convencionais; sem preços públicos por tecnologia)*. |
| **13** | Aparelhos de 9.000, 12.000 e 18.000 BTUs têm comportamentos distintos? | **Na busca (`BR-CE`, `2020–2026`):** **`9.000 BTUs` (`50,5%`)** e **`12.000 BTUs` (`40,4%`)** concentram **`90,9%`** das buscas comparativas, enquanto `18.000 BTUs` é nicho (`9,1%`). *Sem preços públicos históricos por BTU.* |
| **14** | Quais períodos representam as melhores oportunidades comerciais? | **Set–out** para captura pré-pico e preparação de estoque; **nov–jan** para volume e combos com instalação; **mai–jun** para liquidação de giro e capital de giro. |
| **15** | É possível identificar antecipadamente períodos de maior procura? | **Sim, com 60–90 dias de antecedência** monitorando o `NOAA ONI` (`lag 2: r = +0,511`) combinado a `SARIMA` (`MAPE = 6,62%`) / `SARIMAX` (`MAPE = 7,71%`). |
| **16** | Como o varejo pode usar informações climáticas na gestão? | Acionando gatilho de compra ZFM quando `ONI ≥ +0,5 °C` por 2 trimestres, cruzando com produção ZFM (`Eletros`) e Selic (`-1,3%/p.p.`) para evitar sobre-estocagem, e ajustando preços antes do repasse cambial de 90 dias. |

</details>

---

## 4. Fontes de Dados e Arquitetura do Pipeline

Inventário completo, URLs oficiais e auditoria de lacunas em [`docs/sources.md`](docs/sources.md), [`docs/data_dictionary.md`](docs/data_dictionary.md) e [`docs/methodology.md`](docs/methodology.md).

```text
EXTRAÇÃO (src/extraction/)                ──► data/raw/ e data/external/ (dados brutos + metadata.json)
    │  INMET A305 (HTTP Range ZIPs) | NOAA ONI | ERA5 | NASA POWER | GSOD SBFZ
    │  IBGE SIDRA v3 (PMC 8883/8880, IPCA 1419/7060, PNAD 5439) | Google Trends | IPEADATA | Eletros PDF
    ▼
TRANSFORMAÇÃO (src/transformation/)       ──► data/processed/base_mensal_consolidada.parquet (.csv)
    │  143 meses fechados (2015-01 a 2026-11) × 174 colunas | calibração climática auditada | NaNs preservados
    ▼
VALIDAÇÃO & TESTES (src/validation/ + tests/)
    │  11 regras automatizadas (quality_checks.py) + 12 testes pytest (ETL + Dashboard AppTest)
    ▼
ANÁLISE, MODELAGEM & DASHBOARD (src/analysis/ + src/modeling/ + dashboard/app.py)
       15 gráficos EDA/Modelagem + 4 slides LinkedIn 2026 + Dashboard Streamlit/Plotly (6 seções)
```

---

## 5. Resultados Estatísticos, Econométricos e Visuais

### 5.1. Indicador Antecedente (`ONI lag 2`) e Defasagens Temporais
![Indicador Antecedente ONI](reports/linkedin_post_el_nino_2026/03_oni_antecipa_procura_60_dias.png)

### 5.2. Três Regimes Econômicos de Preços na RM Fortaleza (`2020–2026`)
![Paradoxo dos Preços 2026](reports/linkedin_2026/03_linkedin_2026_paradoxo_precos_rmf.png)

### 5.3. Resumo dos Modelos Econométricos (`OLS` com erros-padrão Newey-West HAC) e Backtest

| Modelo | Variável Alvo | `n` | `R²` | `R² aj.` | Achado Principal (`p < 0,05`) |
|---|---|---:|---:|---:|---|
| **`D1` Principal** | `log(interesse_ar_ce)` | 141 | `0,8935` | `0,8853` | `anomalia_temp` (`+13,7%/°C`, `p=0,00002`), `oni` (`+7,7%/°C`, `p<0,0001`), `selic` (`-1,3%/p.p.`, `p=0,0006`) |
| **`D1` Sensibilidade (`A305` pura)** | `log(interesse_ar_ce)` | 99 | `0,8747` | `0,8604` | `a305_anomalia_temp` (`+16,1%/°C`, `p=0,00043`), `oni` (`+8,2%/°C`, `p<0,0001`) |
| **`D2` Varejo Estadual** | `PMC Eletro CE (YoY %)` | 129 | `0,2766` | `0,2348` | Dominado por macro (`selic`, `câmbio`, `COVID-19`); `oni` positivo (`p=0,010`) |
| **`P1` Preços RM Fortaleza** | `IPCA AR RMF (12m %)` | 72 | `0,6277` | `0,5933` | `busca_dessaz` positiva (`+0,126`, `p=0,028`); `selic` negativa (`-1,66`, `p<0,0001`) |
| **Backtest `nov/25–out/26`** | `interesse_ar_ce` (`12m`) | 12 | — | — | `SARIMA` `MAPE = 6,62%` · `SARIMAX (ONI lag 2)` `MAPE = 7,71%` · `Sazonal Naive` `MAPE = 8,08%` |

![Backtest e Cenários Condicionais 2027](reports/figures/15_previsao_sarimax_validacao_e_cenarios_2027.png)

---

## 6. Estrutura do Repositório

```text
projeto-el-nino-ar-condicionado/
├── dashboard/
│   └── app.py                         # Dashboard interativo (Streamlit + Plotly, 6 páginas)
├── data/
│   ├── raw/                           # Dados originais brutos (INMET, NOAA, IBGE, Trends, Eletros, IPECE)
│   ├── external/                      # Complementares auditados (ERA5, NASA POWER, GSOD SBFZ, IPEADATA)
│   └── processed/                     # Bases tratadas (.parquet/.csv) + cenarios_previsao_2027.csv
├── docs/
│   ├── sources.md                     # Inventário real, URLs e auditoria das 14 fontes
│   ├── data_dictionary.md             # Dicionário completo de variáveis e regras ETL
│   └── methodology.md                 # Regras de calibração climática, ENSO, IPCA e econometria
├── notebooks/                         # Sequência reproduzível 01_coleta_dados.ipynb .. 07_modelagem.ipynb
├── reports/
│   ├── figures/                       # 15 figuras analíticas (Fases 3 e 4)
│   ├── linkedin_post_el_nino_2026/    # Pacote enxuto de 4 imagens focadas em 2026 + El Niño
│   └── results/                       # Tabelas CSV e JSONs auditáveis de qualidade, EDA e modelagem
├── src/
│   ├── extraction/                    # Coletores modulares + orquestrador run_all.py
│   ├── transformation/                # ETL por domínio + consolidate.py
│   ├── validation/                    # quality_checks.py (11 regras automatizadas)
│   ├── analysis/                      # EDA climática, demanda, preços e gerador LinkedIn 2026
│   └── modeling/                      # Testes estatísticos, regressões OLS-HAC, STL e SARIMAX
├── tests/
│   ├── test_etl.py                    # Testes unitários e de integração da camada ETL
│   └── test_dashboard.py              # Testes AppTest cobrindo todas as 6 páginas do dashboard
├── .streamlit/config.toml             # Tema padronizado do dashboard
├── requirements.txt
└── README.md
```

---

## 7. Limitações Transparentes

1. **Sem vendas unitárias municipais em Fortaleza:** Não há base pública aberta de unidades vendidas por município; triangulamos busca estadual (`Google Trends BR-CE`), varejo estadual agregado (`IBGE PMC Eletrodomésticos CE`) e oferta nacional (`Eletros/Suframa ZFM`), sem nunca confundir busca com venda ou Ceará/Brasil com Fortaleza.
2. **Sem série histórica pública de preços nominais (R\$) por SKU, BTU ou tecnologia:** Preços são medidos pelo índice oficial **`IBGE IPCA 3201002.Ar-condicionado`** (agregado por modelo); diferenças de BTUs e tecnologia são analisadas apenas na dimensão de busca.
3. **Quebra da cesta do IPCA RM Fortaleza (`2020-01`):** O subitem específico de ar-condicionado passou a integrar a cesta da RM Fortaleza na POF 2017–2018 (ausente em `2015–2019`, período preservado como `NaN`).
4. **Inoperância da estação `INMET A305` em `2024–2026`:** Mitigada com calibração sazonal `ERA5`/`NASA POWER` validada nos 99 meses completos (`r = 0,964`) e verificada via análise de sensibilidade na série pura `A305`.
5. **Correlação observacional ≠ causalidade absoluta:** Embora a direção física *clima/ENSO → busca* seja inequívoca, choques não observados de estoque varejista e campanhas promocionais influenciam oscilações de curto prazo nos preços.

---

## 8. Como Executar o Projeto Localmente

```bash
# 1. Clonar o repositório e instalar dependências
git clone https://github.com/pedrombz/projeto-el-nino-ar-condicionado.git
cd projeto-el-nino-ar-condicionado
pip install -r requirements.txt

# 2. (Opcional) Reexecutar coleta ao vivo das APIs e repositórios oficiais
python -m src.extraction.run_all
python -m src.extraction.build_inventory

# 3. Executar pipeline ETL e validações de qualidade
python -m src.transformation.consolidate
python -m src.validation.quality_checks

# 4. Reproduzir EDA, estatística, econometria e cenários 2027
python -m src.analysis.run_eda
python -m src.modeling.statistical_analysis
python -m src.modeling.econometrics_forecast

# 5. Executar toda a suíte de testes automatizados (ETL + Dashboard)
pytest -v

# 6. Iniciar o Dashboard Executivo interativo
streamlit run dashboard/app.py
```

---

## 9. Licença, Dados Públicos e Segurança

- **Licença do código e documentação:** distribuídos sob a **[Licença MIT](LICENSE)** (`Copyright © 2026 Pedro Davi Monteiro`).
- **Direitos dos dados:** as bases brutas e indicadores permanecem sob os termos públicos de suas respectivas instituições oficiais (`INMET`, `NOAA`, `ECMWF/Open-Meteo`, `NASA POWER`, `IBGE`, `IPEADATA`, `IPECE`, `Eletros/Suframa` e `Google Trends`), sempre citadas com rastreabilidade em [`docs/sources.md`](docs/sources.md).
- **Segurança e privacidade:** o repositório não contém credenciais, tokens, caminhos locais pessoais nem dados pessoais identificáveis (LGPD). Consulte [`SECURITY.md`](SECURITY.md) para detalhes da política de segurança e coleta ética.

---

## Autor

**Pedro Davi Monteiro** — Projeto desenvolvido para portfólio de **Análise de Dados, Ciência de Dados e Engenharia de Dados**.
