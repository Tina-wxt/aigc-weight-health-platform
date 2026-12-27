from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import logging
import re

app = Flask(__name__)
CORS(app)  # 添加 CORS 支持

# 配置日志记录
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_ai_response(question, api_token):
    url = "https://api.siliconflow.cn/v1/chat/completions"

    payload = {
        "model": "Qwen/QwQ-32B",
        "messages": [
            {
                "role": "user",
                "content": question
            }
        ],
        "stream": False,
        "max_tokens": 1024,
        "stop": None,
        "temperature": 0.5,
        "top_p": 0.9,
        "top_k": 50,
        "frequency_penalty": 0.5,
        "n": 1,
        "response_format": {"type": "text"}
    }

    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()
        response_data = response.json()
        if response_data.get("choices") and response_data["choices"][0].get("message"):
            answer = response_data["choices"][0]["message"].get("content") or response_data["choices"][0].get(
                "reasoning_content")
            # 简单清理 HTML 标签
            answer = re.sub(r'<[^>]+>', '', answer)
            return answer
        else:
            logging.error("未获取到有效的回答内容。")
            return None
    except requests.exceptions.HTTPError as http_err:
        logging.error(f"HTTP 错误发生: {http_err}")
        logging.error(response.text)
    except requests.exceptions.RequestException as req_err:
        logging.error(f"请求错误发生: {req_err}")
    except ValueError as value_err:
        logging.error(f"解析 JSON 时发生值错误: {value_err}")
    except Exception as e:
        logging.error(f"发生未知错误: {e}")
    return None


@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json()
    question = data.get('message')
    api_token = "YOUR_API_TOKEN"  # 替换为你自己的真实 API 密钥
    if question:
        answer = get_ai_response(question, api_token)
        if answer:
            return jsonify({"response": answer})
        else:
            return jsonify({"response": "未获取到有效的回答内容。"}), 500
    else:
        return jsonify({"response": "请提供有效的问题。"}), 400


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3001)
    