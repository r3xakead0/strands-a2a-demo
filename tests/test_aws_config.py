import unittest
from unittest.mock import Mock, patch

from botocore.exceptions import ClientError

from strands_a2a_demo.aws_config import (
    AwsConfigurationError,
    AwsSettings,
    create_bedrock_model,
    load_aws_settings,
    validate_aws_session,
)


class AwsConfigTests(unittest.TestCase):
    def test_defaults_use_amazon_ergo_inference_profile(self):
        settings = load_aws_settings({})
        self.assertEqual(settings.model_id, "global.amazon.ergo-1.0")
        self.assertEqual(settings.max_tokens, 8192)

    def test_environment_selects_profile_region_and_model(self):
        settings = load_aws_settings(
            {
                "AWS_PROFILE": "demo-sso",
                "AWS_DEFAULT_REGION": "us-east-1",
                "BEDROCK_MODEL_ID": "global.example.model",
                "BEDROCK_MAX_TOKENS": "1024",
            }
        )

        self.assertEqual(settings.profile_name, "demo-sso")
        self.assertEqual(settings.region_name, "us-east-1")
        self.assertEqual(settings.model_id, "global.example.model")
        self.assertEqual(settings.max_tokens, 1024)

    def test_invalid_max_tokens_is_rejected(self):
        with self.assertRaisesRegex(AwsConfigurationError, "must be an integer"):
            load_aws_settings({"BEDROCK_MAX_TOKENS": "many"})

    def test_invalid_token_error_has_sso_recovery_command(self):
        error = ClientError(
            {
                "Error": {
                    "Code": "InvalidClientTokenId",
                    "Message": "The security token included in the request is invalid.",
                }
            },
            "GetCallerIdentity",
        )
        sts = Mock()
        sts.get_caller_identity.side_effect = error
        session = Mock()
        session.client.return_value = sts
        settings = AwsSettings("demo-sso", "us-east-1", "model", 1024)

        with self.assertRaises(AwsConfigurationError) as raised:
            validate_aws_session(session, settings)

        self.assertIn("aws sso login --profile demo-sso", str(raised.exception))
        self.assertNotIn("aws_access_key", str(raised.exception))

    @patch("strands_a2a_demo.aws_config.BedrockModel")
    def test_bedrock_model_uses_explicit_max_tokens(self, bedrock_model):
        settings = AwsSettings("demo-sso", "us-east-1", "global.example.model", 1536)
        session = Mock()

        create_bedrock_model(settings, session=session)

        kwargs = bedrock_model.call_args.kwargs
        self.assertIs(kwargs["boto_session"], session)
        self.assertEqual(kwargs["model_id"], "global.example.model")
        self.assertEqual(kwargs["max_tokens"], 1536)
        self.assertEqual(kwargs["boto_client_config"].retries["mode"], "adaptive")


if __name__ == "__main__":
    unittest.main()

