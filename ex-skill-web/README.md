# ex-skill-web 💔

> 将回忆蒸馏成 Skill — 不是为了挽回，是为了记住

基于 [ex-skill](https://github.com/perkfly/ex-skill) 开源项目的 Web 版本。上传聊天记录，AI 分析人格特征，生成可以对话的「前任 Skill」。

## ✨ 功能

- **多源数据导入** — 粘贴聊天记录 + 文件上传（.txt / .csv / .json / .html），自动解析微信导出等格式
- **五层人格分析** — AI 分析硬规则 → 身份认同 → 说话风格 → 情感模式 → 关系行为
- **自然对话互动** — 基于 persona 进行沉浸式对话，支持纠正回复
- **标签与分类** — MBTI / 星座 / 依恋类型 / 自定义标签
- **放下仪式** — 保留回忆但标记「已放下」，有仪式感地翻篇
- **本地隐私** — 所有数据仅存储在本地，不发送到第三方

## 🏗️ 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 + Vite + React Router v6 + Tailwind CSS |
| 后端 | Python FastAPI + JSON 文件存储 |
| AI | DeepSeek / 通义千问 / OpenAI（可切换） |

## 🚀 快速开始

### 1. 配置 AI API Key

```bash
# 选择一个 AI 提供商，设置 API Key（二选一）

# DeepSeek（推荐，便宜好用）
export DEEPSEEK_API_KEY="sk-your-key-here"

# 通义千问
export QWEN_API_KEY="sk-your-key-here"
export AI_PROVIDER="qwen"

# OpenAI（可选）
export OPENAI_API_KEY="sk-your-key-here"
export AI_PROVIDER="openai"
```

### 2. 启动后端

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8765
```

后端运行在 `http://localhost:8765`

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端运行在 `http://localhost:3000`，自动代理 API 到后端

## 📡 API 接口

### Persona
| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/personas` | 列表 |
| `GET` | `/api/personas/:id` | 详情 |
| `POST` | `/api/personas` | 创建（含 AI 分析） |
| `PUT` | `/api/personas/:id` | 更新 |
| `DELETE` | `/api/personas/:id` | 删除 |
| `POST` | `/api/personas/:id/let-go` | 放下 |

### 文件解析
| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/parse/chat` | 上传文件并解析聊天记录 |

### Chat
| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/chat/:id` | 获取聊天历史 |
| `POST` | `/api/chat/:id` | 发送消息 |
| `POST` | `/api/chat/:id/correct` | 纠正最后一条回复 |
| `DELETE` | `/api/chat/:id` | 清空聊天记录 |

## 📂 项目结构

```
ex-skill-web/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # AI 配置
│   ├── models.py            # Pydantic 数据模型
│   ├── requirements.txt
│   ├── routes/
│   │   ├── personas.py      # Persona CRUD API
│   │   ├── chat.py          # 聊天 API
│   │   └── parse.py         # 文件上传解析 API
│   ├── services/
│   │   ├── ai.py            # DeepSeek/Qwen AI 服务
│   │   ├── persona.py       # 数据持久化服务
│   │   └── file_parser.py   # 聊天记录文件解析 (.txt/.csv/.json/.html)
│   └── storage/             # 数据存储目录（自动创建）
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css
│       ├── pages/
│       │   ├── Home.jsx     # 首页
│       │   ├── Create.jsx   # 创建 persona（多步表单）
│       │   ├── List.jsx     # 所有前任列表
│       │   ├── Chat.jsx     # 对话页
│       │   └── LetGo.jsx    # 放下仪式
│       ├── components/
│       │   ├── Navbar.jsx
│       │   ├── StepIndicator.jsx
│       │   ├── PersonaCard.jsx
│       │   └── ChatBubble.jsx
│       └── services/
│           └── api.js       # 前端 API 封装
└── README.md
```

## ⚠️ 隐私与伦理

- 所有聊天记录和 persona 数据 **仅存储在本地**，不发送到任何外部服务器
- AI 调用仅发送分析/对话所需的 prompt，原始聊天记录不会完整上传
- 本工具仅供个人情感疗愈使用，禁止骚扰或侵犯他人隐私
- 如果你正在经历严重的情感困扰，建议寻求专业心理咨询师

## 📄 License

MIT
