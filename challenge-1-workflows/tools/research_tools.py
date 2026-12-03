"""Tools for research and feedback management in Lab 1."""

from google.adk.tools import ToolContext


def search_knowledge_base(query: str, tool_context: ToolContext) -> str:
    """Searches the knowledge base for verified facts, data, and technical specifications.

    Args:
        query: The search query to look up.
        tool_context: The tool execution context providing access to session state.

    Returns:
        Curated facts and verified reference material relevant to the query.
    """
    # Track search queries in session state
    search_history = tool_context.state.get("search_history", [])
    search_history.append(query)
    tool_context.state["search_history"] = search_history

    normalized = query.lower()

    if any(k in normalized for k in ["quantum", "qubit", "superposition"]):
        return (
            "Knowledge Base [Quantum Computing in Healthcare]:\n"
            "- Accelerates molecular simulation and drug discovery by modeling protein folding (e.g., simulating complex enzymes in hours vs months).\n"
            "- Optimizes genomic analysis and personalized radiotherapy beam planning via quantum annealing and variational quantum eigensolvers (VQE).\n"
            "- Current noisy intermediate-scale quantum (NISQ) devices require hybrid classical-quantum algorithms and error mitigation techniques.\n"
            "- Leading research institutions: Cleveland Clinic & IBM Quantum Hub, Wellcome Leap Quantum for Bio program."
        )
    elif any(k in normalized for k in ["mars", "space", "jwst", "telescope"]):
        return (
            "Knowledge Base [Space Science]:\n"
            "- James Webb Space Telescope (JWST) uses infrared sensors (NIRCam, MIRI) to observe high-redshift galaxies from early universe (z > 10).\n"
            "- Detected atmospheric signatures (carbon dioxide, methane, water vapor) on exoplanets such as WASP-39b and K2-18b.\n"
            "- Mars exploration missions (Perseverance rover, Ingenuity helicopter) confirmed ancient lacustrine (lake) environments in Jezero Crater and collected core samples."
        )
    elif any(k in normalized for k in ["adk", "agent", "multi-agent", "orchestration"]):
        return (
            "Knowledge Base [Google Agent Development Kit]:\n"
            "- ADK provides primitives for single agents, sequential workflows (SequentialAgent), graph workflows (Workflow), and multi-agent systems.\n"
            "- Inter-agent communication is coordinated via Root Agent routing, automatic delegation, and explicit handoffs (transfer_to_agent).\n"
            "- Session state persists conversation data and intermediate artifacts across multiple turns and sub-agents.\n"
            "- Human-in-the-loop (HITL) enables interactive verification and approval gates."
        )
    else:
        return (
            f"Knowledge Base [General Research on '{query}']:\n"
            f"- Topic analysis for '{query}' shows high industry interest with growing enterprise adoption.\n"
            "- Core principles emphasize scalability, robust error handling, automated verification, and human oversight.\n"
            "- Best practice recommends modular architecture with distinct separation of concerns and end-to-end evaluation."
        )


def record_feedback(
    is_adequate: bool,
    comments: str,
    tool_context: ToolContext,
) -> str:
    """Records the human user's assessment of whether the generated output is adequate.

    Args:
        is_adequate: Boolean indicating if the user considers the response adequate.
        comments: Optional suggestions, critiques, or specific feedback from the user.
        tool_context: The tool execution context providing access to session state.

    Returns:
        Confirmation message that feedback was logged to session state.
    """
    feedback_record = {
        "is_adequate": is_adequate,
        "comments": comments,
        "status": "APPROVED" if is_adequate else "NEEDS_REVISION",
    }
    tool_context.state["human_feedback"] = feedback_record
    tool_context.state["feedback_status"] = feedback_record["status"]

    return (
        f"Feedback recorded: Adequate={is_adequate}, Status={feedback_record['status']}, "
        f"Comments='{comments}'"
    )
