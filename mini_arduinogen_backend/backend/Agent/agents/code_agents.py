from typing import Dict
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json
import re
from ..agent_state import AgentState
from ..utils import parse_json_safe
from ..prompts import load_prompt


class CodeGeneratorAgent:
    """Generate fully non-blocking Arduino/ESP32 code with guaranteed button detection."""

    #// Init
    def __init__(self, model: ChatOpenAI):
        self.model = model.with_config(temperature=0.2)
        self.system_prompt = load_prompt("code_generator")

    #// Generate fully non-blocking Arduino code with 300ms button debounce and auto-patching.
    def execute(self, board: str, task: str, pins: dict = None) -> str:
        pins_str = json.dumps(pins or {}, indent=2, ensure_ascii=False)
        prompt = f"""Board: {board}

Task:
{task}

Pin configuration:
{pins_str}

Please generate Arduino code following the RULES.
"""
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt)
        ]
        response = self.model.invoke(messages)
        code = response.content.strip()

        # Strip markdown fences if LLM wrapped code
        code = re.sub(r'^```(?:cpp|arduino|c\+\+)?\s*', '', code, flags=re.IGNORECASE)
        code = re.sub(r'```\s*$', '', code).strip()

        # Patch button input if needed
        code = self._patch_button_input(code, pins or {})
        return code

    #// Check and enforce buttons to use millis debounce 300ms with edge detection.
    def _patch_button_input(self, code: str, pins: dict) -> str:
        for name, pin in pins.items():
            if 'button' in name.lower():
                # Chỉnh pinMode sang INPUT_PULLUP
                code = re.sub(
                    rf"pinMode\(\s*{name}\s*,\s*INPUT\)",
                    f"pinMode({name}, INPUT_PULLUP)",
                    code
                )

                # Chuyển lastDebounce sang unsigned long nếu GPT quên
                code = re.sub(
                    r"(unsigned\s+(int|short|uint16_t)\s+lastDebounce\s*=)",
                    "unsigned long lastDebounce = 0;",
                    code
                )

                # Thêm lastButtonState nếu chưa có
                if f"bool last{name.capitalize()}State" not in code:
                    insert_state = f"bool last{name.capitalize()}State = HIGH;\n"
                    code = re.sub(
                        rf"(const int\s+{name}\s*=\s*\d+;)",
                        r"\1\n" + insert_state,
                        code
                    )

                # Thêm template millis debounce nếu GPT quên
                pattern_reading = rf"int\s+reading\s*=\s*digitalRead\(\s*{name}\s*\);"
                if not re.search(pattern_reading, code):
                    template = f"""
int reading{name.capitalize()} = digitalRead({name}); // Đọc trạng thái nút
if (reading{name.capitalize()} != last{name.capitalize()}State) {{
    lastDebounce{name.capitalize()} = millis(); // Reset thời gian debounce
}}
if ((millis() - lastDebounce{name.capitalize()}) > 300) {{
    if (reading{name.capitalize()} != {name}State) {{
        {name}State = reading{name.capitalize()}; // Cập nhật trạng thái nút
        if ({name}State == LOW) {{
            // nút {name} được nhấn
        }}
    }}
}}
last{name.capitalize()}State = reading{name.capitalize()}; // Lưu trạng thái nút lần trước
"""
                    code += template

        return code


class RevisionAnalyzerAgent:
    """Analyze code for docs - GPT-4o-mini, temp 0.3 - Vietnamese output with full context"""

    #// Init
    def __init__(self, model: ChatOpenAI):
        self.model = model.with_config(
            model="gpt-4o-mini",
            temperature=0.3,
            max_tokens=500
        )
        self.system_prompt = load_prompt("revision_analyzer")

    #// Analyze code with full context
    #// Args:
    def execute(self, code: str, user_request: str = "", entities: Dict = None) -> Dict:
        entities_str = json.dumps(entities or {}, indent=2, ensure_ascii=False)

        prompt = f"""**Yêu cầu ban đầu của user:**
{user_request or "Không có yêu cầu cụ thể"}

**Entities đã trích xuất:**
```json
{entities_str}
```

**Code đã sinh ra:**
```cpp
{code}
```

Phân tích code dựa trên yêu cầu của user và tạo tài liệu bằng tiếng Việt."""

        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt)
        ]

        response = self.model.invoke(messages)
        return parse_json_safe(response.content)