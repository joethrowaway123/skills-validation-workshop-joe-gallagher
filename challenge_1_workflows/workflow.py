"""The 3-stage Coolness Verification workflow for Challenge 1."""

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
    """Creates the deterministic Research -> Validation -> Refinement pipeline.

    Data flows between stages through shared session state:
    1. research_agent  -> writes session.state['research_notes']
    2. validation_agent -> reads {research_notes}, writes session.state['validation_report']
    3. refinement_agent -> reads {research_notes} and {validation_report}, writes
       session.state['refined_output']
    """
    researcher = create_research_agent()
    validator = create_validation_agent()
    refiner = create_refinement_agent()

    workflow = SequentialAgent(
        name="research_pipeline",
        description=(
            "Deterministic 3-stage workflow for slang vibe checks: "
            "1) Research the proposed word, 2) Validate and score its coolness, "
            "3) Refine into the Bureau's official verdict."
        ),
        sub_agents=[researcher, validator, refiner],
    )

    return workflow


# Descriptive alias used by the themed documentation and demo output.
create_vibe_check_workflow = create_research_workflow
