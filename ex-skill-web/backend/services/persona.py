"""
Persona 数据服务 — JSON 文件持久化 + 版本管理 + 增量合并
"""
import json
import os
import shutil
from typing import Optional
from datetime import datetime
from config import PERSONAS_DIR, CHATS_DIR, DATA_DIR
from models import Persona, PersonaCreateRequest, PersonaVersion

VERSIONS_DIR = os.path.join(DATA_DIR, "versions")
os.makedirs(VERSIONS_DIR, exist_ok=True)


def _persona_path(persona_id: str) -> str:
    return os.path.join(PERSONAS_DIR, f"{persona_id}.json")


def _chat_path(persona_id: str) -> str:
    return os.path.join(CHATS_DIR, f"{persona_id}.json")


def _versions_dir(persona_id: str) -> str:
    d = os.path.join(VERSIONS_DIR, persona_id)
    os.makedirs(d, exist_ok=True)
    return d


# ── Persona CRUD ───────────────────────────────────────────────

def list_all() -> list[dict]:
    personas = []
    files = sorted(os.listdir(PERSONAS_DIR), reverse=True) if os.path.exists(PERSONAS_DIR) else []
    for fname in files:
        if fname.endswith(".json"):
            try:
                with open(os.path.join(PERSONAS_DIR, fname), "r", encoding="utf-8") as f:
                    data = json.load(f)
                personas.append({
                    "id": data.get("id", ""),
                    "name": data.get("name", ""),
                    "slug": data.get("slug", ""),
                    "created_at": data.get("created_at", ""),
                    "version": data.get("version", 1),
                    "mbti": data.get("mbti"),
                    "zodiac": data.get("zodiac"),
                    "personality_tags": data.get("personality_tags", []),
                    "tags": data.get("tags", []),
                    "is_let_go": data.get("is_let_go", False),
                    "chat_count": data.get("chat_count", 0),
                    "merge_count": data.get("merge_count", 0),
                })
            except (json.JSONDecodeError, KeyError):
                continue
    return personas


def get(persona_id: str) -> Optional[dict]:
    path = _persona_path(persona_id)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def create(
    req: PersonaCreateRequest,
    memory_doc: str,
    persona_doc: str,
    hard_rules: list,
    analysis_raw: dict,
    build_result: dict,
) -> dict:
    """创建 Persona（含双核 Skill 文档）"""
    import uuid

    persona_id = uuid.uuid4().hex[:12]
    slug = req.slug or req.name.lower().replace(" ", "-")

    existing_slugs = {p["slug"] for p in list_all()}
    base_slug = slug
    counter = 1
    while slug in existing_slugs:
        slug = f"{base_slug}-{counter}"
        counter += 1

    persona_data = {
        "id": persona_id,
        "name": req.name,
        "slug": slug,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
        "version": 1,

        "mbti": req.mbti or build_result.get("suggested_mbti"),
        "zodiac": req.zodiac,
        "attachment_style": req.attachment_style,
        "love_language": req.love_language or build_result.get("love_language"),
        "conflict_style": req.conflict_style or build_result.get("conflict_style"),

        "personality_tags": (req.personality_tags or []) + build_result.get("personality_tags", []),
        "tags": req.tags or [],

        "subjective_description": req.subjective_description,
        "chat_records": [r.model_dump() if hasattr(r, 'model_dump') else r for r in req.chat_records],
        "chat_count": len(req.chat_records),

        "memory_doc": memory_doc,
        "persona_doc": persona_doc,
        "hard_rules": hard_rules,

        "memory_analysis_raw": analysis_raw.get("memory", {}),
        "persona_analysis_raw": analysis_raw.get("persona", {}),

        "speaking_style_summary": analysis_raw.get("persona", {}).get("layer_2_speaking_style", {}).get("tone", ""),
        "emotional_summary": analysis_raw.get("persona", {}).get("layer_3_emotional_patterns", {}).get("expression_style", ""),

        "is_let_go": False,
        "versions": [],
        "merge_count": 0,
    }

    with open(_persona_path(persona_id), "w", encoding="utf-8") as f:
        json.dump(persona_data, f, ensure_ascii=False, indent=2)

    # 保存初始版本
    _save_version(persona_id, 1, memory_doc, persona_doc, "初始创建")

    return persona_data


def update(persona_id: str, updates: dict) -> Optional[dict]:
    """更新 Persona 元数据"""
    data = get(persona_id)
    if not data:
        return None

    allowed = [
        "name", "mbti", "zodiac", "attachment_style", "love_language",
        "conflict_style", "subjective_description", "personality_tags", "tags",
    ]
    for key, value in updates.items():
        if key in allowed and value is not None:
            data[key] = value

    data["updated_at"] = datetime.now().isoformat()
    data["version"] = data.get("version", 1) + 1

    with open(_persona_path(persona_id), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def delete(persona_id: str) -> bool:
    pp = _persona_path(persona_id)
    cp = _chat_path(persona_id)
    vd = _versions_dir(persona_id)
    deleted = False
    if os.path.exists(pp):
        os.remove(pp)
        deleted = True
    if os.path.exists(cp):
        os.remove(cp)
    if os.path.exists(vd):
        shutil.rmtree(vd)
    return deleted


def let_go(persona_id: str) -> Optional[dict]:
    data = get(persona_id)
    if not data:
        return None
    data["is_let_go"] = True
    data["updated_at"] = datetime.now().isoformat()
    with open(_persona_path(persona_id), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


# ── 增量合并 ──────────────────────────────────────────────────

def merge_new_records(persona_id: str, new_records: list[dict], merge_result: dict) -> Optional[dict]:
    """增量合并新聊天记录"""
    data = get(persona_id)
    if not data:
        return None

    has_new = merge_result.get("has_new_info", False)
    if not has_new:
        # 没有新信息，仅追加记录
        existing_records = data.get("chat_records", [])
        existing_records.extend(new_records)
        data["chat_records"] = existing_records
        data["chat_count"] = len(existing_records)
        data["updated_at"] = datetime.now().isoformat()
        with open(_persona_path(persona_id), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return data

    # 有新信息：更新双核文档
    new_memory = merge_result.get("merged_memory_doc", data.get("memory_doc", ""))
    new_persona = merge_result.get("merged_persona_doc", data.get("persona_doc", ""))

    old_version = data.get("version", 1)
    new_version = old_version + 1

    # 保存旧版本
    _save_version(persona_id, old_version, data.get("memory_doc", ""), data.get("persona_doc", ""), "合并前的版本")

    # 更新
    existing_records = data.get("chat_records", [])
    existing_records.extend(new_records)
    data["chat_records"] = existing_records
    data["chat_count"] = len(existing_records)
    data["memory_doc"] = new_memory
    data["persona_doc"] = new_persona
    data["merge_count"] = data.get("merge_count", 0) + 1
    data["version"] = new_version
    data["updated_at"] = datetime.now().isoformat()

    _save_version(persona_id, new_version, new_memory, new_persona, f"增量合并 (v{new_version})")

    with open(_persona_path(persona_id), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return data


# ── 版本管理 ──────────────────────────────────────────────────

def _save_version(persona_id: str, version: int, memory_doc: str, persona_doc: str, description: str = ""):
    vdata = {
        "version": version,
        "created_at": datetime.now().isoformat(),
        "memory_doc": memory_doc,
        "persona_doc": persona_doc,
        "description": description,
    }
    vpath = os.path.join(_versions_dir(persona_id), f"v{version}.json")
    with open(vpath, "w", encoding="utf-8") as f:
        json.dump(vdata, f, ensure_ascii=False, indent=2)

    # 更新主文件中的版本列表
    data = get(persona_id)
    if data:
        versions = data.get("versions", [])
        # 避免重复
        if not any(v.get("version") == version for v in versions):
            versions.append({
                "version": version,
                "created_at": vdata["created_at"],
                "description": description,
            })
            data["versions"] = versions
            with open(_persona_path(persona_id), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)


def list_versions(persona_id: str) -> list[dict]:
    data = get(persona_id)
    if not data:
        return []
    return sorted(data.get("versions", []), key=lambda v: v["version"], reverse=True)


def get_version(persona_id: str, version: int) -> Optional[dict]:
    vpath = os.path.join(_versions_dir(persona_id), f"v{version}.json")
    if not os.path.exists(vpath):
        return None
    with open(vpath, "r", encoding="utf-8") as f:
        return json.load(f)


def rollback(persona_id: str, target_version: int) -> Optional[dict]:
    """回滚到指定版本"""
    data = get(persona_id)
    if not data:
        return None

    target = get_version(persona_id, target_version)
    if not target:
        return None

    old_version = data.get("version", 1)
    new_version = old_version + 1

    # 保存当前版本
    _save_version(persona_id, old_version, data.get("memory_doc", ""), data.get("persona_doc", ""), f"回滚前的版本 (回滚到 v{target_version})")

    data["memory_doc"] = target["memory_doc"]
    data["persona_doc"] = target["persona_doc"]
    data["version"] = new_version
    data["updated_at"] = datetime.now().isoformat()

    _save_version(persona_id, new_version, target["memory_doc"], target["persona_doc"], f"回滚到 v{target_version}")

    with open(_persona_path(persona_id), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return data


# ── 聊天历史 ──────────────────────────────────────────────────

def get_chat_history(persona_id: str) -> list[dict]:
    path = _chat_path(persona_id)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f).get("messages", [])


def save_chat_message(persona_id: str, role: str, content: str):
    path = _chat_path(persona_id)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"persona_id": persona_id, "messages": []}
    data["messages"].append({
        "role": role,
        "content": content,
        "timestamp": datetime.now().isoformat(),
    })
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def clear_chat_history(persona_id: str):
    path = _chat_path(persona_id)
    if os.path.exists(path):
        os.remove(path)


def remove_last_assistant_message(persona_id: str):
    """移除最后一条 assistant 消息（用于纠正）"""
    path = _chat_path(persona_id)
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    msgs = data.get("messages", [])
    if msgs and msgs[-1]["role"] == "assistant":
        msgs.pop()
    data["messages"] = msgs
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
