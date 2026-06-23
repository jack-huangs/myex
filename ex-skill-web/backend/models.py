"""
数据模型 — 基于 therealXiaomanChu/ex-skill 双核结构重构
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def now() -> str:
    return datetime.now().isoformat()


# ── 标签选项 ──────────────────────────────────────────────────

LOVE_LANGUAGES = ["肯定的言辞", "精心的时刻", "接受礼物", "服务的行动", "身体的接触"]

CONFLICT_STYLES = ["冷战派", "爆发派", "讲道理派", "先道歉型", "死不认错"]

PERSONALITY_TAGS = [
    "话痨", "闷骚", "嘴硬心软", "冷暴力", "粘人", "独立",
    "大男子主义", "大女子主义", "浪漫主义", "实用主义",
    "完美主义", "拖延症", "工作狂", "控制欲", "没有安全感",
    "报复性熬夜", "已读不回", "秒回选手", "忽冷忽热", "爱撒娇",
    "刀子嘴豆腐心", "翻旧账", "阴阳怪气", "直言不讳",
    "温柔体贴", "幽默风趣", "沉默寡言", "情绪化", "理性派",
]

ATTACHMENT_STYLES = ["安全型", "焦虑型", "回避型", "混乱型"]

MBTI_TYPES = [
    "INTJ", "INTP", "ENTJ", "ENTP", "INFJ", "INFP", "ENFJ", "ENFP",
    "ISTJ", "ISFJ", "ESTJ", "ESFJ", "ISTP", "ISFP", "ESTP", "ESFP",
]

ZODIAC_SIGNS = [
    "白羊座", "金牛座", "双子座", "巨蟹座", "狮子座", "处女座",
    "天秤座", "天蝎座", "射手座", "摩羯座", "水瓶座", "双鱼座",
]


# ── 聊天记录 ──────────────────────────────────────────────────

class ChatRecord(BaseModel):
    role: str  # "me" | "them"
    content: str
    timestamp: Optional[str] = None


# ── 创建请求 ──────────────────────────────────────────────────

class PersonaCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, description="名字/昵称")
    slug: Optional[str] = Field(None, description="URL 标识，不填自动生成")

    # 基础画像
    mbti: Optional[str] = Field(None, description="MBTI 类型")
    zodiac: Optional[str] = Field(None, description="星座")
    attachment_style: Optional[str] = Field(None, description="依恋类型")
    love_language: Optional[str] = Field(None, description="爱的语言")

    # 主观描述
    subjective_description: str = Field("", description="你对 ta 的主观描述")

    # 聊天记录
    chat_records: list[ChatRecord] = Field(default_factory=list)

    # 自定义标签
    personality_tags: list[str] = Field(default_factory=list, description="性格标签")
    conflict_style: Optional[str] = Field(None, description="吵架模式")
    tags: list[str] = Field(default_factory=list, description="自定义标签")

    # 补充说明
    speaking_style_notes: Optional[str] = Field(None, description="说话风格补充")


# ── 双核 skill 文档 ────────────────────────────────────────────

class SkillDocs(BaseModel):
    """双核 Skill 文档"""
    memory_doc: str = ""    # Part A: 共同记忆
    persona_doc: str = ""   # Part B: 人格模拟 (含 Layer 0-4)
    hard_rules: list[str] = Field(default_factory=list)  # Layer 0 硬规则


# ── 版本管理 ──────────────────────────────────────────────────

class PersonaVersion(BaseModel):
    version: int
    created_at: str
    memory_doc: str
    persona_doc: str
    description: str = ""  # 版本说明


# ── 完整 Persona 对象 ────────────────────────────────────────

class Persona(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    slug: str
    created_at: str = Field(default_factory=now)
    updated_at: str = Field(default_factory=now)
    version: int = 1

    # 基础画像
    mbti: Optional[str] = None
    zodiac: Optional[str] = None
    attachment_style: Optional[str] = None
    love_language: Optional[str] = None
    conflict_style: Optional[str] = None

    # 标签
    personality_tags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    # 主观描述
    subjective_description: str = ""

    # 原始数据
    chat_records: list[dict] = Field(default_factory=list)
    chat_count: int = 0

    # 双核 Skill 文档
    memory_doc: str = ""
    persona_doc: str = ""
    hard_rules: list[str] = Field(default_factory=list)

    # AI 分析原始结果（用于调试/重新构建）
    memory_analysis_raw: dict = Field(default_factory=dict)
    persona_analysis_raw: dict = Field(default_factory=dict)

    # 说话风格 / 情感模式摘要（预览用）
    speaking_style_summary: str = ""
    emotional_summary: str = ""

    # 状态
    is_let_go: bool = False

    # 版本列表（不含完整文档，仅元数据）
    versions: list[dict] = Field(default_factory=list)

    # 增量更新计数器
    merge_count: int = 0


class PersonaListItem(BaseModel):
    id: str
    name: str
    slug: str
    created_at: str
    version: int = 1
    mbti: Optional[str] = None
    zodiac: Optional[str] = None
    personality_tags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    is_let_go: bool = False
    chat_count: int = 0
    merge_count: int = 0


# ── 更新请求 ──────────────────────────────────────────────────

class PersonaUpdateRequest(BaseModel):
    name: Optional[str] = None
    mbti: Optional[str] = None
    zodiac: Optional[str] = None
    attachment_style: Optional[str] = None
    love_language: Optional[str] = None
    conflict_style: Optional[str] = None
    subjective_description: Optional[str] = None
    speaking_style_notes: Optional[str] = None
    personality_tags: Optional[list[str]] = None
    tags: Optional[list[str]] = None


# ── 增量合并请求 ──────────────────────────────────────────────

class MergeRequest(BaseModel):
    records: list[ChatRecord]


# ── 对话式录入 ────────────────────────────────────────────────

class IntakeRequest(BaseModel):
    message: str = ""  # 用户消息，空字符串表示初始化
    collected: str = "{}"  # JSON 格式的已收集信息摘要


class IntakeResponse(BaseModel):
    reply: str
    collected: str  # 更新后的已收集信息 JSON
    is_complete: bool = False


# ── 聊天模型 ──────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    mode: str = "full"  # "full" | "memory" | "persona"


class ChatResponse(BaseModel):
    reply: str
    persona_id: str
    mode: str = "full"


class ChatHistory(BaseModel):
    persona_id: str
    messages: list[dict] = []
