# Fontes de Dados, URLs e Metodologia de Obtenção (Fase 1)

**Projeto:** Impacto do El Niño no mercado de ar-condicionado em Fortaleza: uma análise de demanda, preços e comportamento do consumidor (2015–2027)  
**Data do diagnóstico e coleta:** 12 de dezembro de 2026  
**Regra de horizonte temporal:** Apenas dados reais efetivamente observados até o último mês disponível em 2026 foram coletados. Nenhum dado de 2027 foi fabricado; o período futuro será tratado exclusivamente como cenário/previsão na Fase 4, caso os modelos atendam aos critérios estatísticos.

---

## 1. Inventário Consolidado das Fontes

| Fonte | Variável | Frequência | Período disponível | Granularidade | Situação |
|---|---|---|---|---|---|
| **INMET (Estação Automática A305)** | Temperatura (média, máx, mín), umidade relativa, precipitação | Horária | 2015-01 a 2025-01 (98 meses ≥90% válidos; falhas severas mai/2024–dez/2025; ausente em 2026) | Pontual — Fortaleza/CE (A305, `-3,8158; -38,5378`) | Parcialmente disponível |
| **NOAA NCEI GSOD (Estação 823980 — SBFZ)** | Temperatura média, máxima e mínima de superfície | Diária | 2015-01 a 2025-08 (127 meses com ≥25 dias; 2026 indisponível HTTP 404) | Pontual — Aeroporto Pinto Martins, Fortaleza/CE | Parcialmente disponível |
| **Open-Meteo Archive (ECMWF ERA5)** | Temperatura 2m (média, máx, mín), umidade relativa média, precipitação | Diária | 2015-01-01 a 2026-11-30 (4.352/4.352 dias — 100%) | Grade reanálise nas coordenadas da A305 (Fortaleza/CE) | Disponível |
| **NASA POWER (MERRA-2 / CERES)** | `T2M`, `T2M_MAX`, `T2M_MIN`, `RH2M`, `PRECTOTCORR` | Diária | 2015-01-01 a 2026-11-30 (4.352/4.352 dias — 100%) | Grade reanálise nas coordenadas da A305 (Fortaleza/CE) | Disponível |
| **NOAA CPC — Oceanic Niño Index (ONI)** | Anomalia trimestral móvel de TSM na região Niño 3.4 e fases ENSO | Mensal (média trimestral móvel) | 1950-01 a 2026-10 (`SON 2026`); 142 meses em 2015–2026 | Global (Pacífico Equatorial — Niño 3.4) | Disponível |
| **IBGE — PMC (SIDRA Tabelas 8883 e 8880)** | Volume de vendas e receita nominal (2022=100, bruto e dessazonalizado) — Eletrodomésticos, Móveis e eletrodomésticos, Varejo total | Mensal | 2015-01 a 2026-10 (142 meses) | Estadual (Ceará `N3[23]`) e Nacional (Brasil `N1[1]`) | Disponível |
| **IBGE — IPCA Geral e Eletrodomésticos (SIDRA 1419 e 7060)** | Variação mensal, acumulada no ano, 12m e peso: Índice geral, Artigos de residência, Eletrodomésticos e equipamentos, Ventilador | Mensal | 2015-01 a 2026-11 (143 meses) | RM Fortaleza (`N7[2301]`) e Brasil (`N1[1]`) | Disponível |
| **IBGE — IPCA Subitem Ar-condicionado (`3201002`; SIDRA 1419 e 7060)** | Variação mensal, acumulada no ano, 12m e peso específico de `Ar-condicionado` | Mensal | RM Fortaleza: 2020-01 a 2026-11 (83 meses; ausente em 2015–2019). Brasil: 2015-01 a 2026-11 (143 meses) | RM Fortaleza (`N7[2301]`) e Brasil (`N1[1]`) | Parcialmente disponível |
| **Google Trends (API pública web)** | Índice relativo de busca (0–100): `ar condicionado`, `comprar`, `inverter`, `convencional`, `9000/12000/18000`, `instalação` | Mensal | 2015-01 a 2026-12 (144 meses; dez/2026 parcial) | Estadual (`BR-CE`) e Nacional (`BR`). Sem filtro temporal municipal para Fortaleza | Parcialmente disponível |
| **IBGE — PNAD Contínua Trimestral (SIDRA 5439)** | Rendimento médio mensal real habitual do trabalho principal (R$) | Trimestral | Ceará/BR: 2015T1–2026T3 (47/47). Fortaleza/RM: 39/47 (lacuna 2020T2–2022T1 na pandemia) | Fortaleza (`N6`), RM Fortaleza (`N7`), Ceará (`N3`), Brasil (`N1`) | Parcialmente disponível |
| **IPECE (Relatórios Conjunturais)** | PIB trimestral do Ceará, Conjuntura e Enfoque Econômico (Comércio Varejista, baseado na PMC-IBGE) | Trimestral / Irregular (PDFs) | Relatórios até 2T/2026 (PIB/Conjuntura) e 3T/2025 (Varejo); sem API ou CSV/XLSX contínuo | Estadual (Ceará) | Parcialmente disponível |
| **Eletros / Suframa (Relatórios 1S/2026)** | Produção e saída física mensal da ZFM (AC Split `NCM 8415.10.11`, AC Janela `8415.10.19`, condensadoras/evaporadoras) e vendas semestrais da indústria | Mensal (ZFM 2022–06/2026) e Semestral (2022–1S/2026) em PDF | 2022-01 a 2026-06 (54 meses em PDF) | Nacional (ZFM / indústria brasileira) | Parcialmente disponível |
| **IPEADATA (API OData4 — Macro)** | Câmbio comercial USD/BRL venda (média mensal `BM12_ERV12`) e Selic mensal (`BM12_TJOVER12`) | Mensal | 2015-01 a 2026-11 (USD/BRL) e 2026-12 (Selic) | Nacional (Brasil) | Disponível |
| **Preços praticados pelo varejo (Mercado Livre, Buscapé, Zoom, PROCON)** | Preços nominais históricos (R$) por marca, modelo, BTU (`9k/12k/18k`) e tecnologia (`inverter` vs `convencional`) | — | Indisponível em série histórica pública 2015–2026 | SKU / Varejo local | Indisponível |

---

## 2. Detalhamento Técnico por Fonte, URLs e Metodologia de Extração

### 2.1. INMET — Dados Meteorológicos de Fortaleza (`A305`) e Fontes Complementares
- **Script:** `src/extraction/inmet.py` e `src/extraction/ipece_eletros.py` (`extract_noaa_gsod_sbfz`)
- **URLs oficiais:**
  - Repositório anual INMET: `https://portal.inmet.gov.br/uploads/dadoshistoricos/{ano}.zip` (`2015` a `2026`)
  - Catálogo de estações INMET: `https://apitempo.inmet.gov.br/estacoes/T` (automáticas) e `/estacoes/M` (convencionais)
  - Complementar superfície (WMO `823980` — Aeroporto Pinto Martins / SBFZ): `https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{ano}/82398099999.csv`
  - Complementar reanálise ECMWF ERA5 (Open-Meteo): `https://archive-api.open-meteo.com/v1/archive`
  - Complementar reanálise NASA POWER (MERRA-2/CERES): `https://power.larc.nasa.gov/api/temporal/daily/point`
- **Metodologia de extração:** Como cada arquivo anual do INMET possui ~90–100 MB (cerca de 1,2 GB no total) e o servidor oficial suporta `Accept-Ranges: bytes` (HTTP `206`), implementou-se leitura remota seletiva do diretório central ZIP (`HTTPRangeFile`), extraindo exclusivamente os CSVs horários da estação `A305 — FORTALEZA` sem desperdício de banda.
- **Diagnóstico de continuidade da A305 (achado crítico):**
  - Coordenadas oficiais no cabeçalho: `-3,81583333; -38,53777777`, altitude `29,55 m` (fundação `2003-02-18`).
  - Entre `2015-01` e `2025-12` (132 meses): **98 meses** têm ≥90% das horas válidas, **2 meses** entre 80–90%, **32 meses** têm <80% (com **15 meses com 0%** de registros: mar–abr/2019, set–out/2024 e fev–dez/2025).
  - Em **`2026.zip`**, a estação **A305 deixou de constar** (apenas 14 estações do CE presentes), e também não consta mais como operante em `apitempo.inmet.gov.br/estacoes/T`. A estação convencional `82397` (Fortaleza) tampouco consta em `/estacoes/M` (apenas Morada Nova `82588` e Quixeramobim `82586`).
- **Validação cruzada prévia (98 meses completos ≥90% da A305):**
  - **NOAA GSOD SBFZ (Aeroporto Pinto Martins):** `r = 0,8991`, viés `+0,224 °C`, RMSE `0,353 °C` (127 meses válidos até `2025-08`; aposentada pelo NCEI em 2026).
  - **Open-Meteo ERA5 (ECMWF):** `r = 0,9309` (temperatura), viés `-0,653 °C`, RMSE `0,698 °C`; umidade `r = 0,9519`; precipitação `r = 0,9221` (100% contínua até `2026-11-30`).
  - **NASA POWER (MERRA-2):** `r = 0,8797` (temperatura), viés `-0,410 °C`, RMSE `0,747 °C`; umidade `r = 0,9545`; precipitação `r = 0,9699` (100% contínua até `2026-11-30`).
- **Decisão metodológica para a Fase 2 (ETL):** Preservar a série bruta da `A305` em colunas próprias e construir uma série climática contínua documentada (`2015-01` a `2026-11`) com correção de viés calibrada nos 98 meses completos, sempre acompanhada de flag explícita de origem (`inmet_a305`, `gsod_calibrado` ou `era5_calibrado`).

### 2.2. NOAA CPC — Oceanic Niño Index (ONI)
- **Script:** `src/extraction/noaa_oni.py`
- **URLs oficiais:**
  - Dados brutos: `https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt`
  - Documentação metodológica: `https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php`
- **Cobertura:** `1950-01` (`DJF 1950`) até **`2026-10` (`SON 2026`, anomalia = `+2,73 °C`)** — 142 meses em 2015–2026.
- **Regra oficial de classificação ENSO:** Aplicada sobre a série completa (1950–2026) antes do recorte para evitar truncamento nas bordas: episódio de **El Niño** exige ≥5 médias trimestrais móveis sobrepostas consecutivas com `ONI ≥ +0,5 °C`; **La Niña** exige ≥5 consecutivas com `ONI ≤ -0,5 °C`; demais meses são **Neutro**. Resultado preliminar em 2015–2026/10: **50 meses El Niño**, **30 meses La Niña**, **62 meses Neutro**.

### 2.3. IBGE — Pesquisa Mensal de Comércio (PMC)
- **Script:** `src/extraction/ibge_sidra.py` (`extract_ibge_pmc`)
- **API oficial SIDRA v3:**
  - `Tabela 8883`: `https://servicodados.ibge.gov.br/api/v3/agregados/8883/metadados`
  - `Tabela 8880`: `https://servicodados.ibge.gov.br/api/v3/agregados/8880/metadados`
- **Variáveis coletadas (`2015-01` a `2026-10`, 142 meses):**
  - Número-índice (`2022 = 100`), número-índice com ajuste sazonal, variação `M/M-12 (%)` e acumulado 12 meses (`%`);
  - Tipos: **Volume de vendas** (`56736`) e **Receita nominal** (`56735`);
  - Atividades: **`31556` (Eletrodomésticos — desagregação mais próxima)**, **`2759` (Móveis e eletrodomésticos)** e **Varejo restrito total (`8880`)**;
  - Localidades: **Ceará (`N3[23]`)** e **Brasil (`N1[1]`)**.
- **Limitação explícita:** Recorte estadual (Ceará) e setorial agregado (inclui refrigeradores, lavadoras, fogões, climatizadores etc.). **Nunca será atribuído exclusivamente a Fortaleza nem tratado como vendas unitárias de ar-condicionado.**

### 2.4. IBGE — IPCA (RM Fortaleza e Brasil)
- **Script:** `src/extraction/ibge_sidra.py` (`extract_ibge_ipca`)
- **API oficial SIDRA v3:**
  - `Tabela 1419` (POF 2008–2009): `2015-01` a `2019-12` (60 meses)
  - `Tabela 7060` (POF 2017–2018): `2020-01` a `2026-11` (83 meses)
- **Categorias coletadas (`Classificação 315`) para RM Fortaleza (`N7[2301]`) e Brasil (`N1[1]`):**
  - `7169` — Índice geral (`2015-01` a `2026-11`: 143/143 meses em Fortaleza e Brasil);
  - `7486` — `3.Artigos de residência` (143/143 meses);
  - `7522` — `3201.Eletrodomésticos e equipamentos` (143/143 meses);
  - `12434` — **`3201002.Ar-condicionado`**: **Brasil = 143/143 meses (`2015-01` a `2026-11`)**; **RM Fortaleza = 83/83 meses em `2020-01` a `2026-11` (`Tabela 7060`) e 0/60 meses em `2015-01` a `2019-12` (`Tabela 1419`)**, pois o subitem só passou a integrar a cesta da RM Fortaleza na atualização da POF 2017–2018;
  - `7530` — `3201013.Ventilador` (143/143 meses — bem substituto térmico para contraste!).

### 2.5. Google Trends
- **Script:** `src/extraction/google_trends.py`
- **URL oficial:** `https://trends.google.com/trends/api/explore` e `/trends/api/widgetdata/multiline`
- **Achado metodológico sobre grafia e granularidade:**
  - **Granularidade:** No Brasil, o Google Trends oferece filtro temporal até o nível estadual (`BR-CE`), não disponibilizando filtro temporal municipal para Fortaleza.
  - **Grafia:** Testes empíricos mostraram que termos com hífen (`ar-condicionado 12000 btus`) apresentam forte esparsidade em `BR-CE` (apenas 39/144 meses não nulos; `18000 btus` apenas 1/144), enquanto a grafia natural adotada por consumidores brasileiros sem hífen (`ar condicionado`, `ar condicionado inverter`, `ar condicionado 9000`, `ar condicionado 12000`, `instalação ar condicionado`) atinge **143–144/144 meses não nulos** (`ar condicionado 18000`: 128/144).
  - Foram extraídas tanto séries individuais (0–100 por termo) quanto **dois painéis comparativos na mesma escala**: (i) `9000` vs `12000` vs `18000` e (ii) `inverter` vs `convencional`.
  - **Atenção:** Dezembro/2026 está marcado como `is_partial=True` (coleta em 12/12/2026) e será excluído ou sinalizado nas modelagens mensais fechadas.

### 2.6. IBGE — PNAD Contínua Trimestral (Renda) e IPECE
- **Script:** `src/extraction/ibge_sidra.py` (`extract_ibge_pnad_renda`) e `src/extraction/ipece_eletros.py`
- **PNAD Contínua (`Tabela 5439`, variável `5932`):** Rendimento médio mensal real habitual do trabalho principal (`2015T1` a `2026T3`). Ceará e Brasil têm **47/47 trimestres contínuos**; Fortaleza (`N6[2304400]`) e RM Fortaleza (`N7[2301]`) têm **39/47 trimestres** (lacuna oficial do IBGE em `2020T2–2022T1` por restrição da coleta telefônica na pandemia).
- **IPECE (`https://www.ipece.ce.gov.br/`):** Publica relatórios conjunturais em PDF (`APRESENTACAO_PIB_2o_TRIM_2026_IPECE.pdf`, `IPECE_CONJUNTURA_2_trim2026.pdf`, `Enfoque_Economico_N307_011225.pdf`), sem API aberta nem planilhas históricas mensais. Auditoria do Enfoque Econômico nº 307 confirmou que seus números de comércio varejista derivam diretamente da PMC-IBGE (já obtida integralmente via SIDRA).

### 2.7. Eletros / Suframa (Contexto Nacional de Produção e Vendas)
- **Script:** `src/extraction/ipece_eletros.py`
- **Relatórios oficiais baixados (`https://eletros.org.br/`):**
  - `Relatorio-de-Vendas-Eletros_Semestral_ate-1oSemestre-2026.pdf`: Variação semestral de vendas da indústria ao varejo nacional em Ar-Condicionado (`1S23: +16%`, `1S24: +88%`, `1S25: +18%`, `1S26: -11%`).
  - `Relatorio-de-Producao-ZFM_Semestral_1oS_2026_site.pdf`: Tabelas mensais completas (fonte Suframa) de **produção e saída física da Zona Franca de Manaus** de **`2022-01` a `2026-06`** para AC Split System (`NCM 8415.10.11`), AC Janela (`8415.10.19`), Condensadoras (`8415.90.20`) e Evaporadoras (`8415.90.10`).
- **Uso metodológico:** Exclusivamente como contexto nacional de oferta, produção industrial e ciclos de estoque — nunca como vendas locais de Fortaleza.

### 2.8. IPEADATA — Controles Macroeconômicos (Câmbio e Selic)
- **Script:** `src/extraction/ipeadata_macro.py`
- **API OData4:** `http://www.ipeadata.gov.br/api/odata4/ValoresSerie(...)`
- **Séries coletadas:** Câmbio comercial USD/BRL venda média mensal (`BM12_ERV12`, até `2026-11`) e Selic mensal (`BM12_TJOVER12`, até `2026-12`). Fundamentais para controlar custos de compressores/insumos importados e condições de financiamento de bens duráveis na análise de preços e demanda (Seção 9).

### 2.9. Preços Praticados pelo Varejo (Seção 3.8) — Diagnóstico de Indisponibilidade
- **Verificações realizadas respeitando os Termos de Uso:**
  - **API Mercado Livre (`api.mercadolibre.com/sites/MLB/search`):** Retornou `HTTP 403 Forbidden` (exige autenticação OAuth de app registrado) e, mesmo autenticada, retorna apenas anúncios *vigentes*, não oferecendo série histórica 2015–2026.
  - **Comparadores comerciais (Buscapé / Zoom):** Exibem históricos curtos (40 dias a 6–12 meses) em páginas dinâmicas sem API histórica aberta e sob termos de uso restritivos a scraping automatizado.
  - **PROCON Fortaleza / DECON-CE:** Realizam pesquisas pontuais (ex.: Black Friday), sem base aberta contínua de preços mensais de ar-condicionado para 2015–2026.
  - **PNCP (`pncp.gov.br/api/consulta/v1`):** API pública funcional (`HTTP 200`), mas cobre contratações públicas (licitações a partir da Lei 14.133/2021), cuja dinâmica de preços, especificações e prazos difere substancialmente do varejo ao consumidor final.
- **Conclusão metodológica:** Não existe fonte pública aberta que forneça preços nominais históricos (R$) de varejo em Fortaleza entre 2015 e 2026 desagregados por marca, BTU (`9.000`, `12.000`, `18.000`) e tecnologia (`inverter` vs `convencional`). Não se deve fabricar preços nem retroprojetar preços atuais. A análise oficial de preços utilizará o **IPCA Subitem `3201002.Ar-condicionado` da RM Fortaleza (`2020-01` a `2026-11`) e Brasil (`2015-01` a `2026-11`)**, complementado pelo IPCA de Eletrodomésticos e Ventilador (RM Fortaleza `2015–2026`).

---

## 3. Variáveis Definidas para a Base Analítica Mensal

| Grupo | Variáveis | Origem | Recorte / Proxy |
|---|---|---|---|
| **ENSO** | `oni`, `fase_enso` | NOAA CPC | Oficial global (Pacífico Equatorial) |
| **Clima Fortaleza** | `temp_media`, `temp_max`, `temp_min`, `umidade_media`, `precipitacao`, `anomalia_temperatura`, `dias_calor`, `fonte_clima` | INMET A305 + GSOD SBFZ / ERA5 / NASA POWER (calibrado) | Pontual Fortaleza (com rastreabilidade de lacunas da A305) |
| **Demanda (Busca)** | `interesse_ar`, `interesse_comprar`, `interesse_inverter`, `interesse_convencional`, `interesse_9000`, `interesse_12000`, `interesse_18000`, `interesse_instalacao` | Google Trends (`BR-CE` e `BR`) | Proxy de interesse estadual (CE); não é venda efetiva |
| **Demanda (Varejo)** | `volume_eletro_ce`, `receita_eletro_ce`, `volume_mov_eletro_ce`, `volume_varejo_ce` (+ equivalentes BR) | IBGE PMC (`8883` e `8880`) | Proxy estadual (Ceará) de eletrodomésticos |
| **Preços (Oficial)** | `ipca_geral_rmf`, `ipca_eletro_rmf`, `ipca_ar_rmf` (`2020+`), `ipca_ventilador_rmf`, `ipca_ar_br` (`2015+`) (+ índices acumulados base `2020-01=100`) | IBGE IPCA (`1419` e `7060`) | Índice oficial de preços na RM Fortaleza e Brasil |
| **Controles Macro / Renda** | `renda_real_ce` (trimestral -> mensalizado com flag), `renda_real_fortaleza` (com lacuna 2020T2–2022T1), `cambio_usd_brl`, `selic_mensal` | IBGE PNAD (`5439`) e IPEADATA | Renda local/estadual, câmbio e juros |
| **Oferta Nacional (Contexto)** | `zfm_producao_split`, `zfm_saida_split`, `zfm_producao_janela` (`2022-01` a `2026-06`) | Eletros / Suframa | Contexto nacional de oferta industrial (análise complementar) |

---

## 4. Lacunas Identificadas e Impacto nas Perguntas de Negócio

1. **Ausência de vendas unitárias de ar-condicionado em Fortaleza:** Não há base pública de volume físico vendido por município. Usaremos triangulação explícita entre **Google Trends (`BR-CE`)** (intenção de busca específica do produto), **PMC-IBGE (`Ceará — Eletrodomésticos`)** (volume/receita oficial do varejo estadual) e **Eletros/Suframa** (oferta nacional 2022–2026).
2. **Ausência de preços nominais históricos por BTU e tecnologia (Perguntas 12 e 13):** Impossibilita comparar *preços* históricos entre inverter vs convencional ou entre 9.000, 12.000 e 18.000 BTUs em Fortaleza. As Perguntas 12 e 13 serão respondidas **na dimensão de demanda/interesse de busca** (via painéis comparativos do Google Trends em `BR-CE`), registrando formalmente a indisponibilidade de preços por SKU.
3. **Quebra da cesta do IPCA em Fortaleza (`2015–2019` vs `2020–2026`):** O subitem específico `3201002.Ar-condicionado` só existe na RM Fortaleza a partir de `2020-01`. Assim, o El Niño de 2015–2016 não possui IPCA específico de ar-condicionado para Fortaleza (apenas para o Brasil e para Eletrodomésticos em Fortaleza), enquanto os episódios de 2023–2024 e 2026 possuem medição oficial direta na RM Fortaleza.
4. **Degradação e descontinuidade da estação INMET `A305` em 2024–2026:** A estação operou com falhas críticas a partir de mai/2024, ficou praticamente zerada em 2025 (1,8% de registros) e foi removida de `2026.zip`. Sem a complementação calibrada com GSOD/ERA5/NASA POWER, perder-se-iam justamente os eventos de calor de 2024–2026.
5. **Granularidade do Google Trends (`BR-CE`) e lacuna pandêmica na PNAD Fortaleza (`2020T2–2022T1`):** Documentadas e tratadas sem preenchimento arbitrário.
