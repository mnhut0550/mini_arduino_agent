from typing import Dict
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json
import re
import ast
from ..agent_state import AgentState
from ..utils import parse_json_safe
from ..prompts import load_prompt


class ReasoningAgent:
    """
    Agent giao tiếp - Phân tích intent (RÚT GỌN)

    CHỈ LÀM:
    - Phân loại intent (create_code, compile, chat...)
    - Detect special cases (compile button, file upload, greeting)
    - Extract basic info (device type nếu có)

    KHÔNG LÀM:
    - Parse task chi tiết
    - Validate pins/sensors
    - Handle ambiguity
    → Move sang TaskClarificationAgent
    """

    #// Init
    def __init__(self, model: ChatOpenAI):
        self.model = model.with_config(temperature=0.3)

        self.system_prompt = load_prompt("reasoning")

    #// Execute reasoning - CHỈ phân loại intent
    def execute(self, state: AgentState) -> Dict:

        # Get last user message
        last_message = None
        for msg in reversed(state["messages"]):
            if isinstance(msg, HumanMessage):
                last_message = msg.content
                break

        if not last_message:
            return {
                "intent": "unknown",
                "confidence": 0,
                "reasoning": "No user message found",
                "entities": {}
            }

        # === SPECIAL CASES (quick detection) ===

        # 1. Compile button from frontend
        if "please compile this code" in last_message.lower():
            code_pattern = r'```(?:\w+)?\n(.*?)```'
            match = re.search(code_pattern, last_message, re.DOTALL)

            if match:
                code_content = match.group(1).strip()
                return {
                    "intent": "compile_code",
                    "confidence": 1.0,
                    "reasoning": "User bấm nút Compile",
                    "entities": {
                        "code": code_content,
                        "source": "ui_button"
                    }
                }

        # 3. Greeting
        greetings = ["hi", "hello", "xin chào", "chào", "hey", "chào bạn"]
        if last_message.lower().strip() in greetings:
            return {
                "intent": "greeting",
                "confidence": 1.0,
                "reasoning": "User chào hỏi",
                "entities": {}
            }

        # 4. Compile request in chat
        compile_keywords = ["compile", "build", "biên dịch", "nạp code"]
        if any(kw in last_message.lower() for kw in compile_keywords):
            # Tìm code trong history
            code_from_history = None
            for msg in reversed(state["messages"]):
                if isinstance(msg, AIMessage):
                    code_pattern = r'```(?:cpp|c|python|ino)?\n(.*?)```'
                    matches = re.findall(code_pattern, msg.content, re.DOTALL)
                    if matches:
                        code_from_history = matches[-1].strip()
                        break

            if code_from_history:
                return {
                    "intent": "compile_code",
                    "confidence": 0.9,
                    "reasoning": "User yêu cầu compile qua chat",
                    "entities": {
                        "code": code_from_history,
                        "source": "chat_history"
                    }
                }
            else:
                return {
                    "intent": "general_chat",
                    "confidence": 0.8,
                    "reasoning": "User muốn compile nhưng không có code",
                    "entities": {"missing": "code"}
                }

        # === LLM CLASSIFICATION ===

        # Build context from history (last 5 messages)
        history_context = []
        for msg in state["messages"][-5:]:
            if isinstance(msg, HumanMessage):
                history_context.append(f"User: {msg.content[:200]}")
            elif isinstance(msg, AIMessage):
                history_context.append(f"Assistant: {msg.content[:200]}")

        context_str = "\n".join(history_context) if history_context else "No previous context"

        prompt = f"""**Conversation history:**
{context_str}

**User message cuối:**
{last_message}

Phân loại intent. Output JSON only."""

        messages_to_send = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt)
        ]

        try:
            response = self.model.invoke(messages_to_send)
            result = parse_json_safe(response.content)

            # Ensure entities is dict
            if "entities" not in result or not isinstance(result["entities"], dict):
                result["entities"] = {}

            return result

        except Exception as e:
            print(f"❌ ReasoningAgent error: {e}")
            return {
                "intent": "general_chat",
                "confidence": 0.3,
                "reasoning": f"Error: {str(e)}",
                "entities": {}
            }