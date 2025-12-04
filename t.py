from tavily import TavilyClient
# 初始化客户端
client = TavilyClient(api_key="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")

# 执行搜索
response = client.search(
    query="人工智能最新进展",
    topic='general',
    country='china',
    max_results=2,
    include_raw_content='text'
)
print(response)

'''
{'query': '人工智能最新进展', 'follow_up_questions': None, 'answer': None, 
'images': [], 'results': [{'url': 'https://www.theverge.com/news/836212/openai-code-red-chatgpt', 
'title': 'OpenAI declares ‘code red’ as Google catches up in AI race - The Verge', 
'score': 0.40922078, 'published_date': 'Tue, 02 Dec 2025 11:40:07 GMT', 
'content': '# OpenAI declares ‘code red’ as Google catches up in AI race 
Chief executive Sam Altman reportedly declared a “code red” on Monday, 
urging staff to improve its flagship product ChatGPT, an indicator that 
the startup’s once-unassailable lead is eroding as competitors like Google 
and Anthropic close in. In the memo, reported by the *Wall Street Journal* 
and *The Information*, Altman said the company will be delaying initiatives 
like ads, shopping and health agents, and a personal assistant, Pulse, 
to focus on improving ChatGPT. Google’s AI user base is growing — helped 
by the success of popular tools like the Nano Banana image model — and its 
latest AI model, Gemini 3, blew past its competitors on many industry 
benchmarks and popular metrics.', 'raw_content': None},
'''