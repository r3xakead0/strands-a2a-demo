"""Centralized AWS and Amazon Bedrock configuration.

Credentials are resolved by Boto3's standard provider chain. This module never
accepts or persists access keys directly; local development should select an
AWS CLI/SSO profile with ``AWS_PROFILE``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping

import boto3
from botocore.config import Config
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    CredentialRetrievalError,
    NoCredentialsError,
    PartialCredentialsError,
    ProfileNotFound,
    SSOError,
    TokenRetrievalError,
)
from strands.models import BedrockModel

__all__ = [
    "AwsConfigurationError",
    "AwsIdentity",
    "AwsSettings",
    "create_bedrock_model",
    "create_boto_session",
    "load_aws_settings",
    "validate_aws_session",
]


DEFAULT_AWS_REGION = "us-east-1"
DEFAULT_MODEL_ID = "global.anthropic.claude-sonnet-4-6"
DEFAULT_MAX_TOKENS = 2048


class AwsConfigurationError(RuntimeError):
    """An actionable AWS authentication or configuration error."""


@dataclass(frozen=True)
class AwsSettings:
    """Runtime settings that are safe to log (they contain no credentials)."""

    profile_name: str | None
    region_name: str
    model_id: str
    max_tokens: int


@dataclass(frozen=True)
class AwsIdentity:
    """Non-secret identity details returned by STS."""

    account_id: str
    arn: str


def load_aws_settings(environ: Mapping[str, str] | None = None) -> AwsSettings:
    """Load profile, region, and model settings from environment variables."""

    values = os.environ if environ is None else environ
    profile_name = values.get("AWS_PROFILE") or values.get("AWS_DEFAULT_PROFILE") or None
    region_name = (
        values.get("AWS_DEFAULT_REGION")
        or values.get("AWS_REGION")
        or DEFAULT_AWS_REGION
    )
    model_id = values.get("BEDROCK_MODEL_ID", DEFAULT_MODEL_ID)

    raw_max_tokens = values.get("BEDROCK_MAX_TOKENS", str(DEFAULT_MAX_TOKENS))
    try:
        max_tokens = int(raw_max_tokens)
    except ValueError as exc:
        raise AwsConfigurationError("BEDROCK_MAX_TOKENS must be an integer.") from exc
    if max_tokens <= 0:
        raise AwsConfigurationError("BEDROCK_MAX_TOKENS must be greater than zero.")

    return AwsSettings(
        profile_name=profile_name,
        region_name=region_name,
        model_id=model_id,
        max_tokens=max_tokens,
    )


def _profile_label(settings: AwsSettings) -> str:
    return settings.profile_name or "default"


def create_boto_session(settings: AwsSettings | None = None) -> boto3.Session:
    """Create a Boto3 session without embedding credentials in application code."""

    settings = settings or load_aws_settings()
    try:
        return boto3.Session(
            profile_name=settings.profile_name,
            region_name=settings.region_name,
        )
    except ProfileNotFound as exc:
        raise AwsConfigurationError(
            f"AWS profile '{_profile_label(settings)}' does not exist. "
            "Run 'aws configure list-profiles' and set AWS_PROFILE to a valid profile."
        ) from exc


def _authentication_error(settings: AwsSettings, detail: str | None = None) -> AwsConfigurationError:
    profile = _profile_label(settings)
    message = (
        f"AWS authentication failed for profile '{profile}'. "
        "Select a valid profile with AWS_PROFILE. If it uses IAM Identity Center, run "
        f"'aws sso login --profile {profile}', then verify with "
        f"'aws sts get-caller-identity --profile {profile} --region {settings.region_name}'."
    )
    if detail:
        message = f"{message} AWS reported: {detail}"
    return AwsConfigurationError(message)


def validate_aws_session(
    session: boto3.Session,
    settings: AwsSettings | None = None,
) -> AwsIdentity:
    """Validate credentials with a read-only STS call and return the caller identity."""

    settings = settings or load_aws_settings()
    try:
        response = session.client(
            "sts",
            config=Config(retries={"max_attempts": 3, "mode": "adaptive"}),
        ).get_caller_identity()
    except (NoCredentialsError, PartialCredentialsError) as exc:
        raise AwsConfigurationError(
            f"No usable AWS credentials were found for profile '{_profile_label(settings)}'. "
            "Set AWS_PROFILE to an SSO profile and run 'aws sso login --profile <profile>'."
        ) from exc
    except (CredentialRetrievalError, TokenRetrievalError, SSOError) as exc:
        raise _authentication_error(settings, str(exc)) from exc
    except ClientError as exc:
        error = exc.response.get("Error", {})
        code = error.get("Code", "ClientError")
        detail = error.get("Message")
        if code in {
            "ExpiredToken",
            "ExpiredTokenException",
            "InvalidClientTokenId",
            "UnrecognizedClientException",
        }:
            raise _authentication_error(settings, f"{code}: {detail}") from exc
        raise AwsConfigurationError(
            f"Unable to validate AWS identity for profile '{_profile_label(settings)}': "
            f"{code}: {detail}"
        ) from exc
    except BotoCoreError as exc:
        raise AwsConfigurationError(
            f"Unable to load AWS credentials for profile '{_profile_label(settings)}': {exc}"
        ) from exc

    return AwsIdentity(account_id=response["Account"], arn=response["Arn"])


def create_bedrock_model(
    settings: AwsSettings | None = None,
    *,
    session: boto3.Session | None = None,
) -> BedrockModel:
    """Create the Strands Bedrock model with explicit quota and retry settings."""

    settings = settings or load_aws_settings()
    session = session or create_boto_session(settings)
    return BedrockModel(
        boto_session=session,
        boto_client_config=Config(
            retries={"max_attempts": 5, "mode": "adaptive"},
        ),
        model_id=settings.model_id,
        max_tokens=settings.max_tokens,
    )

