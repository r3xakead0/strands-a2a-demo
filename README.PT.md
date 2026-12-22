# Demo de despesas com Strands A2A

[English](README.md) | [Español](README.ES.md) | [Português](README.PT.md)

Uma aplicação multiagente educacional que demonstra a comunicação agente a agente (A2A) com o Strands Agents SDK e o Amazon Bedrock. Um agente `ExpenseReporter` delega a análise financeira a um agente independente chamado `FinanceHelper`, que expõe suas capacidades por meio de um servidor A2A e utiliza ferramentas determinísticas para todos os cálculos monetários.

## Arquitetura

```mermaid
flowchart LR
    usuario["Usuário / despesas de exemplo"] --> reporter["ExpenseReporter<br/>Amazon Bedrock"]
    reporter <-->|"A2A / HTTP"| finance["FinanceHelper<br/>Amazon Bedrock"]
    finance --> ferramentas["Ferramentas financeiras determinísticas<br/>Interpretar transações<br/>Calcular totais<br/>Agrupar por categoria<br/>Identificar padrões"]
    reporter --> relatorio["Relatório final de despesas"]
```

O fluxo de uma solicitação é:

1. O `ExpenseReporter` recebe as linhas de despesas.
2. Sua ferramenta `analyze_expenses` chama o `FinanceHelper` via A2A.
3. O `FinanceHelper` usa `analyze_expense_data` para interpretar e calcular os resultados.
4. A análise estruturada retorna via A2A.
5. O `ExpenseReporter` transforma a análise em um relatório conciso.

Cada conversa A2A recebe um agente `FinanceHelper` isolado por meio de `agent_factory`. Ambos os agentes usam o Amazon Bedrock para inferência do modelo, enquanto os totais e valores por categoria são calculados com o `Decimal` do Python, e não pelo modelo.

## Funcionalidades

- Descoberta por Agent Card e comunicação HTTP com A2A.
- Agentes separados para geração de relatórios e análise financeira.
- Totais seguros com decimais, arredondados para duas casas.
- Categorias de despesas e padrões de consumo determinísticos.
- Configuração centralizada de perfil AWS, região, modelo, novas tentativas e tokens.
- Validação antecipada da identidade AWS com erros de autenticação acionáveis.
- Testes unitários e de integração A2A local com modelos simulados que não consomem tokens do Bedrock.

## Requisitos

- Python 3.10 ou posterior. Atualmente, o projeto foi verificado com Python 3.15.2.
- Uma conta AWS com acesso a modelos do Amazon Bedrock.
- Credenciais AWS disponíveis por meio da cadeia de credenciais padrão do Boto3. O IAM Identity Center (AWS SSO) é recomendado para desenvolvimento local.
- Permissão para invocar o modelo ou perfil de inferência selecionado:
  - `bedrock:InvokeModel`
  - `bedrock:InvokeModelWithResponseStream`

As versões das dependências diretas do Python são definidas em `pyproject.toml`.

| Dependência | Versão | Finalidade |
| --- | ---: | --- |
| `strands-agents[a2a]` | 1.70.0 | Agentes, provedor de modelos Bedrock e integração A2A |
| `a2a-sdk` | 0.3.26 | Tipos, transporte e Agent Card do A2A |
| `boto3` | 1.45.1 | Sessões AWS e clientes de serviços |
| `botocore` | 1.45.1 | Erros de credenciais e configuração de novas tentativas |

## Instalação

A partir da raiz do repositório, crie um ambiente virtual e instale a demo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

No Windows PowerShell, ative o ambiente com:

```powershell
.venv\Scripts\Activate.ps1
```

## Autenticação na AWS

Liste os perfis configurados e autentique-se com um perfil que tenha acesso ao Amazon Bedrock. Substitua `my-sso-profile` pelo nome do perfil apropriado:

```bash
aws configure list-profiles

aws sso login --profile my-sso-profile
aws sts get-caller-identity --profile my-sso-profile

export AWS_PROFILE=my-sso-profile
export AWS_DEFAULT_REGION=us-east-1
export BEDROCK_MODEL_ID=global.amazon.ergo-1.0
```

Valide a identidade e o perfil de inferência selecionados sem invocar o modelo:

```bash
aws sts get-caller-identity \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION"

aws bedrock list-inference-profiles \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION" \
  --query "inferenceProfileSummaries[?inferenceProfileId=='$BEDROCK_MODEL_ID']"
```

A demo usa o perfil de inferência global do Amazon Ergo 1.0. Defina `BEDROCK_MODEL_ID=us.amazon.ergo-1.0` para direcionar a inferência dentro dos Estados Unidos a partir de uma região de origem compatível. [Ficha do Amazon Ergo 1.0](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html)

A aplicação nunca aceita, armazena ou imprime chaves de acesso. O `aws_config.py` delega a resolução de credenciais ao Boto3, valida a identidade com o AWS STS e depois cria o modelo do Bedrock.

## Consultar modelos do Bedrock

### Listar provedores em `us-east-1`

```bash
aws bedrock list-foundation-models \
  --region us-east-1 \
  --query 'modelSummaries[*].providerName' \
  --output text | tr '\t' '\n' | sort -u
```

### Listar modelos da Amazon

```bash
aws bedrock list-foundation-models \
  --by-provider Amazon \
  --region us-east-1 \
  --query 'modelSummaries[*].{ID:modelId,Nome:modelName,Estado:modelLifecycle.status}' \
  --output table
```

Substitua `Amazon` por outro provedor listado pelo primeiro comando. Para usar o Ergo, selecione um ID de perfil de inferência com `list-inference-profiles`. O catálogo mostra IDs de modelos base como `amazon.ergo-1.0`. [Referência da AWS CLI](https://docs.aws.amazon.com/cli/latest/reference/bedrock/list-foundation-models.html)

## Configuração

O repositório inclui o `.env.example` como referência. A aplicação **não** carrega arquivos `.env` automaticamente; exporte as variáveis no terminal ou carregue seu próprio arquivo de ambiente antes de iniciar cada processo.

| Variável | Valor padrão | Descrição |
| --- | --- | --- |
| `AWS_PROFILE` | Cadeia padrão do Boto3 | Perfil do AWS CLI/SSO. `AWS_DEFAULT_PROFILE` também é aceito. |
| `AWS_DEFAULT_REGION` | `us-east-1` | Região AWS. `AWS_REGION` é usada quando esta variável não existe. |
| `BEDROCK_MODEL_ID` | `global.amazon.ergo-1.0` | ID do modelo ou perfil de inferência do Bedrock. |
| `BEDROCK_MAX_TOKENS` | `8192` | Inteiro positivo que limita a saída, incluindo os tokens de raciocínio. [Limite de tokens do Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0-coding-tools.html) |
| `FINANCE_AGENT_HOST` | `127.0.0.1` | Endereço de escuta do servidor financeiro. |
| `FINANCE_AGENT_PORT` | `9001` | Porta do servidor financeiro. |
| `FINANCE_AGENT_URL` | `http://127.0.0.1:9001` | Endpoint financeiro usado pelo `ExpenseReporter`. |
| `FINANCE_AGENT_PUBLIC_URL` | Derivada do host e da porta | URL pública anunciada na Agent Card. Configure-a quando o endereço externo for diferente do endereço de escuta. |

Para usar um arquivo de ambiente local:

```bash
cp .env.example .env
# Edite .env com as configurações do seu perfil e modelo.
set -a
source .env
set +a
```

## Execução da demo

Mantenha o ambiente virtual ativo e disponibilize as variáveis AWS nos dois terminais.

Terminal 1 — inicie o `FinanceHelper`:

```bash
python -m strands_a2a_demo.finance_agent
```

Sua Agent Card fica disponível em:

```bash
curl http://127.0.0.1:9001/.well-known/agent-card.json
```

Terminal 2 — execute o `ExpenseReporter`:

```bash
python -m strands_a2a_demo.reporter_agent
```

Os comandos originais, `python finance_agent.py` e `python reporter_agent.py`, também funcionam após a instalação.

O agente de relatórios envia estas transações de exemplo incorporadas:

```text
Coffee: 5.50
Uber: 25.00
Restaurant: 40.00
Groceries: 65.00
```

O texto exato é gerado pelo modelo, mas as ferramentas financeiras produzem um total de `135.50`, com os seguintes totais por categoria:

| Categoria | Total |
| --- | ---: |
| Food & Dining | 45.50 |
| Transport | 25.00 |
| Groceries | 65.00 |

## Formato de despesas aceito

O `FinanceHelper` interpreta uma transação por linha no formato `Nome: valor`. O marcador de lista inicial e o símbolo de dólar são opcionais; tanto o ponto quanto a vírgula podem ser usados como separador decimal:

```text
Coffee: 5.50
- Taxi: $12.00
* Market: 32,40
```

As regras determinísticas atuais reconhecem palavras-chave de transporte, supermercado e alimentação/restaurantes. Qualquer outro nome de transação é atribuído a `Other`. As linhas que não correspondem ao formato esperado são ignoradas; a solicitação falha se nenhuma despesa válida for encontrada.

## Testes

Execute a suíte completa com:

```bash
python -m unittest discover -s tests -v
```

Os testes não exigem credenciais AWS e não chamam o Amazon Bedrock. Eles abrangem:

- Leitura do ambiente AWS, erros de autenticação e configuração do modelo Bedrock.
- Interpretação de despesas, totais decimais, categorias e detecção de padrões.
- Criação de agentes e registro de ferramentas.
- Disponibilidade da Agent Card e descoberta A2A.
- Uma troca HTTP local de ponta a ponta entre o `ExpenseReporter` e o `FinanceHelper`.

## Solução de problemas

### `InvalidClientTokenId`, `ExpiredToken` ou `UnrecognizedClientException`

As credenciais selecionadas são inválidas ou expiraram. Autentique-se novamente e verifique o mesmo perfil usado pela aplicação:

```bash
aws sso login --profile "$AWS_PROFILE"
aws sts get-caller-identity \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION"
```

Se `AWS_PROFILE` não estiver definido, o Boto3 poderá selecionar credenciais do perfil `default` ou de outro provedor em sua cadeia de credenciais.

### A consulta do perfil de inferência não retorna resultados

Confirme se `BEDROCK_MODEL_ID` está disponível em `AWS_DEFAULT_REGION`, se o acesso ao modelo está habilitado para a conta e se o perfil selecionado pertence à conta AWS esperada.

### O `ExpenseReporter` não consegue acessar o `FinanceHelper`

Inicie `python -m strands_a2a_demo.finance_agent` primeiro, verifique a URL da Agent Card com `curl` e confirme se `FINANCE_AGENT_URL` corresponde ao host e à porta do servidor.

### `BEDROCK_MAX_TOKENS must be an integer`

Defina `BEDROCK_MAX_TOKENS` como um número inteiro positivo, por exemplo, `8192`.

## Estrutura do projeto

```text
.
├── .agents/skills/python-project-structure/
├── src/strands_a2a_demo/
│   ├── __init__.py
│   ├── aws_config.py          # Identidade AWS e configuração do modelo Bedrock
│   ├── finance_agent.py       # Agente FinanceHelper e servidor A2A
│   ├── financial_tools.py     # Interpretação e cálculos determinísticos
│   └── reporter_agent.py      # Agente ExpenseReporter e cliente A2A
├── finance_agent.py           # Scripts de compatibilidade
├── reporter_agent.py
├── pyproject.toml
├── tests/
│   ├── fakes.py               # Modelos simulados sem consumo de tokens
│   ├── test_a2a_integration.py
│   ├── test_aws_config.py
│   ├── test_finance_agent.py
│   ├── test_financial_tools.py
│   └── test_reporter_agent.py
├── .env.example
├── README.md                  # Inglês
├── README.ES.md               # Espanhol
├── README.PT.md               # Português
└── requirements.txt
```

## Escopo atual

Este repositório se concentra na validação do caminho A2A entre dois agentes com o Amazon Bedrock. MCP, DataAgent, empacotamento com Docker e implantação de infraestrutura AWS estão intencionalmente fora da implementação atual.
