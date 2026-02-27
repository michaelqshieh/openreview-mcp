"""MCP server setup and tool registration."""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("openreview")

# Tool modules imported below to trigger @mcp.tool() registration.
import openreview_mcp.tools.venues  # noqa: F401, E402
import openreview_mcp.tools.assignments  # noqa: F401, E402
import openreview_mcp.tools.submissions  # noqa: F401, E402
import openreview_mcp.tools.reviews  # noqa: F401, E402
import openreview_mcp.tools.meta_reviews  # noqa: F401, E402
import openreview_mcp.tools.discussion  # noqa: F401, E402
import openreview_mcp.tools.confirm  # noqa: F401, E402
