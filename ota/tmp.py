

#python openai库调用方法
from openai import OpenAI
client = OpenAI(
    api_key="sk-ZSU1mfs7Rk3bSf7B-55WoQ", #中台APIkey
    base_url="http://mogoseekapi.zhidaoauto.com", #调用地址
)
 
messages = [{"role": "user", "content": "你吃了吗"}]
completion = client.chat.completions.create(
  model="Qwen2.5-VL-32B-Instruct",#参数位
  messages=messages,
  stream=True #开启流式响应
)
# 遍历流式响应，逐块提取内容
for chunk in completion:
    content = chunk.choices[0].delta.content
    if content:  # 过滤空内容
        print(content, end="", flush=True)  # 逐词连续打印
# print(completion)