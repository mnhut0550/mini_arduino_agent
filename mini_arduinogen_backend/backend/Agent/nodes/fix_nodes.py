"""Fix error flow nodes."""
from langchain_openai import ChatOpenAI
import os

from ..agent_state import AgentState
from ..utils import debug_print
from ..agents import ErrorAnalyzerAgent, CodeFixerAgent


#// Node: Get build log from failed revision
def get_build_log_node(state: AgentState) -> AgentState:
    print("\n📋 Get Build Log Node")

    from backend.Server.core.models import SessionLocal
    from backend.Server.services.service_revision import get_revision_by_id

    revision_id = state.get("revision_id")

    if not revision_id:
        print("⚠️ No revision_id provided!")
        return {
            "error": "No revision_id to fetch build log",
            "build_log": "",
            "code": "",
            "completed_steps": state.get("completed_steps", []) + ["get_build_log"]
        }

    try:
        with SessionLocal() as db:
            revision = get_revision_by_id(db, revision_id)

            if not revision:
                print(f"⚠️ Revision {revision_id} not found in database!")
                return {
                    "error": f"Revision {revision_id} not found",
                    "build_log": "",
                    "code": "",
                    "completed_steps": state.get("completed_steps", []) + ["get_build_log"]
                }

            build_log = revision.build_log if hasattr(revision, 'build_log') else ""
            code_source = revision.code_source if hasattr(revision, 'code_source') else ""

            debug_print(f"✅ Retrieved revision {revision_id}")
            print(f"   - Build log: {len(build_log) if build_log else 0} chars")
            print(f"   - Code: {len(code_source) if code_source else 0} chars")

            return {
                "build_log": build_log,
                "code": code_source,
                "completed_steps": state.get("completed_steps", []) + ["get_build_log"]
            }

    except Exception as e:
        print(f"❌ Error getting revision {revision_id}: {e}")
        import traceback
        traceback.print_exc()

        return {
            "error": f"Failed to get revision: {str(e)}",
            "build_log": "",
            "code": "",
            "completed_steps": state.get("completed_steps", []) + ["get_build_log"]
        }


#// Node: Analyze compilation error
def analyze_error_node(state: AgentState) -> AgentState:
    print("\n🧠 Analyze Error Node")

    model = ChatOpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY"))
    agent = ErrorAnalyzerAgent(model)

    analysis = agent.execute(
        code=state.get("code", ""),
        error_log=state.get("build_log", "")
    )

    return {
        "error_analysis": analysis,
        "completed_steps": state.get("completed_steps", []) + ["analyze_error"]
    }


#// Node: Fix code based on error analysis
def fix_code_node(state: AgentState) -> AgentState:
    print("\n🔧 Fix Code Node")

    model = ChatOpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY"))
    agent = CodeFixerAgent(model)

    fixed_code = agent.execute(
        code=state.get("code", ""),
        analysis=state.get("error_analysis", {})
    )

    return {
        "code": fixed_code,
        "completed_steps": state.get("completed_steps", []) + ["fix_code"],
        "just_generated": True
    }