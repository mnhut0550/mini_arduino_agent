from typing import TypedDict, Annotated, Sequence, Dict, Any, List, Optional
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages




# ============================================================================
# STATE DEFINITION
# ============================================================================

class AgentState(TypedDict):
    """
    State ÄÆ°á»£c share giá»¯a táº¥t cáº£ nodes
    
    LangGraph sáº½ tá»± Äá»ng persist state nÃ y vÃ o checkpointer
    """
    # Messages (LangGraph built-in)
    messages: Annotated[Sequence[BaseMessage], add_messages]
    
    # User context
    user_id: str
    session_id: str
    message_id: Optional[str]
    
    # Intent & reasoning
    intent: str  # create_code, compile_code, fix_error, etc.
    confidence: float
    reasoning: str
    entities: Dict[str, Any]  # board, task, pins, device_id, etc.
    
    # Workflow tracking
    current_step: str
    completed_steps: List[str]
    
    # Results from each step
    code: str
    revision_id: int
    revision_number: int
    target_board: str
    
    # Compile results
    compile_success: Optional[bool]
    build_log: str
    binary_size: float
    
    # Upload
    selected_device: str
    
    # Error handling
    error: str
    retry_count: int
    
    # Final response
    final_response: str
    just_generated: bool

    # Clarification
    needs_clarification: bool
    clarifications_needed: List[Dict[str, Any]]
