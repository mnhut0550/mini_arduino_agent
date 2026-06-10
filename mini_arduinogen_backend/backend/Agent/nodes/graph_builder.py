"""Build the LangGraph StateGraph."""
from langgraph.graph import StateGraph, END

from ..agent_state import AgentState

from .core_nodes import (
    reasoning_node,
    task_clarification_node,
    clarification_router,
    router_node,
    generate_code_node,
    validate_code_node,
    validate_router,
    analyze_code_node,
    create_revision_node,
    compile_node,
    response_node,
)
from .fix_nodes import (
    get_build_log_node,
    analyze_error_node,
    fix_code_node,
)
from .router_nodes import (
    compile_success_check_node,
    ask_device_selection_node,
    show_compile_error_node,
)


#// Build LangGraph StateGraph
#// Complete workflows:
def build_graph(checkpointer):

    workflow = StateGraph(AgentState)

    # Core nodes
    workflow.add_node("reasoning", reasoning_node)
    workflow.add_node("task_clarification", task_clarification_node)
    workflow.add_node("generate_code", generate_code_node)
    workflow.add_node("validate_code", validate_code_node)
    workflow.add_node("analyze_code", analyze_code_node)
    workflow.add_node("create_revision", create_revision_node)

    # Compile flow
    workflow.add_node("compile", compile_node)

    # Fix error flow
    workflow.add_node("get_build_log", get_build_log_node)
    workflow.add_node("analyze_error", analyze_error_node)
    workflow.add_node("fix_code", fix_code_node)

    # Upload/router flow nodes
    workflow.add_node("ask_device_selection", ask_device_selection_node)
    workflow.add_node("show_compile_error", show_compile_error_node)

    # Response node
    workflow.add_node("response", response_node)

    # Entry point
    workflow.set_entry_point("reasoning")

    # Routing from reasoning
    workflow.add_conditional_edges(
        "reasoning",
        router_node,
        {
            "task_clarification": "task_clarification",
            "compile_flow": "compile",
            "fix_flow": "get_build_log",
            "end": "response"
        }
    )

    # ======================================================
    # FLOW 1: CREATE CODE
    # ======================================================
    workflow.add_conditional_edges(
        "task_clarification",
        clarification_router,
        {
            "ask_user": "response",
            "continue": "generate_code"
        }
    )
    workflow.add_edge("generate_code", "validate_code")
    workflow.add_conditional_edges(
        "validate_code",
        validate_router,
        {
            "ok": "analyze_code",
            "retry": "generate_code"
        }
    )
    workflow.add_edge("analyze_code", "create_revision")
    workflow.add_edge("create_revision", "response")

    # ======================================================
    # FLOW 2: COMPILE
    # ======================================================
    workflow.add_conditional_edges(
        "compile",
        compile_success_check_node,
        {
            "success": "ask_device_selection",
            "failed": "show_compile_error"
        }
    )

    workflow.add_edge("ask_device_selection", "response")
    workflow.add_edge("show_compile_error", "response")

    # ======================================================
    # FLOW 3: FIX ERROR
    # ======================================================
    workflow.add_edge("get_build_log", "analyze_error")
    workflow.add_edge("analyze_error", "fix_code")
    workflow.add_edge("fix_code", "analyze_code")

    # ======================================================
    # END
    # ======================================================
    workflow.add_edge("response", END)

    app = workflow.compile(checkpointer=checkpointer)
    return app