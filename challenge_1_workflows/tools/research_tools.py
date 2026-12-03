"""Backwards-compatible import path for the Challenge 1 tools.

The slang-verification tools now live in :mod:`slang_tools`. This thin shim
keeps older imports working for anyone following an earlier version of the lab.
"""

from .slang_tools import look_up_slang, record_feedback

# Old name -> new tool, so existing notebooks and scripts still import cleanly.
search_knowledge_base = look_up_slang

__all__ = ["look_up_slang", "record_feedback", "search_knowledge_base"]
