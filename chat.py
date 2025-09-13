from google import genai
from google.genai import types
from dotenv import load_dotenv
import os

# 允许模型调用的函数
from hot_topic import get_hot_topic
from pipeline import PodcastPipeline

# 定义获取热点的函数信息
get_hot_topic_declaration = {
    "name": "get_hot_topic",
    "description": "获取热点搜索的话题",
    "parameters": {
        "type": "object",
        "properties": {
            "num": {
                "type": "integer",
                "description": "Number of hot topics to get",
            },
        },
        "required": ["num"],
    },
}

# 定义生成播客的函数信息
gen_broadcast_declaration = {
    "name": "gen_broadcast",
    "description": "根据指定话题生成播客",
    "parameters": {
        "type": "object",
        "properties": {
            "specific_topic": {
                "type": "string",
                "description": "要生成播客的话题",
            },
        },
        "required": ["specific_topic"],
    },
}

# 从.env文件加载环境变量
load_dotenv()

# 获取Gemini API密钥
gemini_api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client()
tools = types.Tool(function_declarations=[get_hot_topic_declaration, gen_broadcast_declaration])
config = types.GenerateContentConfig(tools=[tools])


contents = [
    types.Content(
        role="user", parts=[types.Part(text="以'海南呼吁广大船东船长搜寻试验无人机'为题生成一篇播客")]
    )
]

# Send request with function declarations
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=contents,
    config=config,
)

print(response.candidates[0].content.parts[0].function_call)


# 提取 tool call 信息
tool_call = response.candidates[0].content.parts[0].function_call

if tool_call.name == "get_hot_topic":
    result = get_hot_topic(**tool_call.args)
    print(f"Function execution result: {result}")

if tool_call.name == "gen_broadcast":
    pipeline = PodcastPipeline()
    result = pipeline.broadcast_pipeline(**tool_call.args)
    print(f"Function execution result: {result}")
