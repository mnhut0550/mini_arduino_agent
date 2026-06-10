"""Core flow nodes: reasoning, clarification, code generation, compile, response."""
from typing import Literal
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
import os

from ..utils import debug_print, node_error_handler
from ..agent_state import AgentState
from ..agents import (
    ReasoningAgent,
    TaskClarificationAgent,
    CodeGeneratorAgent,
    RevisionAnalyzerAgent,
    ResponseComposerAgent,
)
from ..server_client import push_notification


@node_error_handler("reasoning")
#// Node: Phân tích intent
def reasoning_node(state: AgentState) -> AgentState:
    print("\n🧠 Reasoning Node")
    push_notification(
        user_id=state["user_id"],
        session_id=state["session_id"],
        noti_type="info",
        message="Đang suy nghĩ...",
        message_id=state.get("message_id"),
    )
    debug_print(f"📊 DEBUG - Input state type: {type(state)}")
    debug_print(f"📊 DEBUG - Input state keys: {state.keys()}")

    reasoning_agent = ReasoningAgent(
        ChatOpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY"))
    )

    result = reasoning_agent.execute(state)

    debug_print(f"📊 DEBUG - ReasoningAgent result type: {type(result)}")
    debug_print(f"📊 DEBUG - ReasoningAgent result: {result}")

    new_entities = result.get("entities", {}) or {}
    if not isinstance(new_entities, dict):
        print(f"⚠️ entities (new) không phải dict: {type(new_entities)}, coercing to {{}}")
        new_entities = {}

    old_entities = state.get("entities", {}) or {}
    if not isinstance(old_entities, dict):
        old_entities = {}

    merged_entities = {**old_entities, **new_entities}
    state["entities"] = merged_entities

    print(f"🧠 DEBUG - merged entities: {merged_entities}")

    output = {
        "intent": result.get("intent", "general_chat"),
        "confidence": result.get("confidence", 0.5),
        "reasoning": result.get("reasoning", ""),
        "entities": merged_entities,
        "current_step": "reasoning_done",
        "just_generated": False,
        "compile_success": None,
        "needs_clarification": False,
        "clarifications_needed": [],
        "error": "",
        "final_response": "",
    }

    debug_print(f"📊 DEBUG - reasoning_node output: {output}")
    return output


@node_error_handler("task_clarification")
#// Node: Task Clarification - Phát hiện mơ hồ và translate
def task_clarification_node(state: AgentState) -> AgentState:
    print("\n🔍 Task Clarification Node")

    clarification_agent = TaskClarificationAgent(
        ChatOpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY"))
    )

    result = clarification_agent.execute(state)
    debug_print(f"📊 TaskClarification result: {result}")

    if result.get("requires_clarification", False):
        return {
            "needs_clarification": True,
            "clarifications_needed": result.get("clarifications_needed", []),
            "inferred_defaults": result.get("inferred_defaults", {}),
            "current_step": "waiting_clarification",
            "confidence": result.get("confidence", 0.4),
        }

    entities = state.get("entities", {})
    entities["task"] = result.get("task", "")

    if result.get("inferred_defaults"):
        entities["defaults"] = result["inferred_defaults"]

    return {
        "entities": entities,
        "current_step": "task_clarified",
        "confidence": result.get("confidence", 0.8),
        "needs_clarification": False
    }


#// Router: Check if need to ask user for clarification
def clarification_router(state: AgentState) -> Literal["ask_user", "continue"]:
    if state.get("needs_clarification", False):
        return "ask_user"
    return "continue"


#// Node: Router - Conditional routing
def router_node(state: AgentState) -> Literal[
    "task_clarification", "compile_flow", "fix_flow", "end"
]:
    print(f"\n🔀 Router: {state.get('intent', 'UNKNOWN')}")
    debug_print(f"📊 DEBUG - Router state type: {type(state)}")
    debug_print(f"📊 DEBUG - entities in router: type={type(state.get('entities', 'KEY_NOT_FOUND'))}, value={state.get('entities', 'KEY_NOT_FOUND')}")

    intent = state.get("intent", "unknown")

    if intent in ["create_code", "upload_code", "edit_code"]:
        return "task_clarification"
    elif intent == "compile_code":
        return "compile_flow"
    elif intent == "fix_error":
        return "fix_flow"
    else:
        return "end"


@node_error_handler("generate_code")
#// Node: Generate code
def generate_code_node(state: AgentState) -> AgentState:
    print("\n⚙️ Generate Code Node")
    push_notification(
        user_id=state["user_id"],
        session_id=state["session_id"],
        noti_type="info",
        message="Đang sinh code...",
        message_id=state.get("message_id"),
    )

    model = ChatOpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY"))
    agent = CodeGeneratorAgent(model)

    entities = state.get("entities", {})
    if not isinstance(entities, dict):
        print(f"⚠️ WARNING - entities is not dict, converting to empty dict")
        entities = {}

    try:
        pins = entities.get("pins")
        task = entities.get("task", "")
        # Nếu đang retry từ validate → đính kèm fix_hint vào task
        fix_hint = entities.get("fix_hint", "")
        if fix_hint:
            task = task + "\n\n⚠️ " + fix_hint
        if pins and isinstance(pins, dict):
            code = agent.execute(
                board=entities.get("board", "ESP32"),
                task=task,
                pins=pins
            )
        else:
            code = agent.execute(
                board=entities.get("board", "ESP32"),
                task=task
            )

        if not code or len(code.strip()) < 10:
            return {
                "error": "Một trong các khâu xử lý đang gặp trục trặc. Vui lòng thử lại.",
                "code": "",
                "current_step": "error",
                "just_generated": False
            }

        return {
            "code": code,
            "completed_steps": state.get("completed_steps", []) + ["generate_code"],
            "current_step": "generate_code_done",
            "just_generated": True
        }
    except Exception as e:
        print(f"❌ Generate code error: {e}")
        return {
            "error": f"Một trong các khâu xử lý đang gặp trục trặc: {str(e)}",
            "code": "",
            "current_step": "error",
            "just_generated": False
        }



@node_error_handler("validate_code")
#// Node: Validate generated code — check setup/loop/empty funcs/missing includes
#// Nếu lỗi và còn retry → sinh lại code
def validate_code_node(state: AgentState) -> AgentState:
    print("\n🔍 Validate Code Node")

    import re

    code = state.get("code", "")
    retry_count = state.get("retry_count", 0)
    MAX_RETRY = 2

    issues = []

    # 1. Thiếu void setup()
    if not re.search(r'void\s+setup\s*\(', code):
        issues.append("Thiếu void setup()")

    # 2. Thiếu void loop()
    if not re.search(r'void\s+loop\s*\(', code):
        issues.append("Thiếu void loop()")

    # 3. Hàm rỗng: { } hoặc {\n}
    empty_funcs = re.findall(r'void\s+(\w+)\s*\([^)]*\)\s*\{\s*\}', code)
    if empty_funcs:
        issues.append(f"Hàm rỗng: {', '.join(empty_funcs)}")

    # 4. Thiếu #include cho các thư viện phổ biến
    include_map = {
        r'\bWire\.': '<Wire.h>',
        r'\bSPI\.': '<SPI.h>',
        r'\bServo\b': '<Servo.h>',
        r'\bDHT\b': '<DHT.h>',
        r'\bLiquidCrystal\b': '<LiquidCrystal.h>',
        r'\bAdafruit_': '<Adafruit_...h>',
        r'\bPubSubClient\b': '<PubSubClient.h>',
        r'\bEEPROM\.': '<EEPROM.h>',
        r'\bOneWire\b': '<OneWire.h>',
        r'\bDallasTemperature\b': '<DallasTemperature.h>',
    }
    for pattern, header in include_map.items():
        if re.search(pattern, code) and header.split('.')[0].strip('<') not in code:
            issues.append(f"Dùng {header} nhưng thiếu #include {header}")

    if not issues:
        print("   ✅ Code hợp lệ")
        return {
            "current_step": "validate_code_done",
            "retry_count": 0,
        }

    print(f"   ⚠️ Issues: {issues}")

    if retry_count >= MAX_RETRY:
        print(f"   ⚠️ Hết retry ({MAX_RETRY}), tiếp tục dù có lỗi")
        return {
            "current_step": "validate_code_done",
            "retry_count": 0,
        }

    # Còn retry → sinh lại code với issues đính kèm
    print(f"   🔄 Retry {retry_count + 1}/{MAX_RETRY}")

    entities = state.get("entities", {}) or {}
    entities["validation_issues"] = issues
    entities["fix_hint"] = "Hãy sửa các lỗi sau: " + "; ".join(issues)

    return {
        "entities": entities,
        "code": "",
        "retry_count": retry_count + 1,
        "current_step": "validate_retry",
        "just_generated": False,
    }


#// Router: validate → analyze_code hoặc generate_code lại
def validate_router(state: AgentState):
    if state.get("current_step") == "validate_retry":
        return "retry"
    return "ok"


@node_error_handler("analyze_code")
#// Node: Analyze code for revision with FULL CONTEXT
def analyze_code_node(state: AgentState) -> AgentState:
    print("\n📝 Analyze Code Node")

    model = ChatOpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY"))
    agent = RevisionAnalyzerAgent(model)

    user_request = ""
    messages = state.get("messages", [])
    for msg in messages:
        if isinstance(msg, HumanMessage):
            user_request = msg.content

    entities = state.get("entities", {})
    code = state.get("code", "")

    print(f"   - User request: {user_request[:100]}...")
    print(f"   - Entities: {entities}")
    print(f"   - Code length: {len(code)} chars")

    analysis = agent.execute(
        code=code,
        user_request=user_request,
        entities=entities
    )

    if not isinstance(entities, dict):
        entities = {}

    entities["prompt"] = analysis.get("prompt", "")
    entities["readme"] = analysis.get("readme", "")

    print(f"   - Prompt: {entities['prompt']}")
    print(f"   - Readme: {entities['readme']}")

    return {
        "entities": entities,
        "completed_steps": state.get("completed_steps", []) + ["analyze_code"],
        "current_step": "analyze_code_done"
    }


@node_error_handler("create_revision")
#// Node: Create revision
def create_revision_node(state: AgentState) -> AgentState:
    print("\n💾 Create Revision Node")

    from backend.Server.services.service_revision import create_revision

    entities = state.get("entities", {})
    if not isinstance(entities, dict):
        entities = {}

    result = create_revision({
        "user_id": state["user_id"],
        "session_id": state["session_id"],
        "code_source": state.get("code", ""),
        "prompt": entities.get("prompt", "Generated code"),
        "readme": entities.get("readme", ""),
        "build_status": "pending"
    })

    if result.get("success"):
        data = result.get("data", {})
        return {
            "revision_id": data.get("id"),
            "revision_number": data.get("revision_number"),
            "completed_steps": state.get("completed_steps", []) + ["create_revision"],
            "current_step": "create_revision_done"
        }
    else:
        error_msg = result.get("message", "Không thể lưu revision")
        print(f"❌ Create revision failed: {error_msg}")
        return {
            "error": f"Không thể lưu revision: {error_msg}. Vui lòng thử lại.",
            "current_step": "error",
            "just_generated": False,  # Không hiện code nếu chưa lưu được
            "code": "",
        }



#// Node: Compile code
def compile_node(state: AgentState) -> AgentState:
    print("\n" + "🔥" * 20)
    print("🔥🔥🔥  COMPILE NODE ENTERED  🔥🔥🔥")
    print("🔥" * 20 + "\n")

    try:
        from ..builder_client import compile as builder_compile
        from backend.Server.services.service_revision import (
            update_build_status, get_revisions_list, get_revision, get_latest_revision
        )
    except Exception as e:
        import traceback
        print(f"   ❌ Import failed: {e}")
        traceback.print_exc()
        return {"compile_success": False, "error": f"Lỗi import: {e}", "current_step": "compile_done"}

    push_notification(
        user_id=state["user_id"],
        session_id=state["session_id"],
        noti_type="info",
        message="Đang tìm revision...",
        message_id=state.get("message_id"),
    )

    entities = state.get("entities", {}) or {}
    target_board = state.get("target_board", "ESP32")
    raw_num = entities.get("revision_number")  # "2" nếu user nói "v2"

    revision_id = None
    revision_number = None

    if raw_num:
        # Tìm revision_id theo revision_number trong session
        rev_list = get_revisions_list({
            "user_id": state["user_id"],
            "session_id": state["session_id"],
            "limit": 100,
            "skip": 0,
        })
        for r in rev_list.get("data", {}).get("revisions", []):
            if str(r.get("revision_number")) == str(raw_num):
                revision_id = r["id"]
                revision_number = r["revision_number"]
                break
        if not revision_id:
            print(f"   ❌ v{raw_num} không tồn tại")
            return {
                "compile_success": False,
                "error": f"Revision v{raw_num} không tồn tại trong session này. Vui lòng chọn version khác.",
                "current_step": "compile_done",
            }
    else:
        # Lấy latest revision
        result = get_latest_revision({"user_id": state["user_id"], "session_id": state["session_id"]})
        if not result.get("success"):
            print("   ❌ Session chưa có revision nào")
            return {
                "compile_success": False,
                "error": "Session này chưa có revision nào để biên dịch.",
                "current_step": "compile_done",
            }
        revision_id = result["data"]["id"]
        revision_number = result["data"]["revision_number"]

    # Lấy full data (có code_source) — get_revisions_list không trả về code_source
    full = get_revision({"user_id": state["user_id"], "revision_id": revision_id})
    if not full.get("success"):
        return {"compile_success": False, "error": "Không lấy được dữ liệu revision.", "current_step": "compile_done"}

    code_to_compile = full["data"].get("code_source", "")
    print(f"   📌 Compile v{revision_number} (id={revision_id}), code_len={len(code_to_compile)}, board={target_board}")

    push_notification(
        user_id=state["user_id"],
        session_id=state["session_id"],
        noti_type="info",
        message=f"Đang biên dịch v{revision_number}...",
        message_id=state.get("message_id"),
    )

    build_result = builder_compile(
        session_id=str(state["session_id"]),
        revision_id=str(revision_id),
        code_source=code_to_compile,
        board=target_board,
    )

    compile_success = build_result.get("success", False)
    build_status = "success" if compile_success else "failed"
    binary_size_bytes = build_result.get("binary_size") or 0
    binary_size_kb = round(binary_size_bytes / 1024, 2) if binary_size_bytes else 0.0

    print(f"   🏗️ v{revision_number}: {build_status}, size={binary_size_bytes}B")

    update_build_status({
        "user_id": state["user_id"],
        "revision_id": revision_id,
        "build_status": build_status,
        "build_log": build_result.get("build_log", ""),
        "binary_size": binary_size_bytes,
        "compile_time": build_result.get("compile_time"),
    })
    print(f"   ✅ DB: revision v{revision_number} → {build_status}")

    push_notification(
        user_id=state["user_id"],
        session_id=state["session_id"],
        noti_type="success" if compile_success else "error",
        message=f"v{revision_number} biên dịch {'thành công' if compile_success else 'thất bại'}!",
        message_id=state.get("message_id"),
    )

    return {
        "compile_success": compile_success,
        "build_log": build_result.get("build_log", ""),
        "binary_size": binary_size_kb,
        "revision_id": revision_id,
        "revision_number": revision_number,
        "error": "",
        "completed_steps": state.get("completed_steps", []) + ["compile"],
        "current_step": "compile_done",
        "just_generated": False,
    }


#// Node: Compose final response
def response_node(state: AgentState) -> AgentState:
    print("\n📝 Response Node")

    model = ChatOpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY"))
    agent = ResponseComposerAgent(model)

    response = agent.execute(state)
    new_message = AIMessage(content=response)

    return {
        "messages": [new_message],
        "final_response": response,
        "current_step": "done"
    }