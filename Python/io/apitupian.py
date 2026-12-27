# app.py
# encoding: utf-8
import os
import base64
import uuid
import time
import requests
from flask import Flask, request, jsonify
from auth_util import gen_sign_headers

app = Flask(__name__)

APP_ID = '2025765844'
APP_KEY = 'YOUR_IFLYTEK_APP_KEY'
URI = '/vivogpt/completions'
DOMAIN = 'api-ai.vivo.com.cn'
METHOD = 'POST'


@app.route('/api/describe_image', methods=['POST'])
def describe_image():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400

    img_file = request.files['image']
    image_bytes = img_file.read()
    b64_image = base64.b64encode(image_bytes).decode('utf-8')

    params = {'requestId': str(uuid.uuid4())}
    data = {
        'prompt': '你好',
        'sessionId': str(uuid.uuid4()),
        'requestId': params['requestId'],
        'model': 'vivo-BlueLM-V-2.0',
        "messages": [
            {
                "role": "user",
                "content": "data:image/JPEG;base64," + b64_image,
                "contentType": "image"
            },
            {
                "role": "user",
                "content": "描述图片的内容",
                "contentType": "text"
            }
        ],
    }

    headers = gen_sign_headers(APP_ID, APP_KEY, METHOD, URI, params)
    headers['Content-Type'] = 'application/json'

    try:
        url = f"http://{DOMAIN}{URI}"
        response = requests.post(url, json=data, headers=headers, params=params)
        if response.status_code == 200:
            result = response.json()
            # 提取关键信息，只返回图片描述内容
            description = result.get("data", {}).get("content", "")
            return jsonify({"description": description})
        else:
            return jsonify({'error': 'API request failed', 'details': response.text}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


from flask import send_from_directory
@app.route('/')
def index():
    return send_from_directory('.', 'tupian.html')



if __name__ == "__main__":
     app.run(debug=True)
