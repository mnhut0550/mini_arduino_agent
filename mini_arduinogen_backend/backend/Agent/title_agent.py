import os
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from .prompts import load_prompt


class TitleAgent:
    """Stateless agent để generate session title"""
    
    _agent = None
    _model = None
    
    @classmethod
    #// Khởi tạo agent (optional, có thể lazy load)
    def initialize(cls):
        if cls._agent is not None:
            return
        
        cls._model = ChatOpenAI(
            model="gpt-4o-mini",  # Dùng model nhỏ cho title
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=0.3
        )
        
        cls._agent = create_react_agent(
            model=cls._model,
            tools=[],
            name="title_agent",
            prompt=load_prompt("title")
        )
    
    @classmethod
    #// Generate title từ message đầu tiên
    #// Args:
    def generate(cls, first_message: str) -> str:
        # Lazy initialization
        if cls._agent is None:
            cls.initialize()
        
        try:
            # Stateless invoke - không cần config/checkpointer
            result = cls._agent.invoke(
                {"messages": [{"role": "user", "content": first_message}]}
            )
            
            if isinstance(result, dict) and "messages" in result:
                title = result["messages"][-1].content.strip()
                
                # Validate title
                if len(title) > 90:
                    return "Cuộc Hội Thoại Mới"
                
                return title
            
            return "Cuộc Hội Thoại Mới"
        
        except Exception as e:
            print(f"❌ Title generation error: {e}")
            return "Cuộc Hội Thoại Mới"
    
    @classmethod
    #// Synchronous version (alias for generate)
    def generate_sync(cls, first_message: str) -> str:
        return cls.generate(first_message)

# ============================================
# USAGE EXAMPLES
# ============================================
"""
# Cách Dùng class method
from backend.agent.title_agent import TitleAgent
title = TitleAgent.generate("Tạo code blink LED")
"""