# 轻出于蓝 · 基于 AIGC 的个性化体重健康管理平台

面向科学减重的 Web 健康管理平台，响应《全民健康体重管理行动计划》，把 **BMI 智能检测 + AIGC 个性化方案 + 社区打卡** 串成一条完整的体重管理闭环。

- 手机端访问：`kexuejainfeila.cn`
- 技术形态：原生前端（HTML/CSS/JS）＋ 4 个 Python Flask 微服务 ＋ MySQL

## 核心功能

| 模块 | 说明 | 入口页面 |
|---|---|---|
| 体质与 BMI 测评 | 录入身高体重、体脂等指标，生成 BMI 图表与健康区间判断（Matplotlib 出图） | `平台/Physical assessment.html` |
| AIGC 个性化方案 | 基于大模型对话生成减重方案，可保存、可拆分为每日任务 | `平台/ai-plan.html`、`平台/ai-recipe-guide.html` |
| 四季减重食谱 / 运动 / 中医 | 分季节的食谱、训练与中医调理内容轮播 | `平台/春季减重方案.html`、`冬季减重方案.html` |
| 体重记录趋势 | 体重曲线追踪、目标达成进度 | `平台/weight-track.html` |
| 社区与打卡 | 发帖、评论、点赞、每日打卡与连续天数、积分徽章体系 | `平台/社区.html`、`checkin-success.html` |
| 语音陪伴 / AI 教练 | 讯飞在线语音合成播报、语音对话页、AI 教练弹窗 | `平台/voice-call.html`、`ai-trainer-popup.html` |
| 医疗指南与个人中心 | 健康科普、用户资料、头像上传、任务与建议反馈 | `平台/medical-guide.html`、`user.html` |

## 目录结构

```
website-implementation-process-master/
├── 平台/                 # 前端（页面、样式、脚本、图片与音频资源）
├── Python/
│   ├── ai/               # 3001 · AI 对话、方案生成、海报/头像生成、语音合成
│   ├── SQL/              # 3002 · 主业务服务：注册登录、发帖评论、打卡、任务、数据可视化
│   ├── bmi/              # 3009 · BMI 计算与图表生成
│   └── io/               # 若干轻量服务：TTS、图像描述、异步任务进度
└── 数据库/
    └── flaskauthdb-schema.sql   # MySQL 建库建表脚本（仅结构，不含真实用户数据）
```

## 技术栈

- **前端**：HTML5 / CSS3 / 原生 JavaScript、Fetch API、Material Icons、CSS 动画
- **后端**：Python 3.11、Flask、Flask-CORS、SQLAlchemy、Gunicorn/uWSGI
- **数据**：MySQL 8（库名 `flaskauthdb`）、Matplotlib 图表
- **AI 能力**：大模型对话与文案生成、文生图、讯飞在线语音合成（TTS）

## 快速开始

1. 导入数据库：`mysql -u root -p < 数据库/flaskauthdb.sql`
2. 各服务目录下安装依赖（Python 3.11 建议自建虚拟环境）：
   ```bash
   cd Python/SQL && pip install flask flask-cors flask-sqlalchemy mysql-connector-python matplotlib
   ```
3. 配置环境变量（**不要把真实密钥写回代码**）：

   | 变量 | 用途 |
   |---|---|
   | `DATABASE_URI` | 形如 `mysql+mysqlconnector://用户:密码@localhost:3306/flaskauthdb` |
   | 代码内占位符 | `YOUR_IFLYTEK_APP_KEY`（讯飞语音）、`YOUR_API_TOKEN`（大模型接口）、`YOUR_DB_PASSWORD` |

4. 启动服务：`python SQL.py`（3002）、`python aio.py`（3001）、`python bmi.py`（3009），前端页面直接由 Web 服务器托管。

> 仓库中的密钥位置已统一替换为 `YOUR_*` 占位符，运行前请自行填入本地值，切勿提交真实密钥。

## 说明

平台输出内容仅作健康管理参考，不构成医疗诊断或治疗建议；如有疾病请遵医嘱。
