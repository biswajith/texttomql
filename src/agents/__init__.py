"""
Agents Module - SIMPLIFIED VERSION
==================================

NOTE: As part of the simplification plan, all complex agent functionality
has been moved to the core module. This module is retained for potential
future agent extensions but currently contains no active code.

Previous functionality:
- TextToMQLAgent (complex LangGraph-based agent) → Now: SimpleTextToMQL
- Conversation management → Removed (single-turn queries only)
- ReAct agents → Removed (direct LLM calls)

The simplified text-to-MQL functionality is now available in:
- src.core.simple_text_to_mql.SimpleTextToMQL
- src.core.query_engine.SimpleQueryEngine
"""

# This module intentionally left minimal as part of simplification
# All text-to-MQL functionality moved to src.core modules

__all__ = [
    # No exports - functionality moved to src.core.simple_text_to_mql
] 