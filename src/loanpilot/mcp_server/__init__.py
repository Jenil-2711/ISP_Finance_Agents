"""LoanPilot's tools as an MCP server: one standard plug for every tool (the workshop's "USB, not a drawer of chargers").

server.py       builds the server from the same tool registry the agents and the web app use
demo_client.py  a small client that calls those same tools through MCP (our product code sharing the tools)
__main__.py     `python -m loanpilot.mcp_server` starts the server on stdio (what Claude Code and Claude Desktop use)

Only read-only tools are offered. Values only the person can give (a lender's fee, an expected return) are
not tools, and nothing here can approve, decide or move money. See docs/mcp/ for the server card and how to connect.
"""
