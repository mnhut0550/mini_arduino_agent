from typing import Dict
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json
from ..agent_state import AgentState
from ..utils import debug_print
from ..prompts import load_prompt


class ResponseComposerAgent:
    """Compose response - GPT-4o, temp 0.4"""

    #// Init
    def __init__(self, model: ChatOpenAI):
        self.model = model.with_config(
            model="gpt-4o",
            temperature=0.4
        )
        self.system_prompt = load_prompt("response_composer")

    #// Execute
    def execute(self, state: AgentState) -> str:
        intent = state.get("intent", "")
        code = state.get("code", "")
        just_generated = state.get("just_generated", False)

        # Context
        context = {
            "intent": intent,
            "is_chat": intent in ["unknown", "general_chat", "greeting"],
            "needs_clarification": state.get("needs_clarification", False),
            "clarifications_needed": state.get("clarifications_needed", []),
            "inferred_defaults": state.get("entities", {}).get("defaults", {}),
            "just_generated": just_generated,
            "has_code": bool(code) and just_generated,
            "revision_number": state.get("revision_number"),
            "compile_success": state.get("compile_success"),
            "has_compile_result": state.get("compile_success") is not None,
            "has_error": bool(state.get("error")),
        }

        # Lấy messages
        messages = state.get("messages", [])
        last_message = ""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                last_message = msg.content
                break

        # Lịch sử hội thoại (giới hạn 10 messages gần nhất)
        recent_messages = messages[-10:] if len(messages) > 10 else messages
        conversation_history = ""
        for i, msg in enumerate(recent_messages, 1):
            role = "User" if isinstance(msg, HumanMessage) else "Assistant"
            conversation_history += f"{i}. {role}: {msg.content}\n"

        debug_print(f"\n{'='*60}")
        debug_print(f"💬 RESPONSE AGENT")
        debug_print(f"🎯 Intent: {intent}")
        print(f"💻 Just generated: {just_generated}")
        print(f"🔢 Revision: {context['revision_number']}")
        debug_print(f"✅ Compile result: {context['has_compile_result']}")
        print(f"❌ Error: {context['has_error']}")
        print(f"{'='*60}\n")

        # BUILD PROMPT
        prompt_parts = [
            "**Lịch sử hội thoại:**",
            conversation_history,
            ""
        ]

        # CHỈ THÊM CODE NẾU VỪA ĐƯỢC TẠO (just_generated=True)
        if code and just_generated:
            prompt_parts.extend([
                "**<GENERATED_CODE>**",
                "```cpp",
                code,
                "```",
                "**</GENERATED_CODE>**",
                "",
                "⚠️ Code trên vừa được tạo. CHỈ copy-paste vào response!",
                "❌ KHÔNG được viết lại hoặc sửa code!",
                ""
            ])

        # NẾU ĐÃ COMPILE, THÊM BUILD LOG
        if context["has_compile_result"]:
            build_log = state.get("build_log", "")
            binary_size = state.get("binary_size", 0)

            prompt_parts.extend([
                "**📋 BUILD RESULT:**",
                f"- Success: {context['compile_success']}",
                f"- Binary size: {binary_size:.2f} KB",
                f"- Board: {state.get('target_board', 'ESP32')}",
                ""
            ])

            if build_log:
                important_lines = []
                for line in build_log.split('\n'):
                    line_lower = line.lower()
                    if any(kw in line_lower for kw in ['sketch uses', 'global variables', 'maximum', 'error:', 'fatal']):
                        important_lines.append(line.strip())

                if important_lines:
                    prompt_parts.extend([
                        "**Build log (important lines):**",
                        "```",
                        "\n".join(important_lines[-10:]),
                        "```",
                        ""
                    ])

        # Context
        prompt_parts.extend([
            "**Context hiện tại:**",
            json.dumps(context, indent=2, ensure_ascii=False),
            ""
        ])

        # Error
        if context["has_error"]:
            prompt_parts.extend([
                "**❌ THÔNG TIN LỖI:**",
                state.get("error", ""),
                ""
            ])

        # User message
        prompt_parts.extend([
            "**User message cuối:**",
            last_message,
            "",
            "Tạo response phù hợp: tuân thủ system rule"
        ])

        prompt = "\n".join(prompt_parts)

        messages_to_send = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt)
        ]

        try:
            response = self.model.invoke(messages_to_send)
            return response.content
        except Exception as e:
            print(f"❌ Error: {e}")
            if code and just_generated and context["revision_number"]:
                return f"""Code đã được tạo xong! Bạn có thể nhấn Compile để biên dịch! 🔥
```cpp
{code}
```

[REVISION_INFO] Revision Version: {context["revision_number"]}"""
            return "Xin lỗi, mình gặp chút vấn đề. Bạn thử lại nhé! 😊"
