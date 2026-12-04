"""ADK entry point for Challenge 3: Custom MCP + Google Developer Knowledge MCP."""

if __package__:
    from .agents.root_agent import create_root_agent
else:
    from agents.root_agent import create_root_agent

root_agent = create_root_agent()
agent = root_agent
