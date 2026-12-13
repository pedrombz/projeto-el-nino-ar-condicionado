# Impacto do El Niño no Mercado de Ar-Condicionado em Fortaleza (2015–2027)

> **Análise quantitativa de demanda, preços e comportamento do consumidor aplicada à Inteligência de Mercado**, construída integralmente com **dados reais de fontes oficiais** (`2015-01` a `2026-11`, 143 meses fechados), pipeline ETL reproduzível, econometria com erros-padrão HAC, validação *out-of-sample* e dashboard executivo interativo.

---

## Resumo Executivo para Recrutadores

Este projeto foi desenvolvido com padrões de engenharia e ciência de dados de produção para demonstrar competências práticas em **Análise de Dados**, **Ciência de Dados** e **Engenharia de Dados**:

- **Engenharia de Dados e ETL Reproduzível (`src/extraction/`, `src/transformation/`, `src/validation/`):** Coleta automatizada via APIs públicas (`IBGE SIDRA v3`, `NOAA CPC`, `Open-Meteo ERA5`, `NASA POWER`, `IPEADATA OData4`, `Google Trends`), leitura seletiva de arquivos ZIP remotos do INMET via `HTTP Range (206)` sem baixar ~1,2 GB desnecessários, extração programática de tabelas de PDFs oficiais da Eletros/Suframa via `pypdf` com conferência unitária, camada intermediária em `Parquet`/`CSV`, 11 regras automatizadas de qualidade e suíte `pytest` (`12/12` testes aprovados).
- **Auditoria Real de Dados e Calibração Documentada:** Detecção empírica da degradação e descontinuidade da estação automática `INMET A305` em 2024–2026, resolvida com calibração sazonal aditiva do `ECMWF ERA5` (`r = 0,964`, `RMSE = 0,169 °C` em 99 meses completos) e `NASA POWER` (`r = 0,968` em precipitação), mantendo a série pura `A305` separada para análise de sensibilidade.
- **Estatística, Econometria e Séries Temporais (`src/modeling/`):** Correlações de Pearson/Spearman em nível e dessazonalizadas, comparação entre fases oficiais ENSO (bootstrap em bloco + Kruskal-Wallis + OLS com efeitos fixos mensais e erros-padrão Newey-West HAC), análise de defasagens (`lags 0–3`), regressões múltiplas com diagnósticos de VIF/Breusch-Godfrey/estabilidade temporal, decomposição STL e *backtest out-of-sample* (`SARIMA` e `SARIMAX` superando benchmark Sazonal Naive).
- **Storytelling e Inteligência de Mercado (`reports/figures/`, `dashboard/app.py`):** 15 figuras executivas + dashboard interativo em **Streamlit + Plotly** com filtros dinâmicos, transparência rigorosa sobre proxies/lacunas e recomendações comerciais acionáveis para estoque, compras e precificação.

---

## 1. Apresentação do Problema

Fortaleza (CE) apresenta clima equatorial quente durante todo o ano, mas sujeito a anomalias térmicas e variações no regime de chuvas associadas ao fenômeno **El Niño–Oscilação Sul (ENSO)**. Para varejistas e distribuidores de climatização, entender **se e com quanta antecedência** o aquecimento associado ao El Niño eleva a procura e pressiona os preços de aparelhos de ar-condicionado é decisivo para planejar compras (especialmente diante do *lead time* industrial da Zona Franca de Manaus), gerenciar estoques e proteger margens.

---

## 2. Objetivo do Estudo

Identificar, quantificar e testar estatisticamente as relações entre **condições climáticas locais de Fortaleza**, **fases oficiais do fenômeno ENSO (NOAA ONI)**, **demanda por aparelhos de ar-condicionado** (busca no Ceará e varejo estadual de eletrodomésticos) e **evolução oficial dos preços na Região Metropolitana de Fortaleza e no Brasil** entre janeiro de 2015 e novembro de 2026, avaliando cenários condicionais para 2027 sem fabricar observações futuras.

---

## 3. Perguntas de Negócio e Síntese das Respostas

| # | Pergunta de Negócio | Resposta Baseada nos Dados Reais |
|---|---|---|
| **1** | Como as temperaturas de Fortaleza evoluíram (2015–2026)? | Média geral de `27,35 °C` (máx. `31,74 °C`; mín. `24,26 °C`), com tendência linear positiva de **`+0,204 °C/década`** na anomalia térmica. |
| **2** | Quais foram os períodos de maior anomalia térmica? | **`jan/2024` (`+1,18 °C`, El Niño 2023–24)**, **`mar/2016` (`+1,08 °C`, El Niño 2015–16)** e **`nov/2026` (`+1,02 °C`, `29,18 °C`, 30/30 dias ≥32 °C, Super El Niño 2026)**. |
| **3** | El Niño coincidiu com temperaturas acima da média em Fortaleza? | **Sim, com efeito modesto na média global e forte com defasagem:** `ONI` correlaciona-se positivamente com a anomalia térmica local (`r = +0,183, p = 0,030` em lag 0), subindo para **`r = +0,346 (p = 0,00003)` em lag 3**. A diferença média El Niño vs La Niña é `+0,20 °C`. |
| **4** | Existe relação estatística entre temperatura e interesse por ar-condicionado? | **Sim, robusta e altamente significativa:** `r = +0,526` (nível), `r = +0,470` (dessazonalizado/sem tendência) e **`r = +0,536 (p < 0,0001)` na A305 pura (`n=99`)**. No modelo OLS-HAC (`R² = 0,894`), `+1 °C` de anomalia associa-se a **`+13,7%`** na busca (`p = 0,00002`). |
| **5** | Quais meses apresentam maior procura? | **Novembro** lidera nas buscas do Google Trends (`BR-CE`; menor em **julho**); **dezembro** lidera no volume da PMC Eletrodomésticos Ceará (menor em **fevereiro**). A janela de pico vai de **outubro a janeiro**. |
| **6** | O aumento da temperatura antecede o aumento da procura? | **A temperatura local age no mesmo mês (`lag 0`, `r = +0,470`), caindo em `lag 1` (`r = +0,098`).** Porém, o **índice oceânico `ONI` antecede a procura em 2 meses (`lag 2: r = +0,511, rho = +0,529, p < 0,0001`)**. |
| **7** | Existe diferença na demanda entre El Niño, La Niña e neutralidade? | **Sim, para busca específica (`BR-CE`):** El Niño fica **`+5,93%`** acima da tendência sazonal contra **`-8,53%`** em La Niña (**`+14,5 p.p.`**, `Kruskal-Wallis p < 0,0001`; `HAC El Niño vs Neutro p = 0,031`). Na PMC agregada (`Eletrodomésticos CE`), a diferença não é estatisticamente significativa (`p = 0,752`). |
| **8** | Os preços aumentaram durante os episódios de El Niño? | **Não de forma uniforme:** houve repique real no El Niño **2023–2024** (`+6,5%` reais na RMF), mas a maior inflação mensal média em `2020–2026` ocorreu na **La Niña 2020–2022 (`+1,11% a.m.`)** por choque cambial/pandêmico, enquanto em **2025–2026** o excesso de estoques derrubou os preços nominais (`Kruskal-Wallis p = 0,343`). |
| **9** | Os aumentos de preços foram superiores à inflação geral? | **Não.** Entre `2020-01` e `2026-11` na RM Fortaleza, `IPCA Ar-condicionado` acumulou **`+31,26%`** contra **`+48,40%`** do `IPCA Geral` (**`-11,55%` em termos reais**). No Brasil (`2015–2026`), `+52,82%` vs `+88,17%` (`-18,79%` reais). |
| **10** | Existe associação entre crescimento da procura e elevação dos preços? | **Depende do horizonte e dos controles de oferta:** no mês isolado (`MoM`), não há relação (`r = +0,050, p = 0,651`). No acumulado 12m, controlando Selic, inflação geral e pandemia (`P1`, `R² = 0,628`), o choque de busca tem sinal **positivo e significativo (`β = +0,126, p = 0,028`)**, mas superado por ciclos de oferta/estoque e repasse cambial (`câmbio lag 3: r = +0,410, p = 0,0003`). |
| **11** | Os preços apresentam comportamento sazonal? | **Sim (moderado):** na RM Fortaleza (`2020–2026`), **outubro** concentra a maior alta mensal média (pré-calor extremo/pré-Black Friday) e **maio–junho** concentram as maiores quedas médias (fim da quadra chuvosa/desova de estoque). |
| **12** | Há diferenças entre aparelhos convencionais e inverter? | **Na demanda de busca (`BR-CE`, `2020–2026`):** `Inverter` domina **`97,3%`** do interesse comparativo contra `2,7%` de `Convencional`. *Limitação:* não há série pública histórica de **preços** separada por tecnologia. |
| **13** | Aparelhos de 9.000, 12.000 e 18.000 BTUs têm comportamentos distintos? | **Na demanda de busca (`BR-CE`, `2020–2026`):** **`9.000 BTUs` (`50,5%`)** e **`12.000 BTUs` (`40,4%`)** concentram **`90,9%`** das buscas, enquanto `18.000 BTUs` representa nicho (`9,1%`). *Limitação:* sem série pública de preços por BTU. |
| **14** | Quais períodos representam as melhores oportunidades comerciais? | Pré-temporada (**set–out**) para captura de demanda antes da ruptura, e pico (**nov–jan**) para volume e combos com instalação; **mai–jun** para liquidação de giro/estoque. |
| **15** | É possível identificar antecipadamente períodos de maior procura? | **Sim, com 2–3 meses de antecedência via `NOAA ONI`** (`r = +0,511` em `lag 2`) e modelos `SARIMA` (`MAPE = 6,62%`) / `SARIMAX` (`MAPE = 7,71%`, superando Naive `8,08%`). |
| **16** | Como o varejo pode usar informações climáticas na gestão? | Acionando gatilho de compra ZFM quando `ONI ≥ +0,5 °C` por 2 trimestres, calibrando estoque contra o ciclo produtivo da Eletros/Suframa e Selic (`-1,3%/p.p.`), e protegendo margens antes do repasse cambial de 90 dias. |

---

## 4. Fontes Utilizadas

Detalhamento completo de URLs, inventário auditado e granularidades em [`docs/sources.md`](docs/sources.md) e [`reports/results/phase1_inventory.csv`](reports/results/phase1_inventory.csv).

- **Clima e ENSO:** INMET Estação Automática `A305` (Fortaleza, 2015–2025), Open-Meteo / ECMWF ERA5 (2015–2026), NASA POWER MERRA-2 (2015–2026), NOAA NCEI GSOD `823980` (Aeroporto Pinto Martins SBFZ, validação cruzada) e NOAA CPC `ONI` (`1950`–`SON 2026`).
- **Demanda e Varejo:** Google Trends (`BR-CE` e `BR`, 8 termos individuais + 2 painéis comparativos), IBGE PMC (`SIDRA 8883` e `8880` — Ceará e Brasil até `out/2026`), Eletros/Suframa (produção e saída física ZFM `2022–06/2026`, contexto nacional).
- **Preços e Macroeconomia:** IBGE IPCA (`SIDRA 1419` e `7060` — RM Fortaleza e Brasil até `nov/2026`, incluindo subitem `3201002.Ar-condicionado`), IBGE PNAD Contínua (`SIDRA 5439` — renda real trimestral até `3T/2026`), IPEADATA OData4 (`USD/BRL` e `Selic` mensal) e IPECE (relatórios conjunturais do Ceará).

---

## 5. Tecnologias

`Python 3.14` · `Pandas` · `NumPy` · `PyArrow (Parquet)` · `Requests` · `PyPDF` · `SciPy` · `Statsmodels` · `Scikit-learn` · `Matplotlib` · `Seaborn` · `Plotly` · `Streamlit` · `Pytest`

---

## 6. Metodologia e Pipeline de Dados

Documentação completa em [`docs/methodology.md`](docs/methodology.md) e dicionário integral de variáveis em [`docs/data_dictionary.md`](docs/data_dictionary.md).

```text
EXTRAÇÃO (src/extraction/)
  └──► data/raw/ e data/external/ (dados brutos + metadata.json)
        │
        ▼
TRANSFORMAÇÃO (src/transformation/)
  └──► data/processed/ (base_mensal_consolidada.parquet/.csv — 143 meses x 174 colunas)
        │
        ▼
VALIDAÇÃO & TESTES (src/validation/ + tests/)
  └──► 11 regras de qualidade + 12 testes pytest (ETL + todas as 6 páginas do dashboard)
        │
        ▼
EDA & MODELAGEM (src/analysis/ + src/modeling/)
  └──► 15 gráficos executivos (reports/figures/) + resultados auditáveis (reports/results/)
        │
        ▼
DASHBOARD INTERATIVO (dashboard/app.py)
  └──► Streamlit + Plotly com filtros de período e fase ENSO
```

---

## 7. Principais Visualizações

### Destaque 2026: 2026 em Dois Atos no Ceará (Calor Extremo + El Niño → Busca Recorde)
![Impacto de 2026 no Ceará](reports/linkedin_2026/01_linkedin_2026_calor_vs_busca_ce.png)

### Evolução térmica e anomalias em Fortaleza sob episódios ENSO
![Evolução da temperatura e anomalias em Fortaleza](reports/figures/01_clima_evolucao_temperatura_enso.png)

### Interesse de pesquisa (`BR-CE` vs `BR`) e Varejo de Eletrodomésticos (`PMC Ceará`)
![Demanda Trends e PMC](reports/figures/04_demanda_trends_pmc_enso.png)

### Inflação acumulada de Ar-condicionado na RM Fortaleza vs IPCA Geral (2020–2026)
![IPCA Ar-condicionado RM Fortaleza](reports/figures/08_precos_ipca_fortaleza_acumulado.png)

### Correlações dessazonalizadas e análise de defasagem temporal (`ONI` antecede a procura em 2 meses)
![Correlações e defasagens](reports/figures/11_estatistica_correlacoes_defasagens.png)

### Validação Out-of-Sample (`2025–2026`) e Cenários Condicionais SARIMAX para 2027
![Backtest e cenários 2027](reports/figures/15_previsao_sarimax_validacao_e_cenarios_2027.png)

---

## 8. Conclusões

1. **O sinal climático sobre a demanda por ar-condicionado é forte, estável e antecipável:** tanto a temperatura local (`lag 0`) quanto o fenômeno ENSO (`ONI lag 2`) exercem efeito estatisticamente robusto sobre a procura no Ceará, mesmo controlando tendência secular, sazonalidade, renda, inflação, juros e pandemia (`R² = 0,894`, replicado na amostra pura da `A305`).
2. **Preços não seguem mecanicamente o calor — oferta industrial e câmbio dominam ciclos de preço:** ao contrário da intuição comum, o ar-condicionado ficou **`11,6%` mais barato em termos reais** na RM Fortaleza desde 2020. Quando a indústria da ZFM opera sem folga (como em 2023–2024), o choque de demanda eleva preços reais (`+6,5%`); quando há sobre-estocagem pós-boom (2025–2026), nem mesmo o recorde histórico de buscas de `nov/2026` impede queda nominal de preços.

---

## 9. Limitações

- **Sem dados públicos de vendas unitárias municipais de ar-condicionado em Fortaleza:** uso explícito de proxies (`Google Trends BR-CE`, `PMC Eletrodomésticos CE`, `Eletros/Suframa ZFM`).
- **Sem série histórica pública de preços nominais (R$) por SKU, BTU ou tecnologia:** preços analisados via `IPCA 3201002` (agregado por modelo); diferenças por BTU/tecnologia avaliadas apenas na dimensão de demanda de busca.
- **Quebra da POF no IPCA RM Fortaleza (`2020-01`):** subitem `Ar-condicionado` ausente em Fortaleza entre `2015–2019`.
- **Inoperância da estação `INMET A305` em `2024–2026`:** tratada com calibração documentada `ERA5`/`NASA POWER` e validada por sensibilidade na série pura.
- **Cenários de 2027 não são dados observados:** representam simulações condicionais `SARIMAX` sujeitas à incerteza climática e macroeconômica.

---

## 10. Como Executar o Projeto

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. (Opcional) Reexecutar extração ao vivo das fontes oficiais
python -m src.extraction.run_all
python -m src.extraction.build_inventory

# 3. Executar pipeline ETL e validações de qualidade
python -m src.transformation.consolidate
python -m src.validation.quality_checks

# 4. Executar Análise Exploratória (Fase 3) e Modelagem Estatística/Temporal (Fase 4)
python -m src.analysis.run_eda
python -m src.modeling.statistical_analysis
python -m src.modeling.econometrics_forecast

# 5. Rodar suíte completa de testes automatizados (ETL + Dashboard)
pytest -v

# 6. Iniciar o Dashboard Executivo interativo
streamlit run dashboard/app.py
```
