import os
import pytest
from unittest.mock import patch, MagicMock


def test_get_client_returns_client_with_env_vars():
    """Client is created using environment variables."""
    with patch.dict(os.environ, {
        "OPENREVIEW_USERNAME": "test@example.com",
        "OPENREVIEW_PASSWORD": "testpass",
        "OPENREVIEW_BASEURL": "https://api2.openreview.net",
    }):
        with patch("openreview.api.OpenReviewClient") as MockClient:
            mock_instance = MagicMock()
            mock_instance.profile = MagicMock()
            mock_instance.profile.id = "~Test_User1"
            MockClient.return_value = mock_instance

            from openreview_mcp.auth import get_client, reset_client
            reset_client()  # Clear any cached client
            client = get_client()
            MockClient.assert_called_once_with(
                baseurl="https://api2.openreview.net",
                username="test@example.com",
                password="testpass",
            )
            assert client is mock_instance


def test_get_client_raises_without_credentials():
    """Error raised when credentials are missing."""
    with patch.dict(os.environ, {}, clear=True):
        for key in ["OPENREVIEW_USERNAME", "OPENREVIEW_PASSWORD", "OPENREVIEW_BASEURL"]:
            os.environ.pop(key, None)

        from openreview_mcp.auth import get_client, reset_client
        reset_client()

        with pytest.raises(ValueError, match="OPENREVIEW_USERNAME"):
            get_client()
