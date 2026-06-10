"""
Thin wrapper — delegates everything to modular agents/ + nodes/.
"""
import os
import re
from typing import Optional, Dict
from langchain_core.messages import HumanMessage

from .checkpointer import CheckpointerManager
from .utils import debug_print
from .nodes.graph_builder import build_graph
from .agents.error_agents import CodeFixerAgent


class SupervisorAgent:
    """LangGraph Hybrid Multi-Agent System."""

    _app = None

    @classmethod
    #// Initialize
    def initialize(cls):
        if cls._app is not None:
            print("⚠️ Agent already initialized")
            return cls._app

        checkpointer = CheckpointerManager.initialize()
        print("🤖 Initializing LangGraph agent...")
        cls._app = build_graph(checkpointer)
        print("✅ LangGraph agent ready")
        return cls._app

    @classmethod
    #// Get Agent
    def get_agent(cls):
        if cls._app is None:
            raise RuntimeError("Agent not initialized")
        return cls._app

    @classmethod
    #// Invoke
    def invoke(
        cls,
        message: str,
        user_id: str,
        session_id: str,
        message_id: Optional[str] = None,
        metadata: Optional[Dict] = None,
    ) -> str:
        app = cls.get_agent()
        config = {"configurable": {"thread_id": f"{user_id}_{session_id}"}}

        old_messages = []
        try:
            existing = app.get_state(config)
            if existing and existing.values:
                old_messages = existing.values.get("messages", [])
                debug_print(f"🔍 Loaded {len(old_messages)} messages from checkpointer")
                if old_messages:
                    for msg in old_messages[-2:]:
                        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
                        print(f"   {role}: {msg.content[:100]}")
        except Exception as e:
            print(f"⚠️ Could not load existing state: {e}")

        initial_state = {
            "messages": old_messages + [HumanMessage(content=message)],
            "user_id": user_id,
            "session_id": session_id,
            "message_id": message_id,
            "completed_steps": [],
            "retry_count": 0,
        }

        debug_print(f"🚀 INVOKING AGENT — {len(initial_state['messages'])} msgs, new: {message}")

        result = app.invoke(initial_state, config)

        new_state = app.get_state(config)
        if new_state and new_state.values:
            debug_print(f"✅ State saved — total msgs: {len(new_state.values.get('messages', []))}")

        return result.get("final_response", "Error: No response generated")


    @classmethod
    #// Invoke with stream queue — nodes push step events vào queue thay vì HTTP
    def invoke_with_stream(
        cls,
        message: str,
        user_id: str,
        session_id: str,
        message_id,
        step_queue,
    ) -> str:
        from .server_client import set_stream_queue
        set_stream_queue(step_queue)
        try:
            return cls.invoke(
                message=message,
                user_id=user_id,
                session_id=session_id,
                message_id=message_id,
            )
        finally:
            set_stream_queue(None)

    @classmethod
    #// Fix Code
    async def fix_code(
        cls,
        session_id: str,
        code_source: str,
        errors: str,
        board: Optional[str] = None,
    ) -> dict:
        from langchain_openai import ChatOpenAI
        try:
            model = ChatOpenAI(
                model="gpt-4o",
                api_key=os.getenv("OPENAI_API_KEY"),
                temperature=0.1,
                max_tokens=2000,
            )
            fixer = CodeFixerAgent(model)

            _FENCE = "```"
            MAX_VALIDATE_RETRY = 2
            code = code_source
            explanation = ""

            for attempt in range(MAX_VALIDATE_RETRY + 1):
                extra_hint = ""
                if attempt > 0:
                    # Đính kèm validation issues vào error hint
                    extra_hint = f"\n\n⚠️ Ngoài lỗi compile, code còn có: {'; '.join(validate_issues)}"

                analysis = {
                    "error_type": "compile",
                    "root_cause": errors[:500] + extra_hint,
                    "fix_strategy": "fix compilation errors",
                }
                fixed_raw = fixer.execute(code=code, analysis=analysis)
                match = re.search(_FENCE + r"(?:cpp|c|arduino)?\n([\s\S]*?)" + _FENCE, fixed_raw)
                code = match.group(1).strip() if match else fixed_raw.strip()

                # Validate fixed code
                validate_issues = cls._validate_arduino_code(code)
                if not validate_issues:
                    print(f"   ✅ fix_code validated OK (attempt {attempt + 1})")
                    explanation = f"Auto-fixed by CodeFixerAgent (attempt {attempt + 1})"
                    break
                else:
                    print(f"   ⚠️ fix_code validate issues (attempt {attempt + 1}): {validate_issues}")
                    if attempt == MAX_VALIDATE_RETRY:
                        explanation = f"Auto-fixed (validate issues remain): {'; '.join(validate_issues)}"

            return {"fixed_code": code, "explanation": explanation}
        except Exception as e:
            print(f"fix_code error: {e}")
            return {"fixed_code": None, "explanation": str(e)}

    @classmethod
    #// Validate Arduino code structure
    def _validate_arduino_code(cls, code: str) -> list:
        issues = []
        if not re.search(r'void\s+setup\s*\(', code):
            issues.append("Thiếu void setup()")
        if not re.search(r'void\s+loop\s*\(', code):
            issues.append("Thiếu void loop()")
        empty_funcs = re.findall(r'void\s+(\w+)\s*\([^)]*\)\s*\{\s*\}', code)
        if empty_funcs:
            issues.append(f"Hàm rỗng: {', '.join(empty_funcs)}")
        include_map = {
            r'\bWire\.': '<Wire.h>',
            r'\bSPI\.': '<SPI.h>',
            r'\bServo\b': '<Servo.h>',
            r'\bDHT\b': '<DHT.h>',
            r'\bLiquidCrystal\b': '<LiquidCrystal.h>',
            r'\bPubSubClient\b': '<PubSubClient.h>',
            r'\bEEPROM\.': '<EEPROM.h>',
            r'\bOneWire\b': '<OneWire.h>',
            r'\bDallasTemperature\b': '<DallasTemperature.h>',
        }
        for pattern, header in include_map.items():
            if re.search(pattern, code) and header.split('.')[0].strip('<') not in code:
                issues.append(f"Thiếu #include {header}")
        return issues

    @classmethod
    #// Get State
    def get_state(cls, user_id: str, session_id: str):
        app = cls.get_agent()
        config = {"configurable": {"thread_id": f"{user_id}_{session_id}"}}
        return app.get_state(config)
