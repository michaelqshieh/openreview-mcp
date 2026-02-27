"""Test that the server registers all expected tools."""


def test_server_has_correct_name():
    from openreview_mcp.server import mcp
    assert mcp.name == "openreview"


def test_server_imports_all_tool_modules():
    """All tool modules should import without error."""
    import openreview_mcp.tools.venues
    import openreview_mcp.tools.assignments
    import openreview_mcp.tools.submissions
    import openreview_mcp.tools.reviews
    import openreview_mcp.tools.meta_reviews
    import openreview_mcp.tools.discussion
    import openreview_mcp.tools.confirm
