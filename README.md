# Strands A2A Expense Demo

[English](README.md) | [Español](README.ES.md) | [Português](README.PT.md)

An educational multi-agent application that demonstrates agent-to-agent (A2A) communication with the Strands Agents SDK and Amazon Bedrock. An `ExpenseReporter` agent delegates financial analysis to an independent `FinanceHelper` agent, which exposes its capabilities through an A2A server and uses deterministic tools for all monetary calculations.

## Architecture

```mermaid
flowchart LR
    user["User / sample expenses"] --> reporter["ExpenseReporter<br/>Amazon Bedrock"]
    reporter <-->|"A2A / HTTP"| finance["FinanceHelper<br/>Amazon Bedrock"]
    finance --> tools["Deterministic financial tools<br/>Parse transactions<br/>Calculate totals<br/>Group by category<br/>Identify patterns"]
    reporter --> report["Final expense report"]
```

The request flow is:

1. `ExpenseReporter` receives the expense lines.
2. Its `analyze_expenses` tool calls `FinanceHelper` over A2A.
3. `FinanceHelper` uses `analyze_expense_data` to parse and calculate the results.
4. The structured analysis returns over A2A.
5. `ExpenseReporter` turns that analysis into a concise report.

Each A2A conversation receives an isolated `FinanceHelper` agent through `agent_factory`. Both agents use Amazon Bedrock for model inference, while totals and category values are calculated with Python `Decimal` rather than by the model.

## Features

- A2A Agent Card discovery and HTTP communication.
- Separate reporter and finance agents.
- Decimal-safe totals rounded to two places.
- Deterministic expense categories and spending patterns.
- Centralized AWS profile, region, model, retry, and token configuration.
- Early AWS identity validation with actionable authentication errors.
- Unit and local A2A integration tests that use fake models and consume no Bedrock tokens.

## Requirements

- Python 3.10 or later. The project is currently verified with Python 3.15.2.
- An AWS account with Amazon Bedrock model access.
- AWS credentials available through the standard Boto3 credential chain. IAM Identity Center (AWS SSO) is recommended for local development.
- Permission to invoke the selected model or inference profile:
  - `bedrock:InvokeModel`
  - `bedrock:InvokeModelWithResponseStream`

The direct Python dependencies are pinned in `pyproject.toml`.

| Dependency | Version | Purpose |
| --- | ---: | --- |
| `strands-agents[a2a]` | 1.70.0 | Agents, Bedrock model provider, and A2A integration |
| `a2a-sdk` | 0.3.26 | A2A types, transport, and Agent Card support |
| `boto3` | 1.45.1 | AWS sessions and service clients |
| `botocore` | 1.45.1 | Credential errors and retry configuration |

## Installation

From the repository root, create a virtual environment and install the demo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

## AWS authentication

List the configured profiles and authenticate with a profile that has access to Amazon Bedrock. Replace `my-sso-profile` with the appropriate profile name:

```bash
aws configure list-profiles

aws sso login --profile my-sso-profile
aws sts get-caller-identity --profile my-sso-profile

export AWS_PROFILE=my-sso-profile
export AWS_DEFAULT_REGION=us-east-1
export BEDROCK_MODEL_ID=global.amazon.ergo-1.0
```

Validate the selected identity and inference profile without invoking the model:

```bash
aws sts get-caller-identity \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION"

aws bedrock list-inference-profiles \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION" \
  --query "inferenceProfileSummaries[?inferenceProfileId=='$BEDROCK_MODEL_ID']"
```

The demo uses the global inference profile for Amazon Ergo 1.0. Set `BEDROCK_MODEL_ID=us.amazon.ergo-1.0` to route inference within the United States from a supported source region. [Amazon Ergo 1.0 model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html)

The application never accepts, stores, or prints access keys. `aws_config.py` delegates credential resolution to Boto3, validates the caller with AWS STS, and then creates the Bedrock model.

## Browse Bedrock models

### List providers in `us-east-1`

```bash
aws bedrock list-foundation-models \
  --region us-east-1 \
  --query 'modelSummaries[*].providerName' \
  --output text | tr '\t' '\n' | sort -u
```

### List Amazon models

```bash
aws bedrock list-foundation-models \
  --by-provider Amazon \
  --region us-east-1 \
  --query 'modelSummaries[*].{ID:modelId,Name:modelName,Status:modelLifecycle.status}' \
  --output table
```

Replace `Amazon` with another provider from the first command. To use Ergo, select an inference profile ID with `list-inference-profiles`. The model catalog lists foundation model IDs such as `amazon.ergo-1.0`. [AWS CLI reference](https://docs.aws.amazon.com/cli/latest/reference/bedrock/list-foundation-models.html)

## Configuration

The repository includes `.env.example` as a reference. The application does **not** load `.env` files automatically; export the variables in the shell or source your own environment file before starting each process.

| Variable | Default | Description |
| --- | --- | --- |
| `AWS_PROFILE` | Boto3 default chain | AWS CLI/SSO profile. `AWS_DEFAULT_PROFILE` is also supported. |
| `AWS_DEFAULT_REGION` | `us-east-1` | AWS region. `AWS_REGION` is used when this variable is absent. |
| `BEDROCK_MODEL_ID` | `global.amazon.ergo-1.0` | Bedrock model or inference profile ID. |
| `BEDROCK_MAX_TOKENS` | `8192` | Positive integer limiting output, including reasoning tokens. [Ergo token guidance](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0-coding-tools.html) |
| `FINANCE_AGENT_HOST` | `127.0.0.1` | Finance server bind address. |
| `FINANCE_AGENT_PORT` | `9001` | Finance server port. |
| `FINANCE_AGENT_URL` | `http://127.0.0.1:9001` | Finance endpoint used by `ExpenseReporter`. |
| `FINANCE_AGENT_PUBLIC_URL` | Derived from host and port | Public URL advertised in the Agent Card. Set it when the external address differs from the bind address. |

To use a local environment file:

```bash
cp .env.example .env
# Edit .env with your profile and model settings.
set -a
source .env
set +a
```

## Running the demo

Keep the virtual environment active and make the AWS variables available in both terminals.

Terminal 1 — start `FinanceHelper`:

```bash
python -m strands_a2a_demo.finance_agent
```

Its Agent Card is available at:

```bash
curl http://127.0.0.1:9001/.well-known/agent-card.json
```

Terminal 2 — run `ExpenseReporter`:

```bash
python -m strands_a2a_demo.reporter_agent
```

The original launchers, `python finance_agent.py` and `python reporter_agent.py`, also work after installation.

The reporter sends these built-in sample transactions:

```text
Coffee: 5.50
Uber: 25.00
Restaurant: 40.00
Groceries: 65.00
```

The exact prose is model-generated, but the financial tools produce a total of `135.50`, with the following category totals:

| Category | Total |
| --- | ---: |
| Food & Dining | 45.50 |
| Transport | 25.00 |
| Groceries | 65.00 |

## Accepted expense format

`FinanceHelper` parses one transaction per line in `Name: amount` format. A leading list marker and dollar sign are optional, and either a period or comma can be used as the decimal separator:

```text
Coffee: 5.50
- Taxi: $12.00
* Market: 32,40
```

The current deterministic categorization rules recognize transport, groceries, and food/dining keywords. All other transaction names are assigned to `Other`. Lines that do not match the expected format are ignored; the request fails if no valid expense is found.

## Tests

Run the complete test suite with:

```bash
python -m unittest discover -s tests -v
```

The tests do not require AWS credentials and do not call Amazon Bedrock. They cover:

- AWS environment parsing, authentication errors, and Bedrock model configuration.
- Expense parsing, decimal-safe totals, categories, and pattern detection.
- Agent construction and tool registration.
- Agent Card availability and A2A discovery.
- An end-to-end local HTTP exchange between `ExpenseReporter` and `FinanceHelper`.

## Troubleshooting

### `InvalidClientTokenId`, `ExpiredToken`, or `UnrecognizedClientException`

The selected credentials are invalid or expired. Reauthenticate and verify the same profile used by the application:

```bash
aws sso login --profile "$AWS_PROFILE"
aws sts get-caller-identity \
  --profile "$AWS_PROFILE" \
  --region "$AWS_DEFAULT_REGION"
```

If `AWS_PROFILE` is not set, Boto3 may select credentials from the `default` profile or another provider in its credential chain.

### The inference profile query returns no result

Confirm that `BEDROCK_MODEL_ID` is available in `AWS_DEFAULT_REGION`, that model access is enabled for the account, and that the selected profile belongs to the intended AWS account.

### `ExpenseReporter` cannot reach `FinanceHelper`

Start `python -m strands_a2a_demo.finance_agent` first, check the Agent Card URL with `curl`, and ensure `FINANCE_AGENT_URL` matches the server host and port.

### `BEDROCK_MAX_TOKENS must be an integer`

Set `BEDROCK_MAX_TOKENS` to a positive whole number, for example `8192`.

## Project structure

```text
.
├── .agents/skills/python-project-structure/
├── src/strands_a2a_demo/
│   ├── __init__.py
│   ├── aws_config.py          # AWS identity and Bedrock model configuration
│   ├── finance_agent.py       # FinanceHelper agent and A2A server
│   ├── financial_tools.py     # Deterministic parsing and calculations
│   └── reporter_agent.py      # ExpenseReporter agent and A2A client
├── finance_agent.py           # Compatibility launchers
├── reporter_agent.py
├── pyproject.toml
├── tests/
│   ├── fakes.py               # Token-free model doubles
│   ├── test_a2a_integration.py
│   ├── test_aws_config.py
│   ├── test_finance_agent.py
│   ├── test_financial_tools.py
│   └── test_reporter_agent.py
├── .env.example
├── README.md                  # English
├── README.ES.md               # Spanish
├── README.PT.md               # Portuguese
└── requirements.txt
```

## Current scope

This repository focuses on validating the two-agent A2A path with Amazon Bedrock. MCP, DataAgent, Docker packaging, and AWS infrastructure deployment are intentionally outside the current implementation.
