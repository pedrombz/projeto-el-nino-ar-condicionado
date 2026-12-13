# Política de Segurança (`SECURITY.md`)

## Práticas de Segurança Adotadas neste Repositório

1. **Zero credenciais ou segredos no código-fonte:**
   - Todas as fontes utilizadas são APIs ou repositórios **públicos e abertos** (`INMET`, `NOAA CPC`, `NOAA NCEI`, `Open-Meteo ERA5`, `NASA POWER`, `IBGE SIDRA v3`, `IPEADATA OData4`, `Eletros`, `IPECE`, `Google Trends`).
   - Nenhuma chave de API, token, senha ou arquivo `.env` / `.streamlit/secrets.toml` é versionado (bloqueados no `.gitignore`).
2. **Privacidade e portabilidade:**
   - Todos os scripts utilizam caminhos relativos derivados de `Path(__file__)`, sem exposição de caminhos locais pessoais ou dados privados/PII.
   - Os dados analisados são estritamente agregados em nível meteorológico, estadual, metropolitano ou nacional — **sem dados pessoais identificáveis (LGPD compliant)**.
3. **Coleta ética e conformidade:**
   - Os scripts respeitam termos de uso públicos, incluem pausas entre requisições (`rate-limit friendly`) e não contornam mecanismos de proteção, autenticação ou paywalls (fontes restritas como a API autenticada do Mercado Livre ou histórico proprietário de comparadores foram documentadas como indisponíveis em vez de raspadas indevidamente).
4. **Execução segura do Dashboard (`dashboard/app.py`):**
   - O dashboard em Streamlit lê exclusivamente arquivos locais pré-validados em `data/processed/` e `reports/results/`, sem renderização de HTML/JS não confiável (`unsafe_allow_html` não utilizado) e sem escrita em banco externo.

## Como Reportar Vulnerabilidades ou Problemas de Segurança

Caso identifique qualquer vulnerabilidade de dependência, vazamento acidental de informações ou falha de segurança:

- **Preferencialmente:** abra um *Private Vulnerability Report* (GitHub Security Advisory) na aba **Security** deste repositório.
- **Alternativamente:** abra uma *Issue* descrevendo o problema de forma responsável (sem expor detalhes exploráveis sensíveis).
