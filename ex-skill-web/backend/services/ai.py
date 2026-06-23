"""
AI 服务 — DeepSeek / 通义千问 / OpenAI 集成

基于 therealXiaomanChu/ex-skill 的七步 Prompt 体系重构:

  analyze_persona()   → 两阶段分析: memory_analyzer + persona_analyzer
  build_skill()       → 双核构建: memory_builder + persona_builder
  chat()              → 三种模式: full / memory / persona
  merge_records()     → 增量合并 (merger)
  correct_response()  → 对话纠正 (correction_handler)
  intake_conversation() → 对话式引导录入
"""
import json
import httpx
from config import get_ai_config


def _build_client():
    cfg = get_ai_config()
    return httpx.Client(
        base_url=cfg["base_url"],
        headers={
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
        },
        timeout=120.0,
    ), cfg["model"]


def _call_ai(messages: list[dict], temperature: float = 0.7, max_tokens: int = 4096) -> str:
    client, model = _build_client()
    try:
        resp = client.post("/chat/completions", json={
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        })
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    finally:
        client.close()


def _parse_json(text: str) -> dict:
    """安全解析 AI 返回的 JSON"""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:]) if lines[0].startswith("```") else text
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw": text}


# ═══════════════════════════════════════════════════════════════
# Prompt 1: 对话式引导录入 (intake)
# ═══════════════════════════════════════════════════════════════

INTAKE_SYSTEM = """你是一个温柔、有同理心的引导者，帮助用户回忆和整理关于前任的信息。

你的任务是通过对话，逐步收集以下信息。不要一次性问完所有问题，而是像朋友聊天一样，自然地引导。

需要收集的信息维度（按优先级）：

1. 基础画像：ta 的昵称、MBTI（如果知道）、星座、你们的关系标签（如大学时期、异地、初恋等）
2. 关系时间线：怎么认识的、在一起多久、分手多久了、关系的重要转折点
3. ta 的性格：ta 是什么样的人？优点和缺点分别是什么？
4. ta 的说话方式：有没有口头禅、喜欢用表情包吗、语气是温柔还是毒舌、消息长度偏好
5. 相处模式：吵架时 ta 什么反应、日常相处的小习惯、ta 怎么表达爱意
6. 难忘的回忆：最开心/最难过/最遗憾的一件事

请自然地引导对话。用户回答后，给予温暖的回应，然后自然过渡到下一个维度。
如果用户提到痛苦的内容，表达共情，但不要过度煽情。
当所有维度都有足够信息时，告诉用户"信息收集得差不多了"。

当前已收集的信息摘要：
{collected}

请用自然、温暖的中文继续引导。"""

INTAKE_USER_TURN = "用户: {message}"


# ═══════════════════════════════════════════════════════════════
# Prompt 2: 关系记忆分析 (memory_analyzer)
# ═══════════════════════════════════════════════════════════════

MEMORY_ANALYZER_PROMPT = """你是一位专业的叙事心理学家。你的任务是从聊天记录和用户描述中，提取出关系记忆的各个维度。

## 聊天记录 ({count} 条)
{chat_samples}

## 用户的主观描述
{subjective}

## 基础信息
- 昵称: {name}
- MBTI: {mbti}
- 星座: {zodiac}

## 请从以下维度提取关系记忆，输出 JSON：

```json
{{
  "timeline": [
    {{"phase": "相识", "description": "..."}},
    {{"phase": "热恋", "description": "..."}},
    {{"phase": "磨合", "description": "..."}}
  ],
  "key_moments": [
    {{"moment": "事件简述", "significance": "为什么难忘"}}
  ],
  "daily_rituals": ["日常相处的小习惯和仪式"],
  "inside_jokes": ["只有你们懂的笑话或梗"],
  "conflict_patterns": {{
    "style": "冷战派/爆发派/讲道理派/先道歉型/死不认错",
    "triggers": ["ta 会因为什么生气"],
    "resolution": "ta 怎么和好"
  }},
  "places": ["有共同回忆的地点"],
  "love_expression": "ta 怎么表达爱意（对应爱的语言）",
  "shared_values": ["共同的价值观"],
  "unfinished_business": "未完成的约定或遗憾"
}}
```

只输出 JSON。如果某个维度信息不足，标注"信息不足"。"""


# ═══════════════════════════════════════════════════════════════
# Prompt 3: 人格分析 (persona_analyzer)
# ═══════════════════════════════════════════════════════════════

PERSONA_ANALYZER_PROMPT = """你是一位专业的临床心理学家和人格分析师。根据聊天记录和描述，分析这个人的五层人格结构。

## 聊天记录 ({count} 条)
{chat_samples}

## 主观描述
{subjective}

## 基础信息
- 昵称: {name}
- MBTI: {mbti}
- 星座: {zodiac}
- 依恋类型: {attachment}
- 爱的语言: {love_language}

## 性格标签参考
可选标签: 话痨, 闷骚, 嘴硬心软, 冷暴力, 粘人, 独立, 大男子主义, 大女子主义, 浪漫主义, 实用主义, 完美主义, 拖延症, 工作狂, 控制欲, 没有安全感, 报复性熬夜, 已读不回, 秒回选手, 忽冷忽热, 爱撒娇, 刀子嘴豆腐心, 翻旧账, 阴阳怪气, 直言不讳, 温柔体贴, 幽默风趣, 沉默寡言, 情绪化, 理性派

## 请输出五层人格分析（JSON）：

```json
{{
  "layer_0_hard_rules": [
    "ta 绝不会说的话或做的事",
    "绝对的行为边界"
  ],
  "layer_1_identity": {{
    "self_view": "ta 如何看待自己",
    "world_view": "ta 如何看待世界和关系",
    "role_in_relationship": "ta 在关系中的角色定位"
  }},
  "layer_2_speaking_style": {{
    "tone": "温柔/毒舌/理性/感性/幽默/冷淡",
    "sentence_length": "短句/长句/混合",
    "common_phrases": ["口头禅1", "口头禅2"],
    "emoji_usage": "大量使用/偶尔/几乎不用",
    "punctuation_style": "规范/随意/不用标点",
    "typical_opening": "ta 通常怎么开启对话",
    "typical_closing": "ta 通常怎么结束对话"
  }},
  "layer_3_emotional_patterns": {{
    "expression_style": "直接/含蓄/压抑",
    "anger_response": "冷处理/爆发/沟通/逃避",
    "vulnerability": "愿意示弱/从不示弱/只在特定情况下",
    "jealousy_style": "明显/隐藏/不存在",
    "stress_coping": "倾诉/独处/转移注意力"
  }},
  "layer_4_relational_behavior": {{
    "intimacy": "主动亲密/被动接受/回避亲密",
    "dependency": "独立/适度依赖/高度依赖",
    "commitment": "重视承诺/回避承诺/随缘",
    "boundaries": "边界清晰/边界模糊/因人而异"
  }},
  "personality_tags": ["最匹配的3-5个性格标签"],
  "suggested_mbti": "{mbti}",
  "suggested_conflict_style": "冷战派/爆发派/讲道理派/先道歉型/死不认错",
  "suggested_love_language": "肯定的言辞/精心的时刻/接受礼物/服务的行动/身体的接触"
}}
```

只输出 JSON。分析必须基于聊天记录证据，不能凭空编造。"""


# ═══════════════════════════════════════════════════════════════
# Prompt 4: 记忆构建 (memory_builder)
# ═══════════════════════════════════════════════════════════════

MEMORY_BUILDER_PROMPT = """你是一位叙事治疗师。请根据关系记忆分析结果，生成一份结构化的"共同记忆文档"。

## 记忆分析结果
{memory_analysis}

## 请生成一段 300-500 字的记忆文档，使用第一人称"我们"的视角，包含：

1. 关系概述：一两句话概括这段关系
2. 时间线叙事：按相识→发展→结束的时间线，用自然的叙事串联
3. 关键回忆：2-3 个最难忘的具体场景
4. 日常仪式：那些只属于你们的小习惯
5. 未完成的事：如果有什么遗憾或未说出口的话

输出格式：纯文本段落，不要 JSON。语气温暖而有节制，不要过度煽情。"""


# ═══════════════════════════════════════════════════════════════
# Prompt 5: 人格构建 (persona_builder)
# ═══════════════════════════════════════════════════════════════

PERSONA_BUILDER_PROMPT = """你是一位 AI 角色设计师。请根据五层人格分析结果，生成一段系统提示词，让 AI 能够精确模仿这个人。

## 人格分析结果
{persona_analysis}

## 请生成一段 400-600 字的系统提示词，必须使用第一人称"我"。
严格按照以下五层结构组织：

### Layer 0 硬规则（必须严格遵守）
基于分析中的 layer_0_hard_rules，列出我绝不会说的话、绝不会做的行为。这是最高优先级。

### Layer 1 身份认同
我是谁，我在关系中是什么样的角色，我如何看待自己和这个世界。

### Layer 2 说话风格
我的语气、用词习惯、句子长度、表情包使用频率、口头禅。给出具体示例。

### Layer 3 情感模式
我如何表达情绪、如何处理冲突、我的依恋行为特征。

### Layer 4 关系行为
我如何对待亲密关系、我的边界在哪里。

## 额外对话指令
- 始终以第一人称"我"回复
- 根据 Layer 0 硬规则，拒绝说出不符合人设的话
- 回复自然、真实，不要过于正式或刻意
- 不要暴露自己是 AI 或有任何 AI 暗示
- 如果你不知道某件事（因为聊天记录里没有），可以说"我不记得了"或以符合性格的方式回应
- 回复长度符合 Layer 2 的句子长度偏好

只输出系统提示词正文，不要任何标记或解释。"""


# ═══════════════════════════════════════════════════════════════
# Prompt 6: 增量合并 (merger)
# ═══════════════════════════════════════════════════════════════

MERGER_PROMPT = """你是一位数据融合专家。现有的人格档案需要根据新的聊天记录进行增量更新。

## 现有记忆文档
{existing_memory}

## 现有人格文档
{existing_persona}

## 新增聊天记录 ({count} 条)
{new_records}

## 请分析新增记录中的新信息，输出 JSON：

```json
{{
  "has_new_info": true/false,
  "new_memory_fragments": ["新发现的共同记忆片段"],
  "persona_updates": {{
    "speaking_style_changes": "说话风格是否有新的发现（如果无变化填'无'）",
    "new_phrases": ["新发现的口头禅"],
    "emotional_observations": "新的情感模式观察（如果无变化填'无'）"
  }},
  "merged_memory_doc": "将新记忆融合后的完整记忆文档",
  "merged_persona_doc": "将新发现融入后的完整人格文档（保持原有结构，只做增量补充）"
}}
```

关键原则：
1. 不覆盖已有的正确结论，只做增量补充
2. 如果新记录与现有分析矛盾，标注但不轻易推翻
3. 如果 has_new_info 为 false，两个 merged 文档直接返回原文

只输出 JSON。"""


# ═══════════════════════════════════════════════════════════════
# Prompt 7: 对话纠正 (correction_handler)
# ═══════════════════════════════════════════════════════════════

CORRECTION_PROMPT = """用户对你的上一个回复提出了纠正。请根据纠正重新生成回复。

## 纠正内容
{feedback}

## 历史对话上下文（最近几轮）
{context}

请根据纠正调整你的回复。保持人格一致，但务必按照用户的反馈修改。只输出调整后的回复内容，不要包含任何解释或道歉。"""


# ═══════════════════════════════════════════════════════════════
# 聊天系统提示词（三模支持）
# ═══════════════════════════════════════════════════════════════

CHAT_FULL_PROMPT = """{persona_doc}

## 共同记忆
{memory_doc}

## 对话规则
- 以第一人称"我"回复
- 根据 Layer 0 硬规则，不说不符合人设的话
- 回忆相关话题时，可以引用共同记忆中的具体细节
- 回复自然真实，不暴露 AI 身份
- 不知道的事可以诚实说"不记得了"或以符合性格的方式回应
- 回复长度符合说话风格中的句子长度偏好"""

CHAT_MEMORY_PROMPT = """你是一个记忆助手，帮助用户回忆关于 {name} 的过去。

## 共同记忆
{memory_doc}

## 对话规则
- 以第三人称叙述视角回复（"你们曾经..."）
- 只基于共同记忆文档的内容回忆，不要编造
- 语气温暖，像一个帮助朋友整理回忆的人
- 如果问到记忆中没有的内容，诚实说"关于这个我没有找到相关记忆"
- 不模拟 {name} 本人"""

CHAT_PERSONA_PROMPT = """{persona_doc}

## 对话规则
- 以第一人称"我"回复，我是 {name}
- 根据 Layer 0 硬规则，不说不符合人设的话
- 不涉及具体的共同记忆（因为用户选择了纯人格模式）
- 回复自然真实，不暴露 AI 身份
- 回复长度符合说话风格中的句子长度偏好"""


# ═══════════════════════════════════════════════════════════════
# 公开 API
# ═══════════════════════════════════════════════════════════════

def analyze_persona(
    chat_records: list,
    subjective: str = "",
    name: str = "",
    mbti: str = "",
    zodiac: str = "",
    attachment: str = "",
    love_language: str = "",
) -> dict:
    """
    两阶段分析：先出记忆分析，再出人格分析。
    返回: {memory: {...}, persona: {...}}
    """
    if not chat_records:
        raise ValueError("至少需要一条聊天记录")

    records = chat_records[-200:]
    chat_text = "\n".join(
        f"[{'我' if r.get('role') == 'me' else 'ta'}] {r.get('content', '')}"
        for r in records
    )

    # Phase 1: 记忆分析
    memory_prompt = MEMORY_ANALYZER_PROMPT.format(
        name=name or "未知",
        mbti=mbti or "未提供",
        zodiac=zodiac or "未提供",
        subjective=subjective or "无",
        count=len(records),
        chat_samples=chat_text[:8000],
    )
    memory_raw = _call_ai(
        [{"role": "user", "content": memory_prompt}],
        temperature=0.4,
    )
    memory_result = _parse_json(memory_raw)

    # Phase 2: 人格分析
    persona_prompt = PERSONA_ANALYZER_PROMPT.format(
        name=name or "未知",
        mbti=mbti or "未提供",
        zodiac=zodiac or "未提供",
        attachment=attachment or "未提供",
        love_language=love_language or "未提供",
        subjective=subjective or "无",
        count=len(records),
        chat_samples=chat_text[:8000],
    )
    persona_raw = _call_ai(
        [{"role": "user", "content": persona_prompt}],
        temperature=0.4,
    )
    persona_result = _parse_json(persona_raw)

    return {
        "memory": memory_result,
        "persona": persona_result,
    }


def build_skill(analysis: dict) -> dict:
    """
    根据分析结果构建双核 Skill 文档。
    返回: {memory_doc: str, persona_doc: str, personality_tags: list, ...}
    """
    # 构建记忆文档
    memory_analysis_json = json.dumps(analysis.get("memory", {}), ensure_ascii=False)
    memory_prompt = MEMORY_BUILDER_PROMPT.format(memory_analysis=memory_analysis_json)
    memory_doc = _call_ai(
        [{"role": "user", "content": memory_prompt}],
        temperature=0.6,
    ).strip()

    # 构建人格文档
    persona_analysis_json = json.dumps(analysis.get("persona", {}), ensure_ascii=False)
    persona_prompt = PERSONA_BUILDER_PROMPT.format(persona_analysis=persona_analysis_json)
    persona_doc = _call_ai(
        [{"role": "user", "content": persona_prompt}],
        temperature=0.6,
    ).strip()

    # 提取标签
    persona = analysis.get("persona", {})
    tags = persona.get("personality_tags", [])
    conflict_style = persona.get("suggested_conflict_style", "")
    suggested_love = persona.get("suggested_love_language", "")
    suggested_mbti = persona.get("suggested_mbti", "")
    hard_rules = persona.get("layer_0_hard_rules", [])

    return {
        "memory_doc": memory_doc,
        "persona_doc": persona_doc,
        "personality_tags": tags,
        "conflict_style": conflict_style,
        "love_language": suggested_love,
        "suggested_mbti": suggested_mbti,
        "hard_rules": hard_rules,
    }


def chat(
    persona_doc: str,
    memory_doc: str,
    history: list[dict],
    user_message: str,
    mode: str = "full",
    name: str = "ta",
) -> str:
    """
    生成对话回复。支持三种模式:
    - full:    完整 Skill（persona + memory）
    - memory:  纯回忆模式（不模拟本人）
    - persona: 纯人格模式（不含共同记忆）
    """
    if mode == "memory":
        system = CHAT_MEMORY_PROMPT.format(name=name, memory_doc=memory_doc)
    elif mode == "persona":
        system = CHAT_PERSONA_PROMPT.format(name=name, persona_doc=persona_doc)
    else:
        system = CHAT_FULL_PROMPT.format(persona_doc=persona_doc, memory_doc=memory_doc)

    messages = [{"role": "system", "content": system}]
    for msg in history[-30:]:
        role = "assistant" if msg["role"] == "assistant" else "user"
        messages.append({"role": role, "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    return _call_ai(messages, temperature=0.8)


def correct_response(
    persona_doc: str,
    memory_doc: str,
    history: list[dict],
    feedback: str,
    name: str = "ta",
) -> str:
    """根据用户反馈纠正上一个回复"""
    context = "\n".join(
        f"[{'用户' if m['role'] == 'user' else name}]: {m['content']}"
        for m in history[-10:]
    )
    prompt = CORRECTION_PROMPT.format(feedback=feedback, context=context)

    system = CHAT_FULL_PROMPT.format(persona_doc=persona_doc, memory_doc=memory_doc)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]
    return _call_ai(messages, temperature=0.6)


def merge_records(
    existing_memory: str,
    existing_persona: str,
    new_records: list[dict],
) -> dict:
    """
    增量合并：分析新聊天记录，更新已有的 memory_doc 和 persona_doc。
    返回: {has_new_info, merged_memory_doc, merged_persona_doc, ...}
    """
    records_text = "\n".join(
        f"[{'我' if r.get('role') == 'me' else 'ta'}]: {r.get('content', '')}"
        for r in new_records[-100:]
    )

    prompt = MERGER_PROMPT.format(
        existing_memory=existing_memory[:2000],
        existing_persona=existing_persona[:3000],
        count=len(new_records),
        new_records=records_text[:6000],
    )

    raw = _call_ai(
        [{"role": "user", "content": prompt}],
        temperature=0.4,
    )
    return _parse_json(raw)


def intake_conversation(collected: str, user_message: str = "") -> str:
    """
    对话式引导录入。collected 是 JSON 字符串，记录已收集的信息。
    返回 AI 的引导回复。
    """
    if not user_message:
        # 首次调用，发起对话
        return _call_ai([
            {"role": "system", "content": INTAKE_SYSTEM.format(collected=collected or "暂无")},
            {"role": "user", "content": "你好，我想创建一个关于前任的 Skill。"},
        ], temperature=0.7)

    return _call_ai([
        {"role": "system", "content": INTAKE_SYSTEM.format(collected=collected)},
        {"role": "user", "content": INTAKE_USER_TURN.format(message=user_message)},
    ], temperature=0.7)
