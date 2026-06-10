from typing import Dict
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json
import re
from ..agent_state import AgentState
from ..prompts import load_prompt


class TaskClarificationAgent:
    """
    TaskClarificationAgent v2 - LLM-first approach

    Tin tưởng vào khả năng hiểu ngôn ngữ tự nhiên của LLM thay vì hardcode rules.
    Chỉ hỏi lại khi THỰC SỰ cần thiết.
    """

    #// Init
    def __init__(self, model: ChatOpenAI):
        self.model = model.with_config(temperature=0.2)

        self.system_prompt = load_prompt("task_clarification")

    #// Execute với LLM-first approach
    def execute(self, state) -> Dict:
        try:
            # Lấy context
            entities = state.get("entities", {})
            reasoning = state.get("reasoning", "")
            messages = state.get("messages", [])

            # Get user message
            user_msg = None
            for m in reversed(messages):
                if isinstance(m, HumanMessage):
                    user_msg = m.content
                    break

            if not user_msg:
                return self._error_response("Không tìm thấy tin nhắn user")

            # Build rich context
            context_parts = []

            # 1. Reasoning result
            if reasoning:
                context_parts.append(f"📘 **Phân tích từ ReasoningAgent:**\n{reasoning}")

            # 2. Extracted entities
            if entities:
                context_parts.append(f"🔍 **Entities đã phát hiện:**\n{json.dumps(entities, ensure_ascii=False, indent=2)}")

            # 3. Conversation history (technical only)
            tech_history = []
            tech_keywords = ["esp", "arduino", "pin", "led", "relay", "sensor", "nút", "đèn", "quạt", "nhiệt độ", "chân"]

            for msg in messages[-8:]:  # Last 8 messages
                content = msg.content.lower()
                if any(kw in content for kw in tech_keywords):
                    role = "User" if isinstance(msg, HumanMessage) else "Assistant"
                    tech_history.append(f"{role}: {msg.content[:400]}")

            if tech_history:
                context_parts.append(f"**Technical History (last messages containing pin/component info — use this to detect old unused pins):**\n" + "\n".join(tech_history[-4:]))

            context_str = "\n\n".join(context_parts) if context_parts else "Không có context đặc biệt"

            # Build prompt
            prompt = f"""{context_str}

---

💬 **Yêu cầu hiện tại của user:**
{user_msg}

---

Your tasks:
1. Understand the request
2. If pin numbers are not specified → set requires_clarification: true, ask about pins
3. If pins are known (from user message or history) → build the full task description
4. Check history for old pins no longer used → add Cleanup note

Output: JSON as instructed."""

            # Call LLM
            response = self.model.invoke([
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=prompt)
            ])

            # Parse response
            try:
                content = response.content.strip()
                content = re.sub(r'^```json\s*', '', content)
                content = re.sub(r'```\s*$', '', content)
                content = content.strip()
                result = json.loads(content)
            except Exception:
                result = self._parse_fallback(response.content)

            # Ensure structure
            result.setdefault("confidence", 0.6)
            result.setdefault("task", "")
            result.setdefault("clarifications_needed", [])
            result.setdefault("inferred_defaults", {})

            # Trust LLM's requires_clarification — only fallback if key missing
            if "requires_clarification" not in result:
                result["requires_clarification"] = len(result["clarifications_needed"]) > 0

            return result

        except Exception as e:
            return self._error_response(str(e))

    #// Fallback parsing nếu JSON fail
    def _parse_fallback(self, content: str) -> Dict:
        return {
            "confidence": 0.5,
            "task": content[:500],
            "clarifications_needed": [],
            "inferred_defaults": {},
            "requires_clarification": True,
            "error": "Failed to parse JSON"
        }

    #// Error response
    def _error_response(self, error: str) -> Dict:
        return {
            "confidence": 0.0,
            "task": "",
            "clarifications_needed": [],
            "inferred_defaults": {},
            "requires_clarification": True,
            "error": error
        }