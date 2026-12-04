"""ADK entry point for Challenge 4: Cymbal Retail Customer Service & Evaluation."""

if __package__:
    from .agents.customer_service_agent import create_customer_service_agent
else:
    from agents.customer_service_agent import create_customer_service_agent

root_agent = create_customer_service_agent()
agent = root_agent
