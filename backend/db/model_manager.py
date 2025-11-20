"""
模型管理模块
用于统一管理不同系列的模型（Gemini、Doubao和Qwen）
"""

import os
import sys
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 导入Prometheus监控模块
try:
    from backend.monitoring.prometheus import monitor_model_call, metrics
    PROMETHEUS_AVAILABLE = True
except ImportError:
    print("警告：未找到prometheus_metrics模块，监控功能将不可用")
    PROMETHEUS_AVAILABLE = False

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
    def generate_content(self, prompt: str, **kwargs) -> str:
        """生成内容"""
        pass
    
    @abstractmethod
    def generate_content_with_tools(self, contents: List[Dict], tools: List[Dict], **kwargs) -> Dict[str, Any]:
        """使用工具生成内容"""
        pass

    @abstractmethod
    def stream_generate_with_tools(self, contents: List[Dict], tools: List[Dict], **kwargs):
        pass

    @abstractmethod
    def stream_generate_content(self, prompt: str, **kwargs):
        pass

class GeminiModel(BaseModel):
    """Gemini模型实现，使用OpenAI兼容格式"""
    
    def _initialize_client(self):
        """初始化Gemini客户端"""
        try:
            import openai
            self.client = openai.OpenAI(
                api_key=self.api_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
            )
            #self.model_type = "gemini"
        except ImportError:
            print("错误：未安装openai库，请运行 pip install openai")
            sys.exit(1)
    
    @monitor_model_call('model_name') if PROMETHEUS_AVAILABLE else lambda func: func
    def generate_content(self, prompt: str, temperature: float = 0.7, max_tokens: int = 32000) -> str:
        """使用Gemini生成内容"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Gemini生成内容失败: {e}")
            return f"生成失败: {str(e)}"

    def stream_generate_content(self, prompt: str, temperature: float = 0.7, max_tokens: int = 32000):
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            for chunk in response:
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
            yield ""
    
    @monitor_model_call('model_name') if PROMETHEUS_AVAILABLE else lambda func: func
    def generate_content_with_tools(self, contents: List[Dict], tools: List[Dict], temperature: float = 0.7, max_tokens: int = 32000) -> Dict[str, Any]:
        """使用Gemini和工具生成内容"""
        try:
            # 转换消息格式
            messages = []
            for content in contents:
                role = content.get("role", "user")
                text = content.get("text", "")
                messages.append({"role": role, "content": text})
            
            # 转换工具格式
            openai_tools = []
            for tool in tools:
                openai_tools.append({
                    "type": "function",
                    "function": tool
                })
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
                temperature=temperature,
                max_tokens=max_tokens
            )

            # 提取函数调用信息
            function_call = None
            if response.choices[0].message.tool_calls:
                tool_call = response.choices[0].message.tool_calls[0]
                function_call = {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments
                }
            
            return {
                "text": response.choices[0].message.content,
                "function_call": function_call,
                "model_version": self.model_name,
                "usage_metadata": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                #"response_id": response.id
            }
        except Exception as e:
            print(f"Gemini生成内容失败: {e}")
            return {
                "text": f"生成失败: {str(e)}",
                "function_call": None,
                "model_version": None,
                "usage_metadata": None,
                #"response_id": None
            }

    def stream_generate_with_tools(self, contents: List[Dict], tools: List[Dict], temperature: float = 0.7, max_tokens: int = 32000):
        try:
            messages = []
            for content in contents:
                role = content.get("role", "user")
                text = content.get("text", "")
                messages.append({"role": role, "content": text})
            openai_tools = []
            for tool in tools:
                openai_tools.append({"type": "function", "function": tool})
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            for chunk in response:
                try:
                    choice = chunk.choices[0]
                    delta = getattr(choice, "delta", None) or choice.get("delta")
                    if delta:
                        # content tokens
                        if (hasattr(delta, "content") and delta.content) or (isinstance(delta, dict) and delta.get("content")):
                            text = delta.content if hasattr(delta, "content") else delta.get("content")
                            yield {"type": "token", "text": text}
                        # tool call streaming
                        tool_calls = getattr(delta, "tool_calls", None) or (delta.get("tool_calls") if isinstance(delta, dict) else None)
                        if tool_calls:
                            for tc in tool_calls:
                                fn = getattr(tc, "function", None) or tc.get("function")
                                name = getattr(fn, "name", None) if fn else (fn.get("name") if isinstance(fn, dict) else None)
                                args = getattr(fn, "arguments", None) if fn else (fn.get("arguments") if isinstance(fn, dict) else None)
                                if args or name:
                                    yield {"type": "tool_delta", "name": name, "arguments": args or ""}
                    # finish reason
                    finish = getattr(choice, "finish_reason", None) or choice.get("finish_reason")
                    if finish:
                        yield {"type": "finish", "reason": finish}
                except Exception:
                    continue
        except Exception as e:
            yield {"type": "error", "error": str(e)}

class DoubaoModel(BaseModel):
    """Doubao模型实现，使用OpenAI兼容格式"""
    
    def _initialize_client(self):
        """初始化Doubao客户端"""
        try:
            import openai
            self.client = openai.OpenAI(
                api_key=self.api_key,
                base_url="https://ark.cn-beijing.volces.com/api/v3"  # 豆包兼容接口
            )
            #self.model_type = "doubao"
        except ImportError:
            print("错误：未安装openai库，请运行 pip install openai")
            sys.exit(1)
    
    @monitor_model_call('model_name') if PROMETHEUS_AVAILABLE else lambda func: func
    def generate_content(self, prompt: str, temperature: float = 0.7, max_tokens: int = 32000) -> str:
        """使用Doubao生成内容"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Doubao生成内容失败: {e}")
            return f"生成失败: {str(e)}"

    def stream_generate_content(self, prompt: str, temperature: float = 0.7, max_tokens: int = 32000):
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            for chunk in response:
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
            yield ""
    
    @monitor_model_call('model_name') if PROMETHEUS_AVAILABLE else lambda func: func
    def generate_content_with_tools(self, contents: List[Dict], tools: List[Dict], temperature: int = 0.7, max_tokens: int = 32000) -> Dict[str, Any]:
        """使用Doubao和工具生成内容"""
        try:
            # 转换消息格式
            messages = []
            for content in contents:
                role = content.get("role", "user")
                text = content.get("text", "")
                messages.append({"role": role, "content": text})
            
            # 转换工具格式
            openai_tools = []
            for tool in tools:
                openai_tools.append({
                    "type": "function",
                    "function": tool
                })
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            # 提取函数调用信息
            function_call = None
            if response.choices[0].message.tool_calls:
                tool_call = response.choices[0].message.tool_calls[0]
                function_call = {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments
                }
            
            return {
                "text": response.choices[0].message.content,
                "function_call": function_call,
                "model_version": self.model_name,
                "usage_metadata": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "response_id": response.id
            }
        except Exception as e:
            print(f"Doubao生成内容失败: {e}")
            return {
                "text": f"生成失败: {str(e)}",
                "function_call": None,
                "model_version": None,
                "usage_metadata": None,
                "response_id": None
            }

    def stream_generate_with_tools(self, contents: List[Dict], tools: List[Dict], temperature: float = 0.7, max_tokens: int = 32000):
        try:
            messages = []
            for content in contents:
                role = content.get("role", "user")
                text = content.get("text", "")
                messages.append({"role": role, "content": text})
            openai_tools = []
            for tool in tools:
                openai_tools.append({"type": "function", "function": tool})
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            for chunk in response:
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

class QwenModel(BaseModel):
    """通义千问模型实现，使用OpenAI兼容格式"""
    
    def _initialize_client(self):
        """初始化通义千问客户端"""
        try:
            import openai
            self.client = openai.OpenAI(
                api_key=self.api_key,
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"  
            )
            # self.model_type = "qwen3"
        except ImportError:
            print("错误：未安装openai库，请运行 pip install openai")
            sys.exit(1)
        except Exception as e:
            print(f"初始化通义千问客户端失败: {e}")
            sys.exit(1)
    
    @monitor_model_call('model_name') if PROMETHEUS_AVAILABLE else lambda func: func
    def generate_content(self, prompt: str, temperature: float = 0.7, max_tokens: int = 32768) -> str:
        """使用Qwen生成内容"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Qwen生成内容失败: {e}")
            return f"生成失败: {str(e)}"

    def stream_generate_content(self, prompt: str, temperature: float = 0.7, max_tokens: int = 32768):
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            for chunk in response:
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
            yield ""
    
    @monitor_model_call('model_name') if PROMETHEUS_AVAILABLE else lambda func: func
    def generate_content_with_tools(self, contents: List[Dict], tools: List[Dict], temperature: int = 0.7, max_tokens: int = 32768) -> Dict[str, Any]:
        """使用Qwen和工具生成内容"""
        try:
            # 转换消息格式
            messages = []
            for content in contents:
                role = content.get("role", "user")
                # 确保角色值是Qwen API支持的值
                if role not in ["system", "user", "assistant", "tool"]:
                    role = "user"
                text = content.get("text", "")
                messages.append({"role": role, "content": text})
            
            # 转换工具格式
            openai_tools = []
            for tool in tools:
                openai_tools.append({
                    "type": "function",
                    "function": tool
                })
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            # 提取函数调用信息
            function_call = None
            if response.choices[0].message.tool_calls:
                tool_call = response.choices[0].message.tool_calls[0]
                function_call = {
                    "name": tool_call.function.name,
                    "arguments": tool_call.function.arguments
                }
            
            return {
                "text": response.choices[0].message.content,
                "function_call": function_call,
                "model_version": self.model_name,
                "usage_metadata": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "response_id": response.id
            }
        except Exception as e:
            print(f"Qwen生成内容失败: {e}")
            return {
                "text": f"生成失败: {str(e)}",
                "function_call": None,
                "model_version": None,
                "usage_metadata": None,
                "response_id": None
            }

    def stream_generate_with_tools(self, contents: List[Dict], tools: List[Dict], temperature: float = 0.7, max_tokens: int = 32768):
        try:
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
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True
            )
            for chunk in response:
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

class ModelManager:
    """模型管理器，负责创建和管理不同类型的模型"""
    
    def __init__(self):
        self._load_api_keys()
    
    def _load_api_keys(self):
        """加载API密钥"""
        self.api_keys = {
            "gemini": os.getenv("GEMINI_API_KEY"),
            "doubao": os.getenv("DOUBAO_API_KEY"),
            "qwen": os.getenv("DASHSCOPE_API_KEY")
        }
    
    def get_model(self, model_name: str) -> BaseModel:
        """根据模型名称获取模型实例"""
        # 根据模型名称识别模型类型
        model_type = self._identify_model_type(model_name)
        
        # 获取对应的API密钥
        api_key = self.api_keys.get(model_type)
        if not api_key:
            print(f"错误：未找到{model_type}的API密钥")
            sys.exit(1)
        
        # 创建模型实例
        if model_type == "gemini":
            model = GeminiModel(api_key, model_name)
        elif model_type == "doubao":
            model = DoubaoModel(api_key, model_name)
        elif model_type == "qwen":
            model = QwenModel(api_key, model_name)
        else:
            print(f"错误：不支持的模型类型 {model_type}")
            sys.exit(1)

        return model
    
    def _identify_model_type(self, model_name: str) -> str:
        """根据模型名称识别模型类型"""
        model_name_lower = model_name.lower()
        
        if "gemini" in model_name_lower:
            return "gemini"
        elif "doubao" in model_name_lower or "ep-" in model_name_lower:
            return "doubao"
        elif "qwen" in model_name_lower or "qwen-" in model_name_lower:
            return "qwen"
        else:
            print(f"错误：无法识别模型类型，模型名称 {model_name} 中不包含已知模型标识")
            sys.exit(1)
    

# 创建全局模型管理器实例
model_manager = ModelManager()