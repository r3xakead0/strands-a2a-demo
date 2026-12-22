# Demo de gastos con Strands A2A

[English](README.md) | [Español](README.ES.md) | [Português](README.PT.md)

Una aplicación educativa multiagente que demuestra la comunicación agente a agente (A2A) con Strands Agents SDK y Amazon Bedrock. Un agente `ExpenseReporter` delega el análisis financiero a un agente independiente llamado `FinanceHelper`, que expone sus capacidades mediante un servidor A2A y utiliza herramientas deterministas para todos los cálculos monetarios.

## Arquitectura

```mermaid
flowchart LR
    usuario["Usuario / gastos de ejemplo"] --> reporter["ExpenseReporter<br/>Amazon Bedrock"]
    reporter <-->|"A2A / HTTP"| finance["FinanceHelper<br/>Amazon Bedrock"]
    finance --> herramientas["Herramientas financieras deterministas<br/>Interpretar transacciones<br/>Calcular totales<br/>Agrupar por categoría<br/>Identificar patrones"]
    reporter --> informe["Informe final de gastos"]
```

El flujo de una solicitud es:

1. `ExpenseReporter` recibe las líneas de gastos.
2. Su herramienta `analyze_expenses` llama a `FinanceHelper` mediante A2A.
3. `FinanceHelper` usa `analyze_expense_data` para interpretar y calcular los resultados.
4. El análisis estructurado regresa mediante A2A.
5. `ExpenseReporter` convierte el análisis en un informe conciso.

Cada conversación A2A recibe un agente `FinanceHelper` aislado mediante `agent_factory`. Ambos agentes usan Amazon Bedrock para la inferencia del modelo, mientras que los totales y valores por categoría se calculan con `Decimal` de Python y no con el modelo.

## Funcionalidades

- Descubrimiento mediante Agent Card y comunicación HTTP con A2A.
- Agentes separados para generación de informes y análisis financiero.
- Totales seguros con decimales y redondeados a dos posiciones.
- Categorías de gastos y patrones de consumo deterministas.
- Configuración centralizada de perfil AWS, región, modelo, reintentos y tokens.
- Validación temprana de la identidad AWS con errores de autenticación accionables.
- Pruebas unitarias y de integración A2A local con modelos simulados que no consumen tokens de Bedrock.

## Requisitos

- Python 3.10 o posterior. El proyecto está verificado actualmente con Python 3.15.2.
- Una cuenta AWS con acceso a modelos de Amazon Bedrock.
- Credenciales AWS disponibles mediante la cadena estándar de credenciales de Boto3. Se recomienda IAM Identity Center (AWS SSO) para desarrollo local.
- Permiso para invocar el modelo o perfil de inferencia seleccionado:
  - `bedrock:InvokeModel`
  - `bedrock:InvokeModelWithResponseStream`

Las versiones de las dependencias directas de Python se definen en `pyproject.toml`.

| Dependencia | Versión | Propósito |
| --- | ---: | --- |
| `strands-agents[a2a]` | 1.70.0 | Agentes, proveedor de modelos Bedrock e integración A2A |
| `a2a-sdk` | 0.3.26 | Tipos, transporte y Agent Card de A2A |
| `boto3` | 1.45.1 | Sesiones AWS y clientes de servicios |
| `botocore` | 1.45.1 | Errores de credenciales y configuración de reintentos |

## Instalación

Desde la raíz del repositorio, crea un entorno virtual e instala la demo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

En Windows PowerShell, activa el entorno con:

```powershell
.venv\Scripts\Activate.ps1
```

## Autenticación con AWS

Lista los perfiles configurados y autentícate con uno que tenga acceso a Amazon Bedrock. Reemplaza `my-sso-profile` por el nombre del perfil correspondiente:

```bash
aws configure list-profiles

aws sso login --profile my-sso-profile
aws sts get-caller-identity --profile my-sso-profile

export AWS_PROFILE=my-sso-profile
export AWS_DEFAULT_REGION=us-east-1
export BEDROCK_MODEL_ID=global.amazon.ergo-1.0
```

Valida la identidad y el perfil de inferencia seleccionados sin invocar el modelo:

```bash
aws sts get-caller-identity \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION"

aws bedrock list-inference-profiles \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION" \
  --query "inferenceProfileSummaries[?inferenceProfileId=='$BEDROCK_MODEL_ID']"
```

La demo usa el perfil de inferencia global de Amazon Ergo 1.0. Configura `BEDROCK_MODEL_ID=us.amazon.ergo-1.0` para enrutar la inferencia dentro de Estados Unidos desde una región de origen compatible. [Ficha de Amazon Ergo 1.0](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html)

La aplicación nunca acepta, almacena ni imprime claves de acceso. `aws_config.py` delega la resolución de credenciales a Boto3, valida la identidad con AWS STS y después crea el modelo de Bedrock.

## Consultar modelos de Bedrock

### Listar proveedores en `us-east-1`

```bash
aws bedrock list-foundation-models \
  --region us-east-1 \
  --query 'modelSummaries[*].providerName' \
  --output text | tr '\t' '\n' | sort -u
```

### Listar modelos de Amazon

```bash
aws bedrock list-foundation-models \
  --by-provider Amazon \
  --region us-east-1 \
  --query 'modelSummaries[*].{ID:modelId,Nombre:modelName,Estado:modelLifecycle.status}' \
  --output table
```

Cambia `Amazon` por otro proveedor del primer comando. Para usar Ergo, selecciona un ID de perfil de inferencia con `list-inference-profiles`. El catálogo muestra IDs de modelos base como `amazon.ergo-1.0`. [Referencia de AWS CLI](https://docs.aws.amazon.com/cli/latest/reference/bedrock/list-foundation-models.html)

## Configuración

El repositorio incluye `.env.example` como referencia. La aplicación **no** carga archivos `.env` automáticamente; exporta las variables en la terminal o carga tu propio archivo de entorno antes de iniciar cada proceso.

| Variable | Valor predeterminado | Descripción |
| --- | --- | --- |
| `AWS_PROFILE` | Cadena predeterminada de Boto3 | Perfil de AWS CLI/SSO. También se admite `AWS_DEFAULT_PROFILE`. |
| `AWS_DEFAULT_REGION` | `us-east-1` | Región AWS. Se usa `AWS_REGION` cuando esta variable no existe. |
| `BEDROCK_MODEL_ID` | `global.amazon.ergo-1.0` | ID del modelo o perfil de inferencia de Bedrock. |
| `BEDROCK_MAX_TOKENS` | `8192` | Entero positivo que limita la salida, incluidos los tokens de razonamiento. [Límite de tokens de Ergo](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0-coding-tools.html) |
| `FINANCE_AGENT_HOST` | `127.0.0.1` | Dirección de escucha del servidor financiero. |
| `FINANCE_AGENT_PORT` | `9001` | Puerto del servidor financiero. |
| `FINANCE_AGENT_URL` | `http://127.0.0.1:9001` | Endpoint financiero usado por `ExpenseReporter`. |
| `FINANCE_AGENT_PUBLIC_URL` | Derivada del host y puerto | URL pública anunciada en la Agent Card. Configúrala cuando la dirección externa sea distinta de la dirección de escucha. |

Para usar un archivo de entorno local:

```bash
cp .env.example .env
# Edita .env con la configuración de tu perfil y modelo.
set -a
source .env
set +a
```

## Ejecución de la demo

Mantén activo el entorno virtual y deja disponibles las variables AWS en ambas terminales.

Terminal 1 — inicia `FinanceHelper`:

```bash
python -m strands_a2a_demo.finance_agent
```

Su Agent Card queda disponible en:

```bash
curl http://127.0.0.1:9001/.well-known/agent-card.json
```

Terminal 2 — ejecuta `ExpenseReporter`:

```bash
python -m strands_a2a_demo.reporter_agent
```

Los comandos originales, `python finance_agent.py` y `python reporter_agent.py`, también funcionan después de la instalación.

El agente de informes envía estas transacciones de ejemplo incorporadas:

```text
Coffee: 5.50
Uber: 25.00
Restaurant: 40.00
Groceries: 65.00
```

El texto exacto es generado por el modelo, pero las herramientas financieras producen un total de `135.50` y los siguientes totales por categoría:

| Categoría | Total |
| --- | ---: |
| Food & Dining | 45.50 |
| Transport | 25.00 |
| Groceries | 65.00 |

## Formato de gastos aceptado

`FinanceHelper` interpreta una transacción por línea con el formato `Nombre: importe`. El marcador de lista inicial y el símbolo de dólar son opcionales; se admite tanto punto como coma decimal:

```text
Coffee: 5.50
- Taxi: $12.00
* Market: 32,40
```

Las reglas deterministas actuales reconocen palabras clave de transporte, supermercado y alimentación/restaurantes. Cualquier otro nombre de transacción se asigna a `Other`. Las líneas que no coinciden con el formato esperado se ignoran; la solicitud falla si no se encuentra ningún gasto válido.

## Pruebas

Ejecuta la suite completa con:

```bash
python -m unittest discover -s tests -v
```

Las pruebas no requieren credenciales AWS ni llaman a Amazon Bedrock. Cubren:

- Lectura del entorno AWS, errores de autenticación y configuración del modelo Bedrock.
- Interpretación de gastos, totales decimales, categorías y detección de patrones.
- Creación de agentes y registro de herramientas.
- Disponibilidad de la Agent Card y descubrimiento A2A.
- Un intercambio HTTP local de extremo a extremo entre `ExpenseReporter` y `FinanceHelper`.

## Solución de problemas

### `InvalidClientTokenId`, `ExpiredToken` o `UnrecognizedClientException`

Las credenciales seleccionadas no son válidas o han caducado. Autentícate de nuevo y verifica el mismo perfil que utiliza la aplicación:

```bash
aws sso login --profile "$AWS_PROFILE"
aws sts get-caller-identity \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION"
```

Si `AWS_PROFILE` no está definido, Boto3 puede seleccionar credenciales del perfil `default` o de otro proveedor de su cadena de credenciales.

### La consulta del perfil de inferencia no devuelve resultados

Confirma que `BEDROCK_MODEL_ID` esté disponible en `AWS_DEFAULT_REGION`, que el acceso al modelo esté habilitado para la cuenta y que el perfil seleccionado pertenezca a la cuenta AWS esperada.

### `ExpenseReporter` no puede comunicarse con `FinanceHelper`

Inicia primero `python -m strands_a2a_demo.finance_agent`, comprueba la URL de la Agent Card con `curl` y verifica que `FINANCE_AGENT_URL` coincida con el host y puerto del servidor.

### `BEDROCK_MAX_TOKENS must be an integer`

Configura `BEDROCK_MAX_TOKENS` con un entero positivo, por ejemplo `8192`.

## Estructura del proyecto

```text
.
├── .agents/skills/python-project-structure/
├── src/strands_a2a_demo/
│   ├── __init__.py
│   ├── aws_config.py          # Identidad AWS y configuración del modelo Bedrock
│   ├── finance_agent.py       # Agente FinanceHelper y servidor A2A
│   ├── financial_tools.py     # Interpretación y cálculos deterministas
│   └── reporter_agent.py      # Agente ExpenseReporter y cliente A2A
├── finance_agent.py           # Scripts de compatibilidad
├── reporter_agent.py
├── pyproject.toml
├── tests/
│   ├── fakes.py               # Modelos simulados sin consumo de tokens
│   ├── test_a2a_integration.py
│   ├── test_aws_config.py
│   ├── test_finance_agent.py
│   ├── test_financial_tools.py
│   └── test_reporter_agent.py
├── .env.example
├── README.md                  # Inglés
├── README.ES.md               # Español
├── README.PT.md               # Portugués
└── requirements.txt
```

## Alcance actual

Este repositorio se centra en validar la ruta A2A entre dos agentes con Amazon Bedrock. MCP, DataAgent, empaquetado con Docker y el despliegue de infraestructura AWS quedan intencionalmente fuera de la implementación actual.
