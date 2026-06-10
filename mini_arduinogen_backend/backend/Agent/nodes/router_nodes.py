"""Router/control flow nodes: compile check, device selection, error display."""
from typing import Literal

from ..agent_state import AgentState


#// Node: Check compile result
def compile_success_check_node(state: AgentState) -> Literal["success", "failed"]:
    if state.get("compile_success", False):
        return "success"
    return "failed"


#// Node: Ask which device to upload to
def ask_device_selection_node(state: AgentState) -> AgentState:
    print("\n📱 Ask Device Selection Node")

    build_log = state.get('build_log', '')
    binary_size = state.get('binary_size', 0)

    build_log_summary = ""
    if build_log:
        important_lines = []
        for line in build_log.split('\n'):
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in ['sketch uses', 'global variables', 'maximum', 'bytes', 'flash', 'ram']):
                important_lines.append(line.strip())

        if important_lines:
            build_log_summary = "\n**📋 Build Details:**\n```\n" + "\n".join(important_lines[-5:]) + "\n```\n"

    response = f"""✅ **Build thành công!**

📦 **Binary Size:** {binary_size:.2f} KB
🎯 **Board:** {state.get('target_board', 'ESP32')}
{build_log_summary}
[REVISION_INFO] Revision Version: {state.get('revision_number')}

Firmware đã sẵn sàng để nạp lên thiết bị!"""

    return {
        "final_response": response,
        "current_step": "waiting_device_selection"
    }


#// Node: Show compile error with AI Fixer option
def show_compile_error_node(state: AgentState) -> AgentState:
    print("\n❌ Show Compile Error Node")

    build_log = state.get('build_log', 'Không có thông tin lỗi')

    error_lines = []
    for line in build_log.split('\n'):
        if 'error:' in line.lower() or 'fatal' in line.lower():
            error_lines.append(line.strip())

    if error_lines:
        error_display = '\n'.join(error_lines[:5])
    else:
        error_display = build_log[:500]

    response = f"""❌ **Quá trình biên dịch gặp lỗi!**

**Lỗi từ Arduino:**
```
{error_display}
```

⚠️ Một trong các khâu xử lý đang gặp trục trặc.
Bạn có muốn mình tự động phân tích và sửa lỗi không?

[AI_FIXER] Fixer: ON

Nhấn nút **AI Fixer** để sửa tự động."""

    return {
        "final_response": response,
        "current_step": "compile_failed"
    }
