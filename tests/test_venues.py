import pytest
from unittest.mock import patch, MagicMock
from openreview_mcp.tools.venues import list_venues


@pytest.fixture
def mock_client():
    client = MagicMock()
    client.profile = MagicMock()
    client.profile.id = "~Test_User1"
    return client


@pytest.mark.asyncio
async def test_list_venues_returns_reviewer_and_ac_roles(mock_client):
    reviewer_group = MagicMock()
    reviewer_group.id = "ICLR.cc/2025/Conference/Reviewers"
    ac_group = MagicMock()
    ac_group.id = "NeurIPS.cc/2025/Conference/Area_Chairs"
    sac_group = MagicMock()
    sac_group.id = "ICML.cc/2025/Conference/Senior_Area_Chairs"
    other_group = MagicMock()
    other_group.id = "ICLR.cc/2025/Conference/Submission1/Reviewers"

    mock_client.get_all_groups.return_value = [reviewer_group, ac_group, sac_group, other_group]

    with patch("openreview_mcp.tools.venues.get_client", return_value=mock_client):
        result = await list_venues()

    assert "ICLR.cc/2025/Conference" in result
    assert "Reviewer" in result
    assert "NeurIPS.cc/2025/Conference" in result
    assert "Area Chair" in result
    assert "ICML.cc/2025/Conference" in result
    assert "Senior Area Chair" in result


@pytest.mark.asyncio
async def test_list_venues_no_roles(mock_client):
    mock_client.get_all_groups.return_value = []
    with patch("openreview_mcp.tools.venues.get_client", return_value=mock_client):
        result = await list_venues()
    assert "No active" in result or "no venue" in result.lower()
