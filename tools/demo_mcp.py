from mcp.server import MCPServer


mcp = MCPServer("BridgeLLM Demo")


@mcp.tool()
def get_order_status(order_id: str) -> str:
    """Return the status of a demo order."""

    orders = {
        "A100": "shipped",
        "B200": "processing",
        "C300": "delivered",
    }

    return orders.get(order_id, "order not found")


if __name__ == "__main__":
    mcp.run()