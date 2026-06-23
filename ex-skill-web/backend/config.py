"""
ex-skill-web 后端配置
"""
import os

# 数据存储目录
DATA_DIR = os.path.join(os.path.dirname(__file__), "storage")
PERSONAS_DIR = os.path.join(DATA_DIR, "personas")
CHATS_DIR = os.path.join(DATA_DIR, "chats")
DATABASE_PATH = os.path.join(DATA_DIR, "ex-skill.db")

# AI API 配置 - 支持多个 AI 提供商
# 优先级: 环境变量 > 配置文件
AI_PROVIDER = os.getenv("AI_PROVIDER", "deepseek")  # deepseek, qwen, openai

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

QWEN_API_KEY = os.getenv("QWEN_API_KEY", "")  # 通义千问 / DashScope
QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
QWEN_MODEL = "qwen-plus"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = "https://api.openai.com/v1"
OPENAI_MODEL = "gpt-4o"

# 获取当前激活的 API 配置
def get_ai_config():
    if AI_PROVIDER == "deepseek":
        return {
            "api_key": DEEPSEEK_API_KEY,
            "base_url": DEEPSEEK_BASE_URL,
            "model": DEEPSEEK_MODEL,
        }
    elif AI_PROVIDER == "qwen":
        return {
            "api_key": QWEN_API_KEY,
            "base_url": QWEN_BASE_URL,
            "model": QWEN_MODEL,
        }
    elif AI_PROVIDER == "openai":
        return {
            "api_key": OPENAI_API_KEY,
            "base_url": OPENAI_BASE_URL,
            "model": OPENAI_MODEL,
        }
    raise ValueError(f"Unknown AI provider: {AI_PROVIDER}")

# 确保存储目录存在
os.makedirs(PERSONAS_DIR, exist_ok=True)
os.makedirs(CHATS_DIR, exist_ok=True)
