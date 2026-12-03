"""Research, Validation, and Refinement workflow pipeline for Lab 1."""

from google.adk.agents.sequential_agent import SequentialAgent

try:
    from .agents.researcher import create_research_agent
    from .agents.validator import create_validation_agent
    from .agents.refiner import create_refinement_agent
except (ImportError, ValueError):
    from agents.researcher import create_research_agent
    from agents.validator import create_validation_agent
    from agents.refiner import create_refinement_agent


def create_research_workflow() -> SequentialAgent:
    """Creates a sequential workflow that executes Research -> Validation -> Refinement.

    Data flows between agents via shared session state:
    1. research_agent -> writes to session.state['research_notes']
    2. validation_agent -> reads session.state['research_notes'], writes to session.state['validation_report']
    3. refinement_agent -> reads both, writes final synthesis to session.state['refined_output']
    """
    researcher = create_research_agent()
    validator = create_validation_agent()
    refiner = create_refinement_agent()

    workflow = SequentialAgent(
        name="research_pipeline",
        description=(
            "Deterministic 3-stage workflow pipeline for deep inquiries: "
            "1) Researches the topic, 2) Validates facts and completeness, 3) Refines the final output."
        ),
        sub_agents=[researcher, validator, refiner],
    )

    return workflow
