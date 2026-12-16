# Strands A2A expense demo

Proyecto educativo con dos agentes Strands independientes:

```text
ExpenseReporter -- A2A --> FinanceHelper -- Amazon Bedrock
       |                         |
       +-- Amazon Bedrock        +-- herramientas financieras deterministas
```

La fase MCP/DataAgent queda deliberadamente pendiente hasta validar esta ruta A2A con una identidad AWS real.

## Auditoría del entorno

Versiones encontradas y comprobadas el 15 de diciembre de 2026:

| Componente | Versión instalada | Uso en esta fase |
| --- | ---: | --- |
| Python | 3.15.2 | Runtime local |
| strands-agents | 1.70.0 | Agentes, Bedrock y A2A |
| strands-agents-tools | 0.9.0 | Instalado, pero no requerido |
| a2a-sdk | 0.3.26 | Transporte y Agent Card |
| boto3 | 1.45.1 | Sesión AWS/Bedrock |
| botocore | 1.45.1 | Credenciales, reintentos y errores |
| mcp | 2.3.0 | Dependencia instalada; integración aplazada |

Las dependencias declaran Python `>=3.10`, y las APIs usadas fueron comprobadas contra las firmas instaladas. El servidor usa `agent_factory`, recomendado por Strands para aislar conversaciones; el modo anterior `A2AServer(agent=...)` está deprecado.

## Causa del error AWS

Sin `AWS_PROFILE`, Boto3 selecciona `default`. En este entorno, `default` carga claves estáticas desde `~/.aws/credentials`, y `sts:GetCallerIdentity` devuelve `InvalidClientTokenId`. Bedrock devuelve consecuentemente `UnrecognizedClientException`. Esto ocurre antes de ejecutar la comunicación A2A.

El proyecto no escribe ni imprime credenciales. `aws_config.py` selecciona el perfil y la región desde el entorno, valida la identidad con STS y crea `BedrockModel` con `max_tokens` explícito y reintentos adaptativos.

## Preparación

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Elige uno de tus perfiles IAM Identity Center y autentícate. Sustituye el nombre del ejemplo por el perfil correcto para la cuenta que tenga acceso a Bedrock:

```bash
aws sso login --profile my-sso-profile
export AWS_PROFILE=my-sso-profile
export AWS_DEFAULT_REGION=us-east-1
export BEDROCK_MODEL_ID=global.anthropic.claude-sonnet-4-6
```

Valida identidad y disponibilidad sin invocar el modelo:

```bash
aws sts get-caller-identity --profile "$AWS_PROFILE" --region "$AWS_DEFAULT_REGION"
aws bedrock list-inference-profiles \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION" \
  --query "inferenceProfileSummaries[?inferenceProfileId=='$BEDROCK_MODEL_ID']"
```

La identidad necesita `bedrock:InvokeModel` y `bedrock:InvokeModelWithResponseStream` sobre el modelo/perfil de inferencia utilizado. El prefijo `global.` permite enrutamiento fuera de una geografía fija; usa un perfil `us.` si necesitas residencia dentro de Estados Unidos y está disponible para el modelo.

## Ejecución

Terminal 1, servidor FinanceHelper:

```bash
python finance_agent.py
```

La Agent Card queda en:

```bash
curl http://127.0.0.1:9001/.well-known/agent-card.json
```

Terminal 2, ExpenseReporter:

```bash
python reporter_agent.py
```

Variables opcionales disponibles en `.env.example`:

- `FINANCE_AGENT_HOST` y `FINANCE_AGENT_PORT`: dirección de escucha.
- `FINANCE_AGENT_URL`: endpoint que consume ExpenseReporter.
- `FINANCE_AGENT_PUBLIC_URL`: URL pública anunciada en la Agent Card.
- `BEDROCK_MAX_TOKENS`: límite explícito de salida; predeterminado `2048`.

## Pruebas sin consumo de tokens

Todas las pruebas usan modelos simulados y no llaman a Amazon Bedrock:

```bash
python -m unittest discover -s tests -v
```

Las pruebas unitarias cubren configuración, parsing, totales, categorías y herramientas. `test_a2a_integration.py` levanta un servidor HTTP local, consulta la Agent Card, descubre FinanceHelper con `A2AAgent`, envía una solicitud A2A y ejecuta ExpenseReporter de extremo a extremo. El total esperado y verificado es `135.50`.

## Estructura actual

```text
.
├── aws_config.py
├── finance_agent.py
├── financial_tools.py
├── reporter_agent.py
├── tests/
│   ├── fakes.py
│   ├── test_a2a_integration.py
│   ├── test_aws_config.py
│   ├── test_finance_agent.py
│   ├── test_financial_tools.py
│   └── test_reporter_agent.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

No se añadió MCP, DataAgent, Docker ni infraestructura AWS en esta fase.

