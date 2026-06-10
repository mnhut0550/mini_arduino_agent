import os

_PROMPTS_DIR = os.path.dirname(__file__)


def load_prompt(name: str) -> str:
    """Load prompt từ file .txt trong thư mục prompts/.

    Args:
        name: tên file không có extension, vd: "reasoning", "code_generator"
    """
    path = os.path.join(_PROMPTS_DIR, f"{name}.txt")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()
