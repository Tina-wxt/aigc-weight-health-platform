import os
from flask import Flask, request, jsonify, session
import matplotlib.pyplot as plt
import io
import base64
from flask_cors import CORS
import matplotlib
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import secrets

matplotlib.use('Agg')

app = Flask(__name__)

# CORS(app, supports_credentials=True,
#      origins=['http://127.0.0.1:3002', 'http://localhost:3002', 'https://www.kexuejainfeila.cn','https://kexuejainfeila.cn', 'https://119.91.32.254:3002'])
# allowed_origins = os.environ.get('CORS_ORIGINS', 'https://www.kexuejainfeila.cn').split(',')
# CORS(app, supports_credentials=True, origins=allowed_origins)
allowed_origins_str = os.environ.get('CORS_ORIGINS', 'https://www.kexuejainfeila.cn,kexuejainfeila.cn,https://kexuejainfeila.cn,https://119.91.32.254')
allowed_origins = [origin.strip() for origin in allowed_origins_str.split(',') if origin.strip()]

CORS(app, supports_credentials=True, origins=allowed_origins)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URI', 'mysql+mysqlconnector://hahaha:YOUR_DB_PASSWORD@localhost:3306/flaskauthdb')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = secrets.token_hex(16)
db = SQLAlchemy(app)

# User Model
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    avatar = db.Column(db.String(255)) 
    gender = db.Column(db.Enum('male', 'female', 'other', name='gender_enum'), nullable=False, default='other', comment='性别')
    birthday = db.Column(db.Date, nullable=True, comment='生日')
    height = db.Column(db.Numeric(5, 2), nullable=True, comment='身高 (单位：厘米)')
    weight = db.Column(db.Numeric(5, 2), nullable=True, comment='体重 (单位：千克)')

class UserData(db.Model):
    __tablename__ = 'bmi_records' 
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    weight = db.Column(db.Float, nullable=False)
    height = db.Column(db.Float, nullable=False)
    bmi = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)  

    def __repr__(self):
        return f'<UserData {self.id}>'

@app.route('/save_data', methods=['POST'])
def save_data():
    try:
        data = request.get_json()
        print('Received data:', data)

        user_id = data.get('username')
        gender = data.get('gender')
        age = data.get('age')
        weight = data.get('weight')
        height = data.get('height')

        if not user_id or not weight or not height or not gender or not age:
            return jsonify({"error": "Missing required data"}), 400

        try:
            weight = float(weight)
            height = float(height)
            age = int(age)
        except ValueError:
            return jsonify({"error": "Invalid weight, height, or age values"}), 400

        bmi = weight / ((height / 100) ** 2)
        now = datetime.utcnow()

        existing_record = UserData.query.filter(
            UserData.user_id == user_id,
            db.func.date(UserData.timestamp) == now.date()
        ).first()

        if existing_record:
            existing_record.gender = gender
            existing_record.age = age
            existing_record.weight = weight
            existing_record.height = height
            existing_record.bmi = bmi
            message = "BMI record updated successfully"
        else:
            new_bmi_record = UserData(
                user_id=user_id,
                gender=gender,
                age=age,
                weight=weight,
                height=height,
                bmi=bmi,
                timestamp=now
            )
            db.session.add(new_bmi_record)
            message = "BMI record saved successfully"

        db.session.commit()

        # Generate the chart URLs after saving the data
        line_chart_url = generate_bmi_chart(user_id)
        bar_chart_url = generate_bmi_bar_chart(user_id)

        if not line_chart_url or not bar_chart_url:
            return jsonify({"error": "Failed to generate chart"}), 500

        return jsonify({"message": message, "bmi": bmi, "line_chart_url": line_chart_url, "bar_chart_url": bar_chart_url})

    except Exception as e:
        print(f"Error: {e}")
        db.session.rollback()
        return jsonify({"error": "Failed to process data"}), 500

@app.route('/get_bmi_chart/<int:user_id>', methods=['GET'])
def get_bmi_chart(user_id):
    line_chart_url = generate_bmi_chart(user_id)
    bar_chart_url = generate_bmi_bar_chart(user_id)
    if line_chart_url is None or bar_chart_url is None:
        return jsonify({"error": "Failed to generate chart"}), 500

    return jsonify({"line_chart_url": line_chart_url, "bar_chart_url": bar_chart_url})

def generate_bmi_chart(user_id):
    try:
        records = UserData.query.filter_by(user_id=user_id).all()
        if not records:
            return None

        timestamps = [record.timestamp.strftime('%Y-%m-%d') for record in records]
        bmi_values = [record.bmi for record in records]

        plt.figure(figsize=(6, 4))
        plt.plot(timestamps, bmi_values, label="BMI Tracking", color='blue', marker='o')
        plt.xlabel('Date')
        plt.ylabel('BMI')
        plt.title('BMI Tracking - Line Chart')
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.legend()

        img_line = io.BytesIO()
        plt.savefig(img_line, format='png')
        img_line.seek(0)
        chart_line_url = "data:image/png;base64," + base64.b64encode(img_line.read()).decode('utf-8')
        plt.close()

        return chart_line_url
    except Exception as e:
        print(f"Error generating chart: {e}")
        return None

def generate_bmi_bar_chart(user_id):
    try:
        records = UserData.query.filter_by(user_id=user_id).all()
        if not records:
            return None

        timestamps = [record.timestamp.strftime('%Y-%m-%d') for record in records]
        bmi_values = [record.bmi for record in records]

        plt.figure(figsize=(6, 4))
        plt.bar(timestamps, bmi_values, color='orange')
        plt.xlabel('Date')
        plt.ylabel('BMI')
        plt.title('BMI Tracking - Bar Chart')
        plt.xticks(rotation=45)
        plt.tight_layout()

        img_bar = io.BytesIO()
        plt.savefig(img_bar, format='png')
        img_bar.seek(0)
        chart_bar_url = "data:image/png;base64," + base64.b64encode(img_bar.read()).decode('utf-8')

        return chart_bar_url
    except Exception as e:
        print(f"Error generating bar chart: {e}")
        return None

if __name__ == "__main__":
    with app.app_context():
        db.create_all()  # 
    app.run(host='0.0.0.0', port=3009, ssl_context=('/www/server/panel/vhost/ssl/www.kexuejainfeila.cn/fullchain.pem', '/www/server/panel/vhost/ssl/www.kexuejainfeila.cn/privkey.pem'))
