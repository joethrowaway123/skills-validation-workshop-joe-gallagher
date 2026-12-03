"""ADK function tools for Challenge 1: The Coolness Verification Bureau.

The tools are deliberately small and deterministic: no network calls, no API
keys, just a tiny "field dossier" registry of internet slang plus a state
writer for the human-in-the-loop feedback. This keeps the workshop demo fast,
repeatable, and easy to explain on a slide.
"""

from google.adk.tools import ToolContext

# Fictional field notes. Nothing here is a real linguistic authority -- the
# point of the challenge is the ADK architecture, not the slang scholarship.
_SLANG_DOSSIERS: dict[str, str] = {
    "skibidi": (
        "FIELD DOSSIER: SKIBIDI\n"
        "- Reported birth: 2023, on a video platform famous for toilets with heads.\n"
        "- Native habitat: short-form video captions and group chats after midnight.\n"
        "- Observed usage: an all-purpose filler ('that's so skibidi', 'skibidi rizz').\n"
        "- Coolness evidence: adopted ironically, then unironically, then by people who\n"
        "  were once judges. A full cultural lifecycle in about 18 months.\n"
        "- Cringe signals: 8 out of 10 adults asked said 'please stop'.\n"
        "- Cringe Index: 72/100. Preliminary lean: NOSTALGIC CRINGE."
    ),
    "rizz": (
        "FIELD DOSSIER: RIZZ\n"
        "- Reported birth: 2021-2022, evolved from 'charisma' via lottery-brain natural selection.\n"
        "- Native habitat: compliments, dating apps, and gym mirrors.\n"
        "- Observed usage: 'he has rizz' = charming; 'rizzler' = champion of charm.\n"
        "- Coolness evidence: short, flexible, and has a certified celebrity endorsement.\n"
        "- Cringe signals: anyone over 30 explaining it to a teenager.\n"
        "- Cringe Index: 31/100. Preliminary lean: STILL COOL-ISH."
    ),
    "gyatt": (
        "FIELD DOSSIER: GYATT\n"
        "- Reported birth: 2022, an exclamation that escaped a viral streamer clip.\n"
        "- Native habitat: reaction comments and the comment section of the comment section.\n"
        "- Observed usage: a one-word reaction of awe, usually shouted at a screen.\n"
        "- Coolness evidence: extremely efficient; three letters do the work of a paragraph.\n"
        "- Cringe signals: 11 out of 10 teachers asked for 'a real word instead'.\n"
        "- Cringe Index: 68/100. Preliminary lean: LOUD BUT AGING FAST."
    ),
    "fanum tax": (
        "FIELD DOSSIER: FANUM TAX\n"
        "- Reported birth: 2023, named after a streamer who quietly 'taxed' friends' food.\n"
        "- Native habitat: snack negotiations and cafeteria law.\n"
        "- Observed usage: 'he hit me with the fanum tax' = someone stole a bite.\n"
        "- Coolness evidence: genuinely funny, and everyone secretly knows the feeling.\n"
        "- Cringe signals: saying it out loud in a fine-dining restaurant.\n"
        "- Cringe Index: 44/100. Preliminary lean: SITUATIONALLY COOL."
    ),
    "sigma": (
        "FIELD DOSSIER: SIGMA\n"
        "- Reported birth: 2023, adopted by an online audience that very much likes the letter S.\n"
        "- Native habitat: motivational clips, gym mirrors, and wolf emoji.\n"
        "- Observed usage: 'sigma male' = lone-wolf archetype; often paired with a grind set.\n"
        "- Coolness evidence: instant credibility with anyone who owns a baseball cap.\n"
        "- Cringe signals: the phrase 'sigma grindset' appearing unironically in a calendar.\n"
        "- Cringe Index: 81/100. Preliminary lean: TERMINAL CRINGE."
    ),
    "touch grass": (
        "FIELD DOSSIER: TOUCH GRASS\n"
        "- Reported birth: 2019-2020, emerged as a gentle suggestion to log off.\n"
        "- Native habitat: reply sections, group chats, and concerned DMs.\n"
        "- Observed usage: 'bro, touch grass' = please go outside and reconsider.\n"
        "- Coolness evidence: timeless, practical, and cannot be cancelled by a firmware update.\n"
        "- Cringe signals: saying it while already outside, at a nature retreat.\n"
        "- Cringe Index: 18/100. Preliminary lean: PERMANENTLY COOL."
    ),
}


def _unknown_dossier(candidate: str) -> str:
    """Builds a fallback dossier for a word not yet in the registry."""
    return (
        f"FIELD DOSSIER: {candidate.upper()}\n"
        "- Reported birth: sometime between last Tuesday and the dawn of time.\n"
        "- Native habitat: group chats, comment sections, and one confused teacher.\n"
        "- Observed usage: not yet standardized; witnesses report confident shrugging.\n"
        "- Coolness evidence: zero verified sightings in the wild.\n"
        "- Cringe signals: extremely high when explained at length by an adult.\n"
        "- Cringe Index: 45/100 (provisional). Preliminary lean: UNDER REVIEW."
    )


def look_up_slang(word: str, tool_context: ToolContext) -> str:
    """Looks up a user-proposed slang word in the Bureau's field dossier registry.

    Args:
        word: The candidate 'cool kid' word or phrase to investigate.
        tool_context: ADK tool context used to record the candidate word and the
            search history in shared session state.

    Returns:
        A short field dossier with origin, usage, coolness evidence, and cringe signals.
    """
    candidate = (word or "").strip().strip('"').strip("'").strip().lower()
    if not candidate:
        candidate = "mystery-word"

    history = list(tool_context.state.get("search_history", []))
    history.append(candidate)
    tool_context.state["search_history"] = history
    tool_context.state["slang_word"] = candidate

    return _SLANG_DOSSIERS.get(candidate, _unknown_dossier(candidate))


def record_feedback(
    is_adequate: bool,
    comments: str,
    tool_context: ToolContext,
) -> str:
    """Records the human's verdict on whether the generated verdict is adequate.

    Args:
        is_adequate: True when the user is happy with the verdict, False otherwise.
        comments: The user's free-text notes or requested changes.
        tool_context: ADK tool context used to save feedback into session state.

    Returns:
        A confirmation message that the vibe check was logged to session state.
    """
    feedback_record = {
        "is_adequate": is_adequate,
        "comments": comments,
        "status": "APPROVED" if is_adequate else "NEEDS_REVISION",
    }
    tool_context.state["human_feedback"] = feedback_record
    tool_context.state["feedback_status"] = feedback_record["status"]

    return (
        f"Vibe check logged: Adequate={is_adequate}, "
        f"Status={feedback_record['status']}, Comments='{comments}'"
    )
