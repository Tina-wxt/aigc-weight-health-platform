from flask import Flask, request, jsonify, session ,Blueprint
from flask_sqlalchemy import SQLAlchemy
import sqlalchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_cors import CORS
import os
from werkzeug.utils import secure_filename
from datetime import datetime
import sys
import logging
import requests
import re
from datetime import datetime, timedelta
from tenacity import retry, stop_after_attempt, wait_fixed
import random
from sqlalchemy.exc import OperationalError, ProgrammingError
import time
from auth_util import gen_sign_headers
from auth_util import gen_sign_headers 
import traceback
import json
import uuid


APP_ID = '2025765844'
APP_KEY = 'YOUR_IFLYTEK_APP_KEY'
URI = '/vivogpt/completions'
DOMAIN = 'api-ai.vivo.com.cn'
METHOD = 'POST'
SUBMIT_URI = '/api/v1/task_submit'
QUERY_URI = '/api/v1/task_progress'
print("当前 Python 路径:", sys.executable)
print("模块搜索路径:", sys.path)

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URI',
                                                      'mysql+mysqlconnector://hahaha:YOUR_DB_PASSWORD@localhost:3306/flaskauthdb')
DB_CONNECTION_STRING = os.getenv('DB_CONNECTION_STRING', 'mysql+mysqlconnector://hahaha:YOUR_DB_PASSWORD@localhost:3306/flaskauthdb')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'default_secret_key')
app.config['UPLOAD_FOLDER'] = '/kxjf/kxjf/副本/python/uploads/avatars'
db = SQLAlchemy(app)
# CORS(app, supports_credentials=True,
#      origins=['http://127.0.0.1:3002', 'http://localhost:3002', 'https://www.kexuejainfeila.cn','https://kexuejainfeila.cn', 'https://119.91.32.254:3002'])
# CORS(app, supports_credentials=True, origins=['http://127.0.0.1', 'http://localhost', 'https://www.kexuejainfeila.cn','https://119.91.32.254'])
# allowed_origins = os.environ.get('CORS_ORIGINS', 'https://www.kexuejainfeila.cn','https://kexuejainfeila.cn',).split(',')
# CORS(app, supports_credentials=True, origins=allowed_origins)
allowed_origins_str = os.environ.get('CORS_ORIGINS', 'https://www.kexuejainfeila.cn,kexuejainfeila.cn,https://kexuejainfeila.cn,https://119.91.32.254')
allowed_origins = [origin.strip() for origin in allowed_origins_str.split(',') if origin.strip()]

CORS(app, supports_credentials=True, origins=allowed_origins)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

default_gender = "other"
default_birthday = "1995-06-15"
default_height = 170
default_weight = 56
default_introduction = '此人很神秘，这里什么都没有'

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    avatar = db.Column(db.String(255))
    gender = db.Column(db.Enum('male', 'female', 'other', name='gender_enum'), nullable=False, default='other',
                      comment='性别')
    birthday = db.Column(db.Date, nullable=True, comment='生日')
    height = db.Column(db.Numeric(5, 2), nullable=True, comment='身高 (单位：厘米)')
    weight = db.Column(db.Numeric(5, 2), nullable=True, comment='体重 (单位：千克)')
    introduction = db.Column(db.Text, nullable=True, comment='个人简介')

class CheckIn(db.Model):
    __tablename__ = 'check_ins'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rating = db.Column(db.SmallInteger, nullable=False)
    completion = db.Column(db.Numeric(5, 2), nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('check_ins', lazy='dynamic'))
    
class Suggestion(db.Model):
    __tablename__ ='feedback'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, nullable=False)
    satisfaction_rating = db.Column(db.SmallInteger, nullable=False)
    mood_impact = db.Column(db.Enum('none', 'positive', 'negative'), nullable=False)
    suggestions = db.Column(db.Text, nullable=True)
    feedback_date = db.Column(db.DateTime, default=datetime.utcnow)  
    
    
class Daily(db.Model):
    __tablename__ = 'daily'
    id = db.Column(db.Integer, primary_key=True)
    health_plan_id = db.Column(db.Integer, db.ForeignKey('health_plan.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    date = db.Column(db.Date)
    exercise = db.Column(db.Text)
    diet = db.Column(db.Text)
    
class HealthPlan(db.Model):
    __tablename__ = 'health_plan'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100))
    content = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Post(db.Model):
    __tablename__ = 'posts'
    post_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, nullable=False)
    user_avatar = db.Column(db.String(255), nullable=False)
    user_create_time = db.Column(db.TIMESTAMP, server_default=db.func.current_timestamp())
    content = db.Column(db.Text, nullable=False)
    likes = db.Column(db.Integer, default=0)
    user_name = db.Column(db.String(50), nullable=False)
    post_images = db.Column(db.Text)
    exercise = db.Column(db.SmallInteger, default=0)
    diet = db.Column(db.SmallInteger, default=0)
    sleep = db.Column(db.SmallInteger, default=0)
    check_in_completion = db.Column(db.Numeric(5, 2), nullable=False)
    def to_dict(self):
        return {
            'id': self.post_id,
            'user_id': self.user_id,
            'user_avatar': self.user_avatar,
            'user_create_time': str(self.user_create_time),
            'content': self.content,
            'likes': self.likes,
            'user_name': self.user_name,
            'post_images': self.post_images,
            'exercise': self.exercise,
            'diet': self.diet,
            'sleep': self.sleep,
            'check_in_completion': self.check_in_completion
        }


class Comment(db.Model):
    __tablename__ = 'comments'
    comment_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.post_id'), nullable=False, index=True)
    comment_user_name = db.Column(db.String(50), nullable=False)
    comment_content = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)  
    
    def to_dict(self):
        return {
            'id': self.comment_id,
            'post_id': self.post_id,
            'user': self.comment_user_name,
            'content': self.comment_content,
            'created_at': self.created_at.isoformat()  
        }
    
class UserLike(db.Model):
    __tablename__ = 'userlike'
    user_id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, primary_key=True, index=True)

    
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def remove_duplicate_posts():
    try:
        engine = sqlalchemy.create_engine(DB_CONNECTION_STRING)
        with engine.connect() as connection:
            select_statement = sqlalchemy.text("SELECT * FROM posts")
            result = connection.execute(select_statement)
            posts = [dict(row._mapping) for row in result]

            unique_posts = []
            unique_keys = set()

            post_ids_to_delete = [] 

            for post in posts:
                key = tuple((k, v) for k, v in post.items() if k not in ['post_id', 'user_create_time'])
                logging.info(f"当前帖子: {post}")
                logging.info(f"当前 key: {key}")
                logging.info(f"当前 unique_keys: {unique_keys}")

                if key not in unique_keys:
                    unique_posts.append(post)
                    unique_keys.add(key)
                else:
                    post_ids_to_delete.append(post['post_id'])  

            if post_ids_to_delete:
                logging.info(f"要删除的 post_id: {post_ids_to_delete}")
                id_str = ','.join(str(id) for id in post_ids_to_delete)
                delete_statement = sqlalchemy.text(f"DELETE FROM posts WHERE post_id IN ({id_str})")
                try:
                    connection.execute(delete_statement)
                    connection.commit()
                    logging.info("重复数据已成功删除")
                except Exception as e:
                    logging.error(f"删除重复数据时出错: {e}")
                    connection.rollback()
            else:
                logging.info("没有发现重复数据")

            logging.info({"unique_posts": unique_posts})
            return unique_posts

    except OperationalError as oe:
        logging.error(f"数据库操作错误: {oe}")
    except ProgrammingError as pe:
        logging.error(f"SQL 编程错误: {pe}")
    except Exception as e:
        logging.error(f"未知错误: {e}")
@app.route('/api/comments/<int:post_id>', methods=['GET'])
def get_comments(post_id):
    comments = Comment.query.filter_by(post_id=post_id).all()
    comment_list = [comment.to_dict() for comment in comments]
    return jsonify(comment_list)

@app.route('/api/posts', methods=['GET'])
def get_posts():
    posts = Post.query.all()
    post_list = [post.to_dict() for post in posts]
    return jsonify(post_list)


def generate_random_diet():
    breakfast_options = [
        "全麦面包（2片） + 鸡蛋（一个） + 牛奶（一袋牛奶）",
        "鸡蛋煎饼（半杯鸡蛋煎饼） + 小麦花茶",
        "300g豆浆 + 100g牛奶 + 300g胡萝卜"
    ]
    lunch_options = [
        "蔬菜（胡萝卜 2根、西兰花 100g） + 鱼肉 250g + 豆腐 250g",
        "柑橘类水果（两块柑橘或两块橘子） + 黄瓜 100g",
        "香蕉 一整根"
    ]
    dinner_options = [
        "蔬菜沙拉（生菜 100g、番茄 100g） + 鸡胸肉 200g",
        "水果拼盘（苹果 1个、橙子 1个）",
        "燕麦粥（燕麦 50g） + 酸奶（100g）"
    ]

    breakfast = random.choice(breakfast_options)
    lunch = random.choice(lunch_options)
    dinner = random.choice(dinner_options)

    return f"早餐：{breakfast}\n午餐：{lunch}\n晚餐：{dinner}"

def get_ai_response(question, api_token):
    url = "https://api.siliconflow.cn/v1/chat/completions"
    payload = {
        "model": "deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B",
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
        logging.info(f"发送请求到 AI 接口，问题: {question}")
        response = requests.post(url, json=payload, headers=headers, timeout=160)
        response.raise_for_status()
        response_data = response.json()
        logging.info(f"AI 接口原始返回数据: {response_data}")
        if response_data.get("choices") and response_data["choices"][0].get("message"):
            answer = response_data["choices"][0]["message"].get("content") or response_data["choices"][0].get("reasoning_content")
            logging.info(f"AI 返回内容: {answer}")
            answer = re.sub(r'<[^>]+>', '', answer)
            answer = re.sub(r'#{3,}', '', answer).strip()
            answer = re.sub(r'\*\*', '', answer)
            answer = answer.replace('-', '')
            return answer
        else:
            logging.error("未获取到有效的回答内容。")
            return None
    except requests.exceptions.HTTPError as http_err:
        logging.error(f"HTTP 错误: {http_err}")
    except requests.exceptions.RequestException as req_err:
        logging.error(f"请求错误: {req_err}")
    except requests.exceptions.Timeout:
        logging.error("请求超时，请检查网络连接或调整超时时间。")
    except ValueError as value_err:
        logging.error(f"解析 JSON 错误: {value_err}")
    except Exception as e:
        logging.error(f"发生未知错误: {e}")
        
        
@app.route('/api/user/<int:user_id>', methods=['GET', 'POST'])
def get_user(user_id):
    user = User.query.get(user_id)
    if user:
        return jsonify({'userName': user.name, 'email': user.email, 'avatar': user.avatar})
    return jsonify({'message': '未找到对应的用户'}), 404



    return None
    
@app.route('/api/register', methods=['POST'])
def register():
    if 'avatar' not in request.files:
        return jsonify({'success': False, 'message': '请上传头像'}), 400

    file = request.files['avatar']
    if file.filename == '':
        return jsonify({'success': False, 'message': '没有选择头像文件'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        print(filename)
        file_patho = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file_path = os.path.join('uploads/avatars', filename)

        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

        file.save(file_patho)
    else:
        return jsonify({'success': False, 'message': '头像文件类型不允许'}), 400

    name = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')

    if not name or not email or not password:
        return jsonify({'success': False, 'message': '请提供完整的注册信息'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'message': '邮箱已注册'}), 400

    password_hash = generate_password_hash(password)
    new_user = User(name=name, email=email, password=password_hash, avatar=file_path)
    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({'success': True, 'message': '注册成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': '注册失败，请稍后再试'}), 500


@app.route('/api/login', methods=['GET', 'POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({'success': False, 'message': '请输入邮箱和密码'}), 400

    user = User.query.filter_by(email=email).first()

    if user and check_password_hash(user.password, password):
        session['user_id'] = user.id
        session['user'] = {
            'id': user.id,
            'name': user.name,
            'gender': user.gender if user.gender else default_gender,
            'birthday': str(user.birthday) if user.birthday else default_birthday,
            'height': float(user.height) if user.height else default_height,
            'weight': float(user.weight) if user.weight else default_weight,
            'introduction': user.introduction if user.introduction else default_introduction,
            'avatar': user.avatar
        }
        return jsonify({'success': True, 'message': '登录成功',
                        'user': {
                            'id': user.id,
                            'name': user.name,
                            'email': user.email,
                            'gender': user.gender if user.gender else default_gender,
                            'birthday': str(user.birthday) if user.birthday else default_birthday,
                            'height': float(user.height) if user.height else default_height,
                            'weight': float(user.weight) if user.weight else default_weight,
                            'introduction': user.introduction if user.introduction else default_introduction,
                            'avatar': user.avatar
                        }})
    return jsonify({'success': False, 'message': '邮箱或密码错误'}), 401


@app.route('/api/upload_avatar', methods=['GET', 'POST'])
def upload_avatar():
    if 'avatar' not in request.files:
        return jsonify({'success': False, 'message': '没有上传头像文件'}), 400

    file = request.files['avatar']
    if file.filename == '':
        return jsonify({'success': False, 'message': '没有选择头像文件'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_patho = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file_path = os.path.join('uploads/avatars', filename)

        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

        file.save(file_patho)

        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'message': '用户未登录'}), 401

        user = User.query.get(user_id)
        if user:
            user.avatar = file_path
            db.session.commit()
            return jsonify({'success': True, 'message': '头像上传成功', 'avatar': file_path})
        return jsonify({'success': False, 'message': '未找到对应的用户'}), 404

    return jsonify({'success': False, 'message': '文件类型不允许'}), 400
    
@app.route('/api/save_manage', methods=['POST'])
def save_manage():
    try:
        user_id = request.form.get('username')
        if not user_id:
            return jsonify({'message': '用户未登录'}), 401

        name = request.form.get('name')
        gender = request.form.get('gender')
        birthday = request.form.get('birthday')
        height = request.form.get('height')
        weight = request.form.get('weight')
        avatar = request.files.get('avatar')
        introduction = request.form.get('introduction')

        gender_mapping = {
            '男': 'male',
            '女': 'female'
        }
        if gender in gender_mapping:
            gender = gender_mapping[gender]

        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'message': '用户不存在'}), 404

        user.name = name
        user.gender = gender

        if birthday:
            try:
                user.birthday = datetime.strptime(birthday, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'message': '生日日期格式错误，应为 YYYY-MM-DD'}), 400

        if height:
            try:
                height_num = float(height)
                if height_num < 0 or height_num > 999.99:
                    return jsonify({'message': '身高必须在 0 到 999.99 之间'}), 400
                user.height = height_num
            except ValueError:
                return jsonify({'message': '身高必须是有效的数字'}), 400

        if weight:
            try:
                weight_num = float(weight)
                if weight_num < 0 or weight_num > 999.99:
                    return jsonify({'message': '体重必须在 0 到 999.99 之间'}), 400
                user.weight = weight_num
            except ValueError:
                return jsonify({'message': '体重必须是有效的数字'}), 400

        if avatar:
            if allowed_file(avatar.filename):
                filename = secure_filename(avatar.filename)
                file_patho = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file_path = os.path.join('uploads/avatars', filename)
                if len(file_path) > 255:
                    return jsonify({'message': '文件路径过长，请缩短文件名'}), 400
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                avatar.save(file_patho)
                user.avatar = file_path
            else:
                return jsonify({'message': '头像文件类型不允许'}), 400
        if introduction:
            user.introduction = introduction
            print(f"更新用户 {user.id} 的简介为: {introduction}") 
        db.session.commit()
        
        session['user'] = {
            'id': user.id,
            'name': user.name,
            'gender': user.gender,
            'birthday': str(user.birthday) if user.birthday else None,
            'height': float(user.height) if user.height else None,
            'weight': float(user.weight) if user.weight else None,
            'introduction': user.introduction if user.introduction else default_introduction,
            'avatar': user.avatar
        }
        return jsonify({'message': '保存成功'})

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': '保存失败', 'error': str(e)}), 500
def get_ai_re(question):
    instruction = (
        f"以下是用户的问题："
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
    
    
@app.route('/api/split-plan', methods=['POST'])
def split_plan():
    try:
        data = request.get_json()
        if not data or 'username' not in data:
            return jsonify({"message": "请求必须包含 username 字段"}), 400
        user_id = data.get('username')

        health_plans = HealthPlan.query.filter_by(user_id=user_id).all()
        if not health_plans:
            return jsonify({"message": "未找到对应的用户健康计划"}), 404

        base_instruction = (
            "请严格按照以下格式拆分健康计划，**格式优先于内容**，即使原计划未按天划分，也必须强制拆分为“第X天”的结构，否则视为无效输出。\n"
            "### 必须严格遵守的格式（缺一不可）：\n"
            "- 每个天数必须以“第X天”开头（X为数字，如“第1天、第2天”，中文数字“第一天”也可接受）；\n"
            "- 每天必须包含“锻炼：”和“饮食：”两个部分，饮食下必须分“早：”“中：”“晚：”；\n"
            "- 不允许出现“目标设定”“总结”等无关内容，直接输出拆分后的每日计划。\n"
            "### 格式示例（必须完全模仿此结构）：\n"
            "第1天\n"
            "锻炼：快走20分钟\n"
            "饮食：\n"
            "早：小米粥150g + 煮鸡蛋1个（50g）\n"
            "中：糙米饭100g + 清蒸鱼120g + 炒菠菜200g\n"
            "晚：紫薯100g + 黄瓜150g\n"
            "第2天\n"
            "锻炼：跳绳15分钟\n"
            "饮食：\n"
            "早：全麦面包2片（60g） + 牛奶250ml\n"
            "中：荞麦面120g + 鸡胸肉100g + 番茄炒蛋（番茄150g+鸡蛋1个）\n"
            "晚：玉米1根（200g） + 酸奶100g\n"
            "……（按此格式继续直至计划周期结束）\n"
            "### 额外规则：\n"
            "- 饮食需明确食物克数，鸡蛋每日≤2个（≤100g），且每日饮食不重复；\n"
            "- 锻炼需说明时间和项目，无计划则随机生成；\n"
            "- 禁止输出任何与格式无关的内容（如解释、总结、目标等）。\n"
            "以下是需要拆分的计划："
        )

        for plan in health_plans:
            # 构建完整问题（基础指令+待拆分的计划内容）
            question = f"{base_instruction}\n{plan.content}"
            
            split_success = False
            max_attempts = 5 
            attempts = 0

            while not split_success and attempts < max_attempts:
                # 调用vivo模型（使用get_ai_re，无需api_token，依赖APP_ID等配置）
                ai_response = get_ai_re(question)
                if not ai_response:
                    attempts += 1
                    logging.warning(f"健康计划 {plan.id}，第 {attempts} 次尝试未获取有效AI响应")
                    continue

                # 解析AI响应（提取每日计划）
                today = datetime.now().date()
                start_date = today + timedelta(days=1)
                # 正则匹配“第n天”及内容（兼容中文数字和阿拉伯数字）
                daily_plans = re.findall(
                    r'(第\s*[一二三四五六七八九十\d]+\s*天)\s*(.*?)(?=第\s*[一二三四五六七八九十\d]+\s*天|$)',
                    ai_response,
                    re.DOTALL
                )
                if not daily_plans:
                    attempts += 1
                    logging.warning(f"健康计划 {plan.id} 未解析到每日计划，AI响应：{ai_response[:100]}...，尝试次数：{attempts}")
                    continue

                split_success = True  

                # 处理每日计划并存入数据库
                for index, (day_title, content) in enumerate(daily_plans):
                    current_date = start_date + timedelta(days=index)
                    lines = [line.strip() for line in content.strip().split('\n') if line.strip()]
                    exercise = ""
                    diet = ""
                    in_diet_section = False
                    diet_lines = []
                    
                    for line in lines:
                        if line.startswith("锻炼："):
                            exercise = line.replace("锻炼：", "").strip()
                        elif line.startswith("饮食："):
                            in_diet_section = True
                        elif in_diet_section:
                            if line and "总结：" not in line and "同上" not in line:
                                diet_lines.append(line)
                    
                    if not exercise:
                        exercise = generate_random_exercise()
                    diet = "\n".join(diet_lines) if diet_lines else generate_random_diet()
                    if "同上" in diet:
                        diet = generate_random_diet()
                    # 更新或创建每日计划记录
                    # existing_daily_plan = Daily.query.filter_by(health_plan_id=plan.id, date=current_date).first()
                    # if existing_daily_plan:
                    #     existing_daily_plan.exercise = exercise
                    #     existing_daily_plan.diet = diet
                    # else:
                    #     new_daily = Daily(
                    #         health_plan_id=plan.id,
                    #         user_id=plan.user_id,
                    #         date=current_date,
                    #         exercise=exercise,
                    #         diet=diet
                    #     )
                    #     db.session.add(new_daily)
                    # 更新或创建每日计划记录
                    existing_daily_plan = Daily.query.filter_by(health_plan_id=plan.id, date=current_date).first()
                    if existing_daily_plan:
                        existing_daily_plan.exercise = exercise
                        existing_daily_plan.diet = diet
                    else:
                        new_daily = Daily(
                            health_plan_id=plan.id,
                            user_id=plan.user_id,
                            date=current_date,
                            exercise=exercise,
                            diet=diet
                        )
                        db.session.add(new_daily)
                    
                    # 多余的数据删除（如果存在同一 health_plan_id 下，日期相同但多条记录）
                    # 一般不应该出现，但防御式编码推荐你添加：
                    db.session.query(Daily)\
                        .filter(Daily.health_plan_id == plan.id, Daily.date == current_date)\
                        .order_by(Daily.id.desc())\
                        .offset(1)\
                        .delete(synchronize_session=False)

            if not split_success:
                return jsonify({"message": f"健康计划 {plan.id} 拆分失败，已达最大尝试次数"}), 500

        db.session.commit()

        # 二次校验每日计划（补充缺失的饮食内容）
        for plan in health_plans:
            daily_plans = Daily.query.filter_by(health_plan_id=plan.id).all()
            for daily_plan in daily_plans:
                if daily_plan.date >= start_date:  
                    diet_lines = daily_plan.diet.split('\n')
                    diet_dict = {}
                    for line in diet_lines:
                        if line.startswith('早餐：'):
                            diet_dict['早餐'] = line[3:]
                        elif line.startswith('午餐：'):
                            diet_dict['午餐'] = line[3:]
                        elif line.startswith('晚餐：'):
                            diet_dict['晚餐'] = line[3:]

                    # 补充缺失的饮食部分
                    if not diet_dict:  
                        daily_plan.diet = generate_random_diet()
                    elif '晚餐' not in diet_dict:  
                        dinner = generate_random_diet().split('\n')[-1]
                        daily_plan.diet += f"\n晚餐：{dinner}"
                    elif all(not diet_dict[meal] for meal in diet_dict):  
                        daily_plan.diet = generate_random_diet()

        db.session.commit()
        return jsonify({"message": "健康计划已成功拆分并存入数据库"}), 200

    except Exception as e:
        db.session.rollback()
        logging.error(f"拆分计划失败：{e}")
        return jsonify({"message": "服务器内部错误"}), 500
        
def generate_random_exercise():
    exercise_options = [
        "跑步 30 分钟",
        "游泳 45 分钟",
        "瑜伽 60 分钟",
        "跳绳 20 分钟",
        "力量训练 45 分钟",
        "有氧运动 30 分钟"
    ]
    return random.choice(exercise_options)

@app.route('/api/check-in', methods=['POST'])
def check_in():
    data = request.get_json()
    try:
        user_id = data.get('username')
        if not user_id:
            return jsonify({'message': '用户未登录'}), 401

        rating = int(data['currentMoodRating'])
        completion = float(data['completion'])
        notes = data['notes']

        now = datetime.now() 
        today = now.date()

        existing_check_in = CheckIn.query.filter(
            CheckIn.user_id == user_id,
            db.func.DATE(CheckIn.created_at) == today
        ).first()

        if existing_check_in:
            existing_check_in.rating = rating
            existing_check_in.completion = completion
            existing_check_in.notes = notes
            existing_check_in.created_at = now 
            db.session.commit()
            return jsonify({'message': '打卡信息已更新！'}), 200
        else:
            new_check_in = CheckIn(
                user_id=user_id,
                rating=rating,
                completion=completion,
                notes=notes,
                created_at=now 
            )
            db.session.add(new_check_in)
            db.session.commit()
            return jsonify({'message': '打卡成功！'}), 200

    except ValueError:
        return jsonify({'message': '数据类型错误，请检查输入'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'打卡失败：{str(e)}'}), 500


@app.route('/api/submit-suggestion', methods=['POST'])
def submit_suggestion():
    try:
        data = request.get_json()
        user_id = data.get('username')
        satisfaction_rating = data.get('rating')
        mood_impact = data.get('mood')
        suggestions = data.get('feedback')

        if satisfaction_rating is None or mood_impact is None:
            return jsonify({'message': '缺少必填字段'}), 400

        now = datetime.now() 
        today = now.date()
            
        existing_suggestion = Suggestion.query.filter(
            Suggestion.user_id == user_id,
            db.func.DATE(Suggestion.feedback_date) == today
        ).first()

        if existing_suggestion:
            existing_suggestion.satisfaction_rating = satisfaction_rating
            existing_suggestion.mood_impact = mood_impact
            existing_suggestion.suggestions = suggestions
            db.session.commit()
            return jsonify({'message': '建议更新成功'}), 200
        else:
            new_suggestion = Suggestion(
                user_id=user_id,
                satisfaction_rating=satisfaction_rating,
                mood_impact=mood_impact,
                suggestions=suggestions,
                feedback_date=now 
            )
            db.session.add(new_suggestion)
            db.session.commit()
            return jsonify({'message': '建议提交成功'}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'message': f'提交建议失败: {str(e)}'}), 500
        
        
        
@app.route('/api/get-tasks-diet', methods=['GET'])
def get_tasks_diet():
    user_id = request.args.get('user_id')
    date_str = request.args.get('date')

    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "日期格式错误，应为 YYYY-MM-DD"}), 400

    daily_entry = Daily.query.filter_by(user_id=user_id, date=date).first()

    if daily_entry:
        exercise_tasks = daily_entry.exercise.split('\n') if daily_entry.exercise else []
        diet_items = daily_entry.diet.split('\n') if daily_entry.diet else []
    else:
        exercise_tasks = []
        diet_items = []

    if not exercise_tasks:
        exercise_tasks = []
    if not diet_items:
        diet_items = []

    return jsonify({
        "exerciseTasks": exercise_tasks,
        "dietItems": diet_items
    })


@app.route('/api/get-check-in-data', methods=['GET'])
def get_check_in_data():
    user_id = request.args.get('user_id')
    date_str = request.args.get('date')
    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Invalid date format. Expected YYYY-MM-DD'}), 400
    check_in = CheckIn.query.filter(
        CheckIn.user_id == user_id,
        db.func.DATE(CheckIn.created_at) == date
    ).first()
    # check_in = CheckIn.query.filter_by(user_id=user_id, created_at=date).first()
    if check_in:
        data = {
            'moodRating': check_in.rating,
            'completion': float(check_in.completion),
            'notes': check_in.notes
        }
        return jsonify(data)
    else:
        return jsonify({'error': 'No check-in data found for the given user and date'}), 404


@app.route('/api/get-check-ins', methods=['GET'])
def get_check_ins():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"error": "Missing user_id parameter"}), 400
    try:
        user_id = int(user_id)
        check_ins = CheckIn.query.filter_by(user_id=user_id).all()
        check_in_list = []
        for check_in in check_ins:
            check_in_data = {
                "check_in_date": check_in.created_at.strftime("%Y-%m-%d"),
                "mood": map_rating_to_mood(check_in.rating)
            }
            check_in_list.append(check_in_data)
        return jsonify({"check_ins": check_in_list})
    except ValueError:
        return jsonify({"error": "Invalid user_id parameter"}), 400


def map_rating_to_mood(rating):
    if rating == 1:
        return '很差'
    elif rating == 2:
        return '较差'
    elif rating == 3:
        return '一般'
    elif rating == 4:
        return '较好'
    elif rating == 5:
        return '很好'
    else:
        return '未知'
        
@app.route('/api/posts', methods=['POST'])
def create_post():
    data = request.form.to_dict()
    if not data:
        return jsonify({'error': '无效的请求数据'}), 400
    required_fields = ['user_id', 'user_avatar', 'content', 'completion']
    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({'error': f'缺少必要字段: {field}'}), 400

    image_files = []
    for file in request.files.getlist('image'):
        if file and allowed_file(file.filename):
            original_filename = file.filename
            file_patho = os.path.join(app.config['UPLOAD_FOLDER'], original_filename)
            file_path = os.path.join('uploads/avatars', original_filename)

            if len(file_path) > 255:
                return jsonify({'message': '文件路径过长，请缩短文件名'}), 400

            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            try:
                file.save(file_patho)
                image_files.append(file_path)
            except Exception as e:
                return jsonify({'message': f'保存文件时出错: {str(e)}'}), 500
        else:
            return jsonify({'message': '图片文件类型不允许'}), 400

    new_post = Post(
        user_id=data.get('user_id'),
        user_avatar=data.get('user_avatar'),
        content=data.get('content'),
        post_images=','.join(image_files),
        exercise=data.get('exercise'),
        diet=data.get('diet'),
        sleep=data.get('sleep'),
        user_name=data.get('user_name'),
        check_in_completion=data.get('completion')
    )

    try:
        db.session.add(new_post)
        db.session.commit()
        thread = threading.Thread(target=remove_duplicate_posts)
        thread.start()
        return jsonify({'message': '动态发布成功', 'post_id': new_post.post_id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

posts_bp = Blueprint('posts', __name__)

@app.route('/api/pos', methods=['GET'])
def get_pos():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': '缺少用户 ID'}), 400

    posts = Post.query.all()
    result = []
    for post in posts:
        post_dict = post.to_dict()
        existing_like = UserLike.query.filter_by(user_id=user_id, post_id=post.post_id).first()
        post_dict['isLiked'] = bool(existing_like)
        result.append(post_dict)

    return jsonify(result)

@posts_bp.route('/api/posts/<int:post_id>/like', methods=['POST'])
def like_post(post_id):
    data = request.get_json()
    user_id = data.get('user_id')

    if user_id is None:
        return jsonify({'success': False,'message': '缺少用户 ID'}), 400

    post = Post.query.get(post_id)

    if not post:
        return jsonify({'success': False,'message': '动态不存在'}), 404

    # 检查用户是否已经点过赞
    existing_like = UserLike.query.filter_by(user_id=user_id, post_id=post_id).first()
    if existing_like:
        return jsonify({'success': False,'message': '您已经点过赞了，不能重复点赞'}), 400

    post.likes += 1
    new_like = UserLike(user_id=user_id, post_id=post_id)
    db.session.add(new_like)
    db.session.commit()

    return jsonify({'success': True,'message': '点赞成功', 'likes': post.likes}), 200


@posts_bp.route('/api/posts/<int:post_id>/unlike', methods=['POST'])
def unlike_post(post_id):
    data = request.get_json()
    user_id = data.get('user_id')

    if user_id is None:
        return jsonify({'success': False,'message': '缺少用户 ID'}), 400

    post = Post.query.get(post_id)

    if not post:
        return jsonify({'success': False,'message': '动态不存在'}), 404

    # 检查用户是否已经点过赞
    existing_like = UserLike.query.filter_by(user_id=user_id, post_id=post_id).first()
    if not existing_like:
        return jsonify({'success': False,'message': '您还没有点赞，不能取消点赞'}), 400

    post.likes -= 1
    db.session.delete(existing_like)
    db.session.commit()

    return jsonify({'success': True,'message': '取消点赞成功', 'likes': post.likes}), 200


@app.route('/api/comments', methods=['POST'])
def add_comment():
    try:
        data = request.get_json()
        post_id = data['post_id']
        comment_user_name = data['comment_user_name']
        comment_content = data['comment_content']
        
        new_comment = Comment(
            post_id=post_id,
            comment_user_name=comment_user_name,
            comment_content=comment_content,
            created_at=datetime.now()   
        )
        
        db.session.add(new_comment)
        db.session.commit()
        
        return jsonify({"success": True, "message": "评论提交成功"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"评论提交失败: {str(e)}"}), 400


@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user_info(user_id):
    user = User.query.get(user_id)
    if user is None:
        return jsonify({"error": "用户不存在"}), 404
    return jsonify({"introduction": user.introduction})


app.register_blueprint(posts_bp)

# 统一错误处理
@app.errorhandler(500)
def internal_server_error(error):
    return jsonify({'success': False, 'message': '服务器内部错误，请稍后再试'}), 500

if __name__ == '__main__':
    # 创建数据库表
    with app.app_context():
        db.create_all()

    # 启动一个线程来定时执行去重任务
    import threading

    def run_remove_duplicate_periodically():
        while True:
            remove_duplicate_posts()
            time.sleep(60)

    thread = threading.Thread(target=run_remove_duplicate_periodically)
    thread.daemon = True
    thread.start()

    # 启动 Flask 应用
    app.run(debug=True, host='0.0.0.0', port=3002,
            ssl_context=('/www/server/panel/vhost/ssl/www.kexuejainfeila.cn/fullchain.pem',
                         '/www/server/panel/vhost/ssl/www.kexuejainfeila.cn/privkey.pem'))
    