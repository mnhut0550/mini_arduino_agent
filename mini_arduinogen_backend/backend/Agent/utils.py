from typing import Dict, Any
import json
import re
import traceback
from functools import wraps
from .agent_state import AgentState


# ============================================================================
# DEBUG CONFIGURATION
# ============================================================================
"""
🐛 DEBUG MODE CONFIGURATION

Để bật/tắt debug logs, thay đổi giá trị DEBUG_MODE:

DEBUG_MODE = False  ✅ Production mode (clean console, chỉ show logs quan trọng)
DEBUG_MODE = True   🔧 Development mode (show tất cả debug info)

Khi DEBUG_MODE = False:
- Không hiển thị state dumps
- Không hiển thị entity details  
- Không hiển thị message history
- Chỉ hiển thị: node names, errors, và progress

Khi DEBUG_MODE = True:
- Hiển thị đầy đủ state information
- Hiển thị entities, messages
- Hiển thị entry/exit của mỗi node
- Hiển thị tất cả debug markers (📊, 🔍, 📚, etc.)
"""

DEBUG_MODE = True  # 👈 Thay đổi thành True để bật debug mode

#// Print only if DEBUG_MODE is enabled
def debug_print(*args, **kwargs):
    if DEBUG_MODE:
        print(*args, **kwargs)

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

#// Decorator để catch và log errors cho mọi node
#// Usage:
def node_error_handler(node_name: str):
    #// Decorator
    def decorator(func):
        @wraps(func)
        #// Wrapper
        def wrapper(state: AgentState) -> AgentState:
            try:
                debug_print(f"\n{'='*60}")
                debug_print(f"🎯 ENTERING NODE: {node_name}")
                debug_print(f"📊 State type: {type(state)}")
                debug_print(f"📊 State is dict: {isinstance(state, dict)}")
                if isinstance(state, dict):
                    debug_print(f"📊 State keys: {list(state.keys())}")
                    if 'entities' in state:
                        debug_print(f"📊 entities type: {type(state['entities'])}")
                        debug_print(f"📊 entities value: {state['entities']}")
                print(f"{'='*60}\n")
                
                result = func(state)
                
                debug_print(f"\n{'='*60}")
                debug_print(f"✅ EXITING NODE: {node_name}")
                debug_print(f"📊 Result type: {type(result)}")
                if isinstance(result, dict):
                    debug_print(f"📊 Result keys: {list(result.keys())}")
                    if 'entities' in result:
                        debug_print(f"📊 entities type: {type(result['entities'])}")
                        debug_print(f"📊 entities value: {result['entities']}")
                print(f"{'='*60}\n")
                
                return result
                
            except Exception as e:
                debug_print(f"\n{'='*60}")
                print(f"❌❌❌ ERROR IN NODE: {node_name}")
                print(f"❌ Error type: {type(e).__name__}")
                print(f"❌ Error message: {str(e)}")
                print(f"❌ Full traceback:")
                traceback.print_exc()
                print(f"❌ State at error: {state}")
                print(f"{'='*60}\n")
                
                # Re-raise để LangGraph có thể handle
                raise
        
        return wrapper
    return decorator

#// Parse JSON với fallback xử lý lỗi
#// Dùng chung cho tất cả agents cần parse JSON response từ LLM
def parse_json_safe(raw: Any) -> Dict:
    if isinstance(raw, dict):
        return raw
    
    if not raw:
        return {}
    
    if not isinstance(raw, str):
        try:
            raw = str(raw)
        except:
            return {}
    
    raw = raw.strip()
    
    # Loại bỏ markdown code blocks
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?", "", raw.strip(), flags=re.IGNORECASE)
        raw = re.sub(r"```$", "", raw.strip())
        raw = raw.strip()
    
    try:
        result = json.loads(raw)
        if not isinstance(result, dict):
            print(f"⚠️ JSON parsed but not a dict: {type(result)}")
            return {}
        return result
    except json.JSONDecodeError as e:
        print(f"⚠️ JSON parse failed: {e}")
        print(f"🔹 Raw content: {raw[:200]}")

        raw_lower = raw.lower()
        if "greeting" in raw_lower:
            return {"intent": "greeting", "confidence": 0.8, "entities": {}}
        elif "chat" in raw_lower or "general" in raw_lower:
            return {"intent": "general_chat", "confidence": 0.7, "entities": {}}
        elif "create" in raw_lower and "code" in raw_lower:
            return {"intent": "create_code", "confidence": 0.6, "entities": {}}
        else:
            return {"intent": "unknown", "confidence": 0.0, "entities": {}}