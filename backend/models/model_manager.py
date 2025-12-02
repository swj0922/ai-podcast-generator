"""
模型管理模块，负责创建和管理不同类型的AI模型
"""
import os
import sys
from abc import ABC, abstractmethod
from typing import List, Dict

# 导入settings_manager
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.core.settings_manager import settings_manager

class BaseModel(ABC):
    """模型基类，定义所有模型必须实现的接口"""
    
    def __init__(self, api_key: str, model_name: str):
        self.api_key = api_key
        self.model_name = model_name
        self.client = None
        self._initialize_client()
    
    @abstractmethod
    def _initialize_client(self):
        """初始化模型客户端"""
        pass
    
    @abstractmethod
    async def stream_generate_with_tools(self, contents: List[Dict], tools: List[Dict], **kwargs):
        pass

    @abstractmethod
    async def stream_generate_content(self, prompt: str, **kwargs):
        pass

class BaseOpenAIModel(BaseModel):
    """基于OpenAI兼容接口的模型基类"""

    async def stream_generate_content(self, prompt: str, temperature: float = None, max_tokens: int = None, top_p: float = None, frequency_penalty: float = None):
        try:
            ai = settings_manager.get_ai_settings()
            t = ai.get("temperature", 0.7) if temperature is None else temperature
            mt = ai.get("max_tokens", 8000) if max_tokens is None else max_tokens
            tp = ai.get("top_p", 1.0) if top_p is None else top_p
            fp = ai.get("frequency_penalty", 0.0) if frequency_penalty is None else frequency_penalty
            
            # 构建参数字典
            params = {
                "model": self.model_name,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": t,
                "top_p": tp,
                "max_tokens": mt,
                "stream": True
            }
            
            # Gemini API通过OpenAI兼容接口目前可能不支持frequency_penalty
            # 如果不是Gemini模型，或者是Gemini但我们确信支持，才添加
            if "gemini" not in self.model_name.lower():
                params["frequency_penalty"] = fp
                
            response = await self.client.chat.completions.create(**params)
            async for chunk in response:
                try:
                    choice = chunk.choices[0]
                    delta = getattr(choice, "delta", None) or choice.get("delta")
                    if delta:
                        if (hasattr(delta, "content") and delta.content) or (isinstance(delta, dict) and delta.get("content")):
                            text = delta.content if hasattr(delta, "content") else delta.get("content")
                            if text:
                                yield text
                except Exception:
                    continue
        except Exception as e:
            print(f"ERROR in stream_generate_content: {e}")
            yield ""
    
    async def stream_generate_with_tools(self, contents: List[Dict], tools: List[Dict], temperature: float = None, max_tokens: int = None, top_p: float = None, frequency_penalty: float = None):
        try:
            ai = settings_manager.get_ai_settings()
            t = ai.get("temperature", 0.7) if temperature is None else temperature
            mt = ai.get("max_tokens", 8000) if max_tokens is None else max_tokens
            tp = ai.get("top_p", 1.0) if top_p is None else top_p
            fp = ai.get("frequency_penalty", 0.0) if frequency_penalty is None else frequency_penalty
            messages = []
            for content in contents:
                role = content.get("role", "user")
                if role not in ["system", "user", "assistant", "tool"]:
                    role = "user"
                text = content.get("text", "")
                messages.append({"role": role, "content": text})
            openai_tools = []
            for tool in tools:
                openai_tools.append({"type": "function", "function": tool})
            
            # 构建参数字典
            params = {
                "model": self.model_name,
                "messages": messages,
                "tools": openai_tools,
                "tool_choice": "auto",
                "temperature": t,
                "top_p": tp,
                "max_tokens": mt,
                "stream": True
            }
            
            # Gemini API通过OpenAI兼容接口目前可能不支持frequency_penalty
            if "gemini" not in self.model_name.lower():
                params["frequency_penalty"] = fp
                
            response = await self.client.chat.completions.create(**params)
            async for chunk in response:
                try:
                    choice = chunk.choices[0]
                    delta = getattr(choice, "delta", None) or choice.get("delta")
                    if delta:
                        if (hasattr(delta, "content") and delta.content) or (isinstance(delta, dict) and delta.get("content")):
                            text = delta.content if hasattr(delta, "content") else delta.get("content")
                            yield {"type": "token", "text": text}
                        tool_calls = getattr(delta, "tool_calls", None) or (delta.get("tool_calls") if isinstance(delta, dict) else None)
                        if tool_calls:
                            for tc in tool_calls:
                                fn = getattr(tc, "function", None) or tc.get("function")
                                name = getattr(fn, "name", None) if fn else (fn.get("name") if isinstance(fn, dict) else None)
                                args = getattr(fn, "arguments", None) if fn else (fn.get("arguments") if isinstance(fn, dict) else None)
                                if args or name:
                                    yield {"type": "tool_delta", "name": name, "arguments": args or ""}
                    finish = getattr(choice, "finish_reason", None) or choice.get("finish_reason")
                    if finish:
                        yield {"type": "finish", "reason": finish}
                except Exception:
                    continue
        except Exception as e:
            yield {"type": "error", "error": str(e)}


class GeminiModel(BaseOpenAIModel):
    """Gemini模型实现，使用OpenAI兼容格式"""
    
    def _initialize_client(self):
        """初始化Gemini客户端"""
        try:
            import openai
            self.client = openai.AsyncOpenAI(
                api_key=self.api_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
            )
        except ImportError:
            raise ImportError("未安装openai库，请运行 pip install openai")

class DoubaoModel(BaseOpenAIModel):
    """Doubao模型实现，使用OpenAI兼容格式"""
    
    def _initialize_client(self):
        """初始化Doubao客户端"""
        try:
            import openai
            self.client = openai.AsyncOpenAI(
                api_key=self.api_key,
                base_url="https://ark.cn-beijing.volces.com/api/v3"
            )
        except ImportError:
            raise ImportError("未安装openai库，请运行 pip install openai")

class QwenModel(BaseOpenAIModel):
    """通义千问模型实现，使用OpenAI兼容格式"""
    
    def _initialize_client(self):
        """初始化通义千问客户端"""
        try:
            import openai
            self.client = openai.AsyncOpenAI(
                api_key=self.api_key,
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"  
            )
        except ImportError:
            raise ImportError("未安装openai库，请运行 pip install openai")
        except Exception as e:
            raise RuntimeError(f"初始化通义千问客户端失败: {e}")

class ModelManager:
    """模型管理器，负责创建和管理不同类型的模型"""
    
    def __init__(self):
        # 不再从环境变量加载API密钥，而是从settings_manager获取
        pass
    
    def get_model(self, model_name: str = None) -> BaseModel:
        """根据模型名称获取模型实例，如果未提供模型名称则从settings_manager获取"""
        # 如果未提供模型名称，从settings_manager获取
        if not model_name:
            ai_settings = settings_manager.get_ai_settings()
            model_name = ai_settings.get("model")
            if not model_name:
                raise ValueError("未指定模型名称，且settings_manager中未配置默认模型")
        
        # 根据模型名称识别模型类型
        model_type = self._identify_model_type(model_name)
        
        # 从settings_manager获取AI设置和API密钥
        ai_settings = settings_manager.get_ai_settings()
        api_key = ai_settings.get("api_key")
        
        # 如果settings_manager中没有API密钥，抛出错误而不是从环境变量获取
        if not api_key:
            raise ValueError(f"未找到{model_type}的API密钥，请在设置中配置")
        
        # 创建模型实例
        if model_type == "gemini":
            model = GeminiModel(api_key, model_name)
        elif model_type == "doubao":
            model = DoubaoModel(api_key, model_name)
        elif model_type == "qwen":
            model = QwenModel(api_key, model_name)
        else:
            raise ValueError(f"不支持的模型类型 {model_type}")

        return model
    
    def _identify_model_type(self, model_name: str) -> str:
        """根据模型名称识别模型类型"""
        model_name_lower = model_name.lower()
        
        if "gemini" in model_name_lower:
            return "gemini"
        elif "doubao" in model_name_lower or "ep-" in model_name_lower:
            return "doubao"
        elif "qwen" in model_name_lower:
            return "qwen"
        else:
            raise ValueError(f"无法识别模型类型，模型名称 {model_name} 中不包含已知模型标识 (gemini, qwen, doubao)")

# 创建全局模型管理器实例
model_manager = ModelManager()
