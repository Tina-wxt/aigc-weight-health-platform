import os
from flask import Flask, request, jsonify, session, send_file
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import requests
import logging
import re
from sqlalchemy import text
from datetime import date
import uuid
import time
from auth_util import gen_sign_headers
import traceback
import json
from websocket import create_connection, ABNF
from enum import IntEnum
from flask import current_app as app
from io import BytesIO
import base64
import wave
import io
import certifi

# import sys
# print("当前 Python 路径:", sys.executable)

APP_ID = '2025765844'
APP_KEY = 'YOUR_IFLYTEK_APP_KEY'
URI = '/vivogpt/completions'
DOMAIN = 'api-ai.vivo.com.cn'
METHOD = 'POST'
SUBMIT_URI = '/api/v1/task_submit'
QUERY_URI = '/api/v1/task_progress'
ENGINE_ID = 'short_audio_synthesis_jovi' 


voices = {
    "ShortTTS": [
        "vivoHelper", "yunye", "wanqing", "xiaofu",
        "yige_child", "yige", "yiyi", "xiaoming"
    ],
    "LongTTS": [
        "vivoHelper", "x2_yige", "x2_yige_news", "x2_yunye",
        "x2_yunye_news", "x2_M02", "x2_M05", "x2_M10",
        "x2_F163", "x2_F25", "x2_F22", "x2_F82"
    ],
    "Humanoid": [
        "F245_natural", "M24", "M193", "GAME_GIR_YG",
        "GAME_GIR_MB", "GAME_GIR_YJ", "GAME_GIR_LTY",
        "YIGEXIAOV", "FY_CANTONESE", "FY_SICHUANHUA", "FY_MIAOYU"
    ]
}

chosen_voice = voices['LongTTS'][4] 

app = Flask(__name__)
# CORS(app, supports_credentials=True, origins=['http://127.0.0.1', 'http://localhost', 'https://www.kexuejainfeila.cn','https://119.91.32.254'])
# CORS(app, supports_credentials=True,
#      origins=['http://127.0.0.1:3002', 'http://localhost:3002', 'https://www.kexuejainfeila.cn','https://kexuejainfeila.cn', 'https://119.91.32.254:3002'])
allowed_origins_str = os.environ.get('CORS_ORIGINS', 'https://www.kexuejainfeila.cn,kexuejainfeila.cn,https://kexuejainfeila.cn,https://119.91.32.254')
allowed_origins = [origin.strip() for origin in allowed_origins_str.split(',') if origin.strip()]

CORS(app, supports_credentials=True, origins=allowed_origins)
# allowed_origins = os.environ.get('CORS_ORIGINS', 'https://www.kexuejainfeila.cn').split(',')
# CORS(app, supports_credentials=True, origins=allowed_origins)

app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URI', 'mysql+mysqlconnector://hahaha:YOUR_DB_PASSWORD@localhost:3306/flaskauthdb')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your_secret_key'
db = SQLAlchemy(app)

with app.app_context():
    db.create_all()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 定义 User 模型
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    # health_plans = db.relationship('HealthPlan', backref='users', lazy=True)
    avatar = db.Column(db.String(255))  
    gender = db.Column(db.Enum('male', 'female', 'other', name='gender_enum'), nullable=False, default='other', comment='性别')
    birthday = db.Column(db.Date, nullable=True, comment='生日')
    height = db.Column(db.Numeric(5, 2), nullable=True, comment='身高 (单位：厘米)')
    weight = db.Column(db.Numeric(5, 2), nullable=True, comment='体重 (单位：千克)')

# 定义 HealthPlan 模型
class HealthPlan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100))
    content = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
conversation_history = {}
MAX_CONVERSATION_ROUNDS = 5  

def get_ai_response(question, user, history):

    instruction = (
        f"你是一个健康助手，下面是用户信息：姓名：{user.name}，性别：{user.gender}，生日：{user.birthday}，"
        f"身高：{user.height} 厘米，体重：{user.weight} 千克等同于公斤。（1 公斤等于 1 千克（kg），1 公斤等于 2 斤。）"
        f"根据用户当前的体重和身高，计算BMI以判断用户需要增重、减重还是维持体重。"
        f"若用户存在特殊疾病（如糖尿病、高血压等）或饮食禁忌，在方案中予以考虑并调整（默认为没有）。"
        f"为用户制定合适的方案，一般用户会选饮食、运动或医学建议这三种，按用户提问进行规划，未提及的不做方案。"
        f"涵盖每天早中晚的安排，【若用户要求是饮食方案，需明确食物和克数，且每日不重复；鸡蛋每日最多2个，不超过100克】。"
        f"运动则需标注项目和时间。避免使用英语，且不要只说一半。以下是用户的问题："
    )

    prompt = instruction + "\n" + question

    history.append({"role": "user", "content": prompt})
    history = history[-MAX_CONVERSATION_ROUNDS * 2:]

    payload = {
        "model": "vivo-BlueLM-TB-Pro",
        "sessionId": str(uuid.uuid4()),
        "prompt": prompt,
        "messages": history,
        "extra": {"temperature": 0.9}
    }

    params = {'requestId': str(uuid.uuid4())}
    headers = gen_sign_headers(APP_ID, APP_KEY, METHOD, URI, params)
    headers["Content-Type"] = "application/json"
    url = f"https://{DOMAIN}{URI}"


    try:
        start_time = time.time()
        # response = requests.post(url, json=payload, headers=headers, params={"requestId": str(uuid.uuid4())})
        response = requests.post(url, json=payload, headers=headers, params=params)
        end_time = time.time()

        if response.status_code == 200:
            res_obj = response.json()
            if res_obj["code"] == 0 and "data" in res_obj and "content" in res_obj["data"]:
                answer = res_obj["data"]["content"]
                logging.info(f"AI 返回的原始内容: {answer}")

                answer = re.sub(r'<[^>]+>', '', answer)
                answer = re.sub(r'#{1,}', ' ', answer).strip()
                answer = re.sub(r'\*\*', '♨', answer)
                answer = re.sub(r'^- ', '★', answer, flags=re.M)

                lines = answer.split('\n')
                for i, line in enumerate(lines):
                    if line.startswith('★'):
                        lines[i] = line.replace('♨', '☺')
                answer = '\n'.join(lines).replace('★', ' ')
                answer = answer.lstrip('-')

                print(f"请求耗时: {end_time - start_time:.2f}秒")
                return answer
            else:
                logging.error("API 响应无效或内容为空。")
                logging.info(f"API响应完整内容: {res_obj}")
                return None
        else:
            logging.error(f"请求失败，状态码: {response.status_code}, 响应: {response.text}")
            return None
    except requests.exceptions.RequestException as req_err:
        logging.error(f"请求错误发生: {req_err}")
    except Exception as e:
        logging.error(f"发生未知错误: {e}")
    return None

    
def get_ai_re(question):
    instruction = (
        f"千克等同于公斤。（1 公斤等于 1 千克（kg），1 公斤等于 2 斤。）"
        f"若用户存在特殊疾病（如糖尿病、高血压等）或饮食禁忌，在方案中予以考虑并调整（默认为没有）。"
        f"为用户制定合适的方案一般用户会选饮食或者运动或者医学建议这三个方案，按用户所需来制定方案没有提到的不用做计划，"
        f"涵盖每天早中晚的安排，【若用户要求是饮食方案，在用户定制方案的周期内饮食不完全相同（如果你提供的食物里有鸡蛋，"
        f"那么一天的鸡蛋量不超过2个，小于或等于100g）且明确食物及克数】运动说明运动所需时间和项目。"
        f"回答需完整且避免使用英语并且不要回复你的思考，直接给出方案。以下是用户的问题："
    )

    prompt = instruction + "\n" + question
    session_id = str(uuid.uuid4())
    request_id = str(uuid.uuid4())

    payload = {
        'prompt': prompt,
        'model': 'vivo-BlueLM-TB-Pro',
        'sessionId': session_id,
        'extra': {
            'temperature': 0.9
        }
    }

    headers = gen_sign_headers(APP_ID, APP_KEY, METHOD, URI, {'requestId': request_id})
    headers['Content-Type'] = 'application/json'

    try:
        start_time = time.time()
        url = f"https://{DOMAIN}{URI}"
        response = requests.post(url, json=payload, headers=headers, params={'requestId': request_id})
        end_time = time.time()

        if response.status_code == 200:
            res_obj = response.json()
            if res_obj['code'] == 0 and res_obj.get('data'):
                answer = res_obj['data']['content']
                logging.info(f"AI 返回的原始内容: {answer}")

                answer = re.sub(r'<[^>]+>', '', answer)
                answer = re.sub(r'#{1,}', ' ', answer).strip()
                answer = re.sub(r'\*\*', '♨', answer)
                answer = re.sub(r'^- ', '★', answer, flags=re.M)

                lines = answer.split('\n')
                for i, line in enumerate(lines):
                    if line.startswith('★'):
                        lines[i] = line.replace('♨', '☺')
                answer = '\n'.join(lines).replace('★', ' ')
                answer = answer.lstrip('-')
                return answer
            else:
                logging.error("API 响应无效或内容为空。")
                return None
        else:
            logging.error(f"请求失败，状态码: {response.status_code}，响应: {response.text}")
            return None
    except requests.exceptions.RequestException as req_err:
        logging.error(f"请求错误发生: {req_err}")
    except Exception as e:
        logging.error(f"发生未知错误: {e}")
    return None
    
@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json()
    question = data.get('message')
    user_id = data.get('username') 
    user = User.query.filter_by(id=user_id).first()
    if question:
        if user:
            history = conversation_history.get(user_id, [])
            answer = get_ai_response(question, user,history)
            if answer:
                # history.append({"role": "user", "content": question})
                history.append({"role": "assistant", "content": answer})
                conversation_history[user_id] = history
                if len(history) >= MAX_CONVERSATION_ROUNDS * 2:  
                    conversation_history[user_id] = [] 
            return jsonify({"response": answer if answer else "未获取到有效的回答内容。"})
        else:
            answer = get_ai_re(question)
            return jsonify({"response": answer if answer else "未获取到有效的回答内容。"})
    return jsonify({"response": "请提供有效的问题。"}), 400
    
@app.route('/api/save-plan', methods=['POST'])
def save_plan():
    try:
        data = request.get_json()
        app.logger.info(f"保存请求数据: {data}")
        if not data or 'content' not in data:
            return jsonify({"message": "请求必须包含content字段"}), 400
        
        content = data['content'].strip()
        title = data.get('title', f"健康方案 {datetime.now().strftime('%Y-%m-%d')}").strip()
        user_id = data.get('id')
        
        if not user_id:
            return jsonify({"message": "用户ID不能为空"}), 400
        
        if len(content) < 20:
            return jsonify({"message": "方案内容过短，请生成更详细的方案"}), 400
        
        today = date.today()
        existing_plan = HealthPlan.query.filter(
            HealthPlan.user_id == user_id,
            db.func.date(HealthPlan.created_at) == today
        ).first()
        
        if existing_plan:
            existing_plan.content = content
            existing_plan.title = title
            db.session.commit()
            app.logger.info(f"方案更新成功，ID: {existing_plan.id}")
            return jsonify({"message": "更新成功", "plan_id": existing_plan.id}), 200
        else:
            new_plan = HealthPlan(title=title, content=content, user_id=user_id)
            db.session.add(new_plan)
            db.session.commit()
            app.logger.info(f"方案保存成功，ID: {new_plan.id}")
            return jsonify({"message": "保存成功", "plan_id": new_plan.id}), 200
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"保存失败: {str(e)}", exc_info=True)
        return jsonify({"message": f"服务器错误: {str(e)}"}), 500



def submit():
    method = 'POST'
    params = {}
    data = {
        'height': 1024,
        'width': 768,
        'prompt': '一个健康平台的海报',
        'styleConfig': '7a0079b5571d5087825e52e26fc3518b',
        'userAccount': 'thisistestuseraccount',
        'dataId': 'test123456abcdef',  # 添加唯一ID字段
        'businessCode': 'pc'
    }

    headers = gen_sign_headers(APP_ID, APP_KEY, method, SUBMIT_URI, params)
    headers['Content-Type'] = 'application/json'

    url = f'https://{DOMAIN}{SUBMIT_URI}'
    response = requests.post(url, data=json.dumps(data), headers=headers)
    if response.status_code == 200:
        res = response.json()
        print('提交响应：', res)
        if res.get('code') == 200 or res.get('code') == '200':
            return res['result']['task_id']
        else:
            print('提交接口返回错误码:', res.get('code'), res.get('msg'))
    else:
        print(response.status_code, response.text)
    return None


def progress(task_id, timeout=300, interval=10):
    import json
    start_time = time.time()

    while True:
        method = 'GET'
        params = {'task_id': task_id}
        headers = gen_sign_headers(APP_ID, APP_KEY, method, QUERY_URI, params)
        uri_params = '&'.join([f'{k}={v}' for k, v in params.items()])
        url = f'https://{DOMAIN}{QUERY_URI}?{uri_params}'

        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            res = response.json()
            print(json.dumps(res, indent=2, ensure_ascii=False))
            status = res.get("result", {}).get("status")
            print(f'当前状态：{status}，耗时：{round(time.time() - start_time)} 秒')

            if str(res.get('code')) == '200':
                result = res.get('result', {})
                status = result.get('status')
                print(f'当前状态：{status}，耗时：{round(time.time() - start_time)} 秒')

                if status == 2:
                    print('✅ 任务完成')
                    print('图片地址：', result['images_url'][0])
                    return result
                elif status in (3, 4):
                    print('任务失败或被取消')
                    return None
                else:
                    eta = result.get('task_eta', 5)
                    print(f'等待中（预计 {eta} 秒）...')
            else:
                print('接口错误：', res.get("msg"))
        else:
            print('请求失败:', response.status_code, response.text)

        if time.time() - start_time > timeout:
            print('⏱️ 等待超时')
            return None

        time.sleep(interval)

def query_task_progress(task_id):
    method = 'GET'
    params = {'task_id': task_id}
    headers = gen_sign_headers(APP_ID, APP_KEY, method, QUERY_URI, params)
    uri_params = '&'.join([f'{k}={v}' for k, v in params.items()])
    url = f'https://{DOMAIN}{QUERY_URI}?{uri_params}'

    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        res = response.json()
        return res
    return None

def submit_task_to_vivo():
    method = 'POST'
    params = {}
    data = {
        'height': 1024,
        'width': 768,
        'prompt': '一个健康平台的海报',
        'styleConfig': '7a0079b5571d5087825e52e26fc3518b',
        'userAccount': 'thisistestuseraccount',
        'dataId': 'test123456abcdef',
        'businessCode': 'pc'
    }
    headers = gen_sign_headers(APP_ID, APP_KEY, method, SUBMIT_URI, params)
    headers['Content-Type'] = 'application/json'

    url = f'https://{DOMAIN}{SUBMIT_URI}'
    response = requests.post(url, data=json.dumps(data), headers=headers)
    if response.status_code == 200:
        res = response.json()
        if res.get('code') == 200 or res.get('code') == '200':
            return res['result']['task_id']
    return None

def submit_task_to_vivo_with_prompt(prompt_text):
    method = 'POST'
    params = {}
    data = {
        'height': 1024,
        'width': 768,
        'prompt': prompt_text,
        'styleConfig': '7a0079b5571d5087825e52e26fc3518b',
        'userAccount': 'thisistestuseraccount',
        'dataId': 'test123456abcdef',
        'businessCode': 'pc'
    }
    headers = gen_sign_headers(APP_ID, APP_KEY, method, SUBMIT_URI, params)
    headers['Content-Type'] = 'application/json'

    url = f'https://{DOMAIN}{SUBMIT_URI}'
    response = requests.post(url, data=json.dumps(data), headers=headers)
    if response.status_code == 200:
        res = response.json()
        if res.get('code') == 200 or res.get('code') == '200':
            return res['result']['task_id']
    return None

def build_ai_poster_prompt(user_data):
    user_name = user_data.get('userName', '用户')
    date = user_data.get('date', '今天')
    completion = user_data.get('completion', 0)
    mood = user_data.get('moodEmoji', '')
    notes = user_data.get('notes', '')
    satisfaction = user_data.get('satisfactionRating', '未评价')
    feedback = user_data.get('feedback', '无')
    
    prompt = f"""
蓝色调健康主题海报，风格简洁清新且专业，整体排版美观且协调。
海报仅展示“打卡”二字和“智愈有方•减重有章”官方标识，字体简洁大方，不抢主视觉。
用户名字需突出显示，清晰易读。

用户打卡数据请通过图案、图标、进度环、条形图、笑脸表情或其他直观视觉元素表现，不直接显示文字内容。
比如用进度圈表示完成度，用彩色表情符号表示心情，用图形化符号表现满意度评分，感想和反馈用抽象符号或装饰元素代替。
整体风格以蓝色为主色调，简洁不繁杂，视觉重点突出健康和活力感。

请不要出现任何乱码和多余文字，仅用图形和简短文字传达信息。：
- 用户名：{user_name}
- 日期：{date}
- 完成度：{completion}%
- 心情：{mood}
- 感想：{notes}
- 满意度评分：{satisfaction}
- 反馈：{feedback}
"""

    return prompt

@app.route('/api/generate-poster', methods=['POST'])
def generate_poster():
    try:
        user_data = request.get_json()
        
        # 构造智能 prompt
        prompt_text = build_ai_poster_prompt(user_data)
        
        # 提交 AI 任务
        task_id = submit_task_to_vivo_with_prompt(prompt_text)
        if not task_id:
            return jsonify({'success': False, 'msg': '提交生成任务失败'}), 500

        # 轮询任务完成（建议用线程或前端轮询优化）
        result = progress(task_id, timeout=120, interval=5)
        if not result or 'images_url' not in result:
            return jsonify({'success': False, 'msg': '图像生成失败'}), 500

        return jsonify({'success': True, 'imageUrl': result['images_url'][0]})

    except Exception as e:
        app.logger.error('生成海报失败：%s\n%s', e, traceback.format_exc())
        return jsonify({'success': False, 'msg': '后端异常'}), 500

@app.route('/api/generate-avatar', methods=['POST'])
def generate_avatar():
    try:
        data = request.get_json()
        name = data.get('name', '')
        desc = data.get('description', '')
        if not name or not desc:
            return jsonify({'success': False, 'avatars': [], 'message': '缺少name或description'}), 400

        prompt = f"头像设计，代表{name}的形象。描述关键词：{desc}。无文字，纯图像风格，现代感，干净背景。"

        task_id = submit_task_to_vivo_with_prompt(prompt)
        if not task_id:
            return jsonify({'success': False, 'avatars': [], 'message': '提交任务失败'}), 500

        images = progress(task_id)
        if images:
            return jsonify({'success': True, 'avatars': images, 'message': '生成成功'})
        else:
            return jsonify({'success': False, 'avatars': [], 'message': '生成失败'}), 500

    except Exception as e:
        app.logger.error(f'生成头像异常: {e}', exc_info=True)
        return jsonify({'success': False, 'avatars': [], 'message': '服务器内部错误'}), 500
        

def get_ai(question):
    instruction = (
        f"你是专业的锻炼语音引导助手，需按照以下结构为用户提供全程锻炼指导："
        f"语言风格口语化，符合清晰流畅的语音节奏，每段间隔 1 秒，关键词通过换行或空格自然突出重音（无需特殊符号）。"
        f"严格按「开始前准备→分时段动作指导（按运动阶段划分时间，如热身 / 适应 / 强化 / 收尾）→结束放松引导→总结提示」的流程设计内容。"
        f"每个环节包含具体动作描述、时间 / 频率 / 幅度等量化指标、姿势呼吸要点，避免使用英语，直接输出可执行方案，不添加额外说明。以下是用户的运动项目："
    )

    prompt = instruction + "\n" + question
    session_id = str(uuid.uuid4())
    request_id = str(uuid.uuid4())

    payload = {
        'prompt': prompt,
        'model': 'vivo-BlueLM-TB-Pro',
        'sessionId': session_id,
        'extra': {
            'temperature': 0.9
        }
    }

    headers = gen_sign_headers(APP_ID, APP_KEY, METHOD, URI, {'requestId': request_id})
    headers['Content-Type'] = 'application/json'

    try:
        start_time = time.time()
        url = f"https://{DOMAIN}{URI}"
        response = requests.post(url, json=payload, headers=headers, params={'requestId': request_id})
        end_time = time.time()

        if response.status_code == 200:
            res_obj = response.json()
            if res_obj['code'] == 0 and res_obj.get('data'):
                answer = res_obj['data']['content']
                logging.info(f"AI 返回的原始内容: {answer}")

                answer = re.sub(r'<[^>]+>', '', answer)
                answer = re.sub(r'#{1,}', ' ', answer).strip()
                answer = re.sub(r'\*\*', '♨', answer)
                answer = re.sub(r'^- ', '★', answer, flags=re.M)

                lines = answer.split('\n')
                for i, line in enumerate(lines):
                    if line.startswith('★'):
                        lines[i] = line.replace('♨', '☺')
                answer = '\n'.join(lines).replace('★', ' ')
                answer = answer.lstrip('-')
                return answer
            else:
                logging.error("API 响应无效或内容为空。")
                return None
        else:
            logging.error(f"请求失败，状态码: {response.status_code}，响应: {response.text}")
            return None
    except requests.exceptions.RequestException as req_err:
        logging.error(f"请求错误发生: {req_err}")
    except Exception as e:
        logging.error(f"发生未知错误: {e}")
    return None

class AueType(IntEnum):
    PCM = 0
    OPUS = 1

import certifi

class TTS:
    def __init__(self, app_id=None, app_key=None, engineid='tts_humanoid_lam'):
        self._appid = app_id or os.getenv('APP_ID')
        self._app_key = app_key or os.getenv('APP_KEY')
        self._engineid = engineid
        self._ws = None

    def open(self, domain="wss://api-ai.vivo.com.cn"):
        uri = "/tts"
        system_time = str(int(time.time()))
        params = {
            "engineid": self._engineid,
            "system_time": system_time,
            "user_id": "userX",
            "model": "modelX",
            "product": "productX",
            "client_version": "0",
            "system_version": "0",
            "package": "packageX",
            "sdk_version": "0",
            "android_version": "9"
        }
        headers_dict = gen_sign_headers(app_id=self._appid, app_key=self._app_key, method='GET', uri=uri, query=params)
        headers_dict["vaid"] = "123456789"

        # 转成列表格式，WebSocket create_connection 要求
        headers_list = [f"{k}: {v}" for k, v in headers_dict.items()]

        param_str = '?' + '&'.join(f'{k}={v}' for k, v in params.items())
        url = domain + uri + param_str
        print("Connecting to:", url)
        try:
            self._ws = create_connection(
                url,
                header=headers_list,
                sslopt={"ca_certs": certifi.where()}  # 指定 CA 证书路径
            )
        except Exception as e:
            print("Connection error:", e)
            return None
        code, data = self._ws.recv_data(True)
        return self._ws
    def gen_radio(self, text='你好', vcn=chosen_voice, aue=AueType.PCM, extra={}):
        if self._ws is None:
            print("WebSocket未连接")
            return None
        obj = {
            "speed": 60,
            "text": base64.b64encode(text.encode('utf-8')).decode('utf-8'),
            "auf": 'audio/L16;rate=24000',
            "vcn": vcn,
            "volume": 30,
            "aue": aue,
            "sfl": 1,
            "reqId": int(round(time.time() * 1000))
        }
        obj.update(extra)
        self._ws.send(json.dumps(obj))
        print("请求文本发送完毕:", json.dumps(obj))
        audio_buff = b''
        while True:
            code, data = self._ws.recv_data(True)
            if code == ABNF.OPCODE_PONG:
                continue
            elif code == ABNF.OPCODE_CLOSE:
                print('连接关闭')
                break
            elif code == ABNF.OPCODE_TEXT:
                jre = json.loads(data)
                if jre.get("error_code", -1) != 0:
                    print("接口错误:", jre)
                    break
                if 'data' not in jre:
                    print("无音频数据，继续接收...")
                    continue
                audio_chunk = base64.b64decode(jre["data"].get("audio", ""))
                audio_buff += audio_chunk
                if jre["data"].get("status") == 2:  
                    print("合成完成")
                    break
            else:
                print("未知数据类型:", code)
                break
        return audio_buff



def pcm2wav(pcmdata: bytes, channels=1, bits=16, sample_rate=24000):
    if bits % 8 != 0:
        raise ValueError("bits % 8 must == 0. now bits:" + str(bits))
    io_fd = io.BytesIO()
    wavfile = wave.open(io_fd, 'wb')
    wavfile.setnchannels(channels)
    wavfile.setsampwidth(bits // 8)
    wavfile.setframerate(sample_rate)
    wavfile.writeframes(pcmdata)
    wavfile.close()
    io_fd.seek(0)
    return io_fd
    
tts_engine = TTS(app_id='2025765844', app_key='YOUR_IFLYTEK_APP_KEY', engineid='tts_humanoid_lam')
if tts_engine.open() is None:
    print("WebSocket连接失败")
    exit(1)


@app.route('/api/generate-audio', methods=['POST'])
def generate_audio():
    try:
        data = request.get_json()
        task = data.get('content', '').strip()
        if not task:
            return jsonify({"message": "缺少任务内容"}), 400

        # Step 1: AI 返回锻炼语句
        ai_text = get_ai(task)
        if not ai_text:
            app.logger.error("AI 生成失败")
            return jsonify({"message": "AI 生成失败"}), 500

        # Step 2: 文本转语音
        tts = TTS(app_id=APP_ID, app_key=APP_KEY, engineid=ENGINE_ID)
        if tts.open() is None:
            app.logger.error("TTS 连接失败")
            return jsonify({"message": "TTS 连接失败"}), 500

        pcm_data = tts.gen_radio(text=ai_text, vcn=chosen_voice)
        if not pcm_data:
            app.logger.error("语音生成失败，无PCM数据")
            return jsonify({"message": "语音生成失败"}), 500

        # Step 3: PCM 转 WAV
        wav_io = pcm2wav(pcm_data)

        # Step 4: 返回音频文件（直接二进制流）
        return send_file(
            wav_io,
            download_name='voice.wav',
            mimetype='audio/wav',
            as_attachment=False
        )

    except Exception:
        # 打印详细异常堆栈
        err_msg = traceback.format_exc()
        app.logger.error(f"生成语音失败，异常堆栈：\n{err_msg}")
        return jsonify({"message": "服务器内部错误"}), 500

        

@app.route('/audios/<filename>')
def get_audio(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)
    
@app.route('/health')
def health_check():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "running", "database": "connected"})
    except Exception:
        return jsonify({"status": "running", "database": "disconnected"}), 500

@app.route('/api/check-login', methods=['GET'])
def check_login():
    is_logged_in = 'users' in session
    return jsonify({'isLoggedIn': is_logged_in})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=3001, ssl_context=('/www/server/panel/vhost/ssl/www.kexuejainfeila.cn/fullchain.pem', '/www/server/panel/vhost/ssl/www.kexuejainfeila.cn/privkey.pem'))
