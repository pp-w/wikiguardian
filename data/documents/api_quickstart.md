# API 快速入门

## 概述
API 提供 RESTful 接口访问大模型能力。

## 认证
使用 API Key 进行认证，在请求头中传入：
```
Authorization: Bearer YOUR_API_KEY
```

## 基础用法

### Chat Completion
```python
from openai import OpenAI
client = OpenAI(
    api_key="your-api-key",
    base_url="https://api.example.com/v1"
)
response = client.chat.completions.create(
    model="default-model",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)
```

### 流式输出
设置 stream=True 参数即可：
```python
stream = client.chat.completions.create(
    model="default-model",
    messages=[{"role": "user", "content": "写一首诗"}],
    stream=True
)
for chunk in stream:
    print(chunk.choices[0].delta.content or "", end="")
```

## 模型列表
- default-model: 旗舰推理模型
- default-model-vision: 多模态模型
- default-model-tts: 语音合成模型

## 注意事项
1. API Key 请妥善保管，不要泄露
2. 免费额度用完后需要充值
3. 单次请求最大上下文为 128K tokens
