from typing import Dict
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json
from ..utils import parse_json_safe
from ..prompts import load_prompt


class ErrorAnalyzerAgent:
    """Analyze compilation errors - GPT-4o, temp 0.3"""

    #// Init
    def __init__(self, model: ChatOpenAI):
        self.model = model.with_config(temperature=0.3, max_tokens=500)
        self.system_prompt = load_prompt("error_analyzer")

    #// Execute
    def execute(self, code: str, error_log: str) -> Dict:
        prompt = f"Code:\n```\n{code[:1500]}\n```\n\nError:\n```\n{error_log[:1000]}\n```\n\nAnalyze."

        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt)
        ]

        response = self.model.invoke(messages)
        return parse_json_safe(response.content)


class CodeFixerAgent:
    """Fix code based on error - GPT-4o, temp 0.1"""

    #// Init
    def __init__(self, model: ChatOpenAI):
        self.model = model.with_config(temperature=0.1, max_tokens=2000)
        self.system_prompt = load_prompt("code_fixer")

    #// Execute
    def execute(self, code: str, analysis: Dict) -> str:
        prompt = f"Code:\n```\n{code}\n```\n\nAnalysis:\n{json.dumps(analysis)}\n\nFix code."

        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt)
        ]

        response = self.model.invoke(messages)
        return response.content