"""
Persona 管理路由 — 双核 Skill + 版本管理 + 增量合并 + 对话式录入
"""
from fastapi import APIRouter, HTTPException
from models import (
    PersonaCreateRequest,
    PersonaUpdateRequest,
    ChatRecord,
    MergeRequest,
    IntakeRequest,
)
from services import persona as persona_svc
from services.ai import analyze_persona, build_skill, merge_records, intake_conversation

router = APIRouter(prefix="/api/personas", tags=["personas"])


@router.get("")
async def list_personas():
    return persona_svc.list_all()


@router.get("/{persona_id}")
async def get_persona(persona_id: str):
    data = persona_svc.get(persona_id)
    if not data:
        raise HTTPException(404, "Persona 不存在")
    return data


@router.post("")
async def create_persona(req: PersonaCreateRequest):
    """创建 Persona — 两阶段分析 + 双核构建"""
    chat_dicts = [r.model_dump() for r in req.chat_records]
    if not chat_dicts:
        raise HTTPException(400, "至少需要一条聊天记录")

    # Phase 1: 两阶段 AI 分析（记忆 + 人格）
    try:
        analysis = analyze_persona(
            chat_records=chat_dicts,
            subjective=req.subjective_description,
            name=req.name,
            mbti=req.mbti or "",
            zodiac=req.zodiac or "",
            attachment=req.attachment_style or "",
            love_language=req.love_language or "",
        )
    except Exception as e:
        analysis = _fallback_analysis(req)

    # Phase 2: 双核 Skill 构建
    try:
        build = build_skill(analysis)
    except Exception as e:
        build = _fallback_build(req)

    # Phase 3: 持久化
    data = persona_svc.create(
        req=req,
        memory_doc=build.get("memory_doc", ""),
        persona_doc=build.get("persona_doc", ""),
        hard_rules=build.get("hard_rules", []),
        analysis_raw=analysis,
        build_result=build,
    )
    return data


def _fallback_analysis(req: PersonaCreateRequest) -> dict:
    return {
        "memory": {"timeline": [], "key_moments": []},
        "persona": {
            "layer_0_hard_rules": [],
            "layer_1_identity": {},
            "layer_2_speaking_style": {},
            "layer_3_emotional_patterns": {},
            "layer_4_relational_behavior": {},
            "personality_tags": req.personality_tags,
            "suggested_mbti": req.mbti,
            "suggested_conflict_style": req.conflict_style,
            "suggested_love_language": req.love_language,
        },
    }


def _fallback_build(req: PersonaCreateRequest) -> dict:
    return {
        "memory_doc": f"关于 {req.name} 的回忆。",
        "persona_doc": f"你是 {req.name}。请自然地聊天。",
        "hard_rules": [],
        "personality_tags": req.personality_tags,
        "conflict_style": req.conflict_style or "",
        "love_language": req.love_language or "",
        "suggested_mbti": req.mbti,
    }


@router.put("/{persona_id}")
async def update_persona(persona_id: str, req: PersonaUpdateRequest):
    updates = req.model_dump(exclude_none=True)
    data = persona_svc.update(persona_id, updates)
    if not data:
        raise HTTPException(404, "Persona 不存在")
    return data


@router.delete("/{persona_id}")
async def delete_persona(persona_id: str):
    ok = persona_svc.delete(persona_id)
    if not ok:
        raise HTTPException(404, "Persona 不存在")
    return {"ok": True}


@router.post("/{persona_id}/let-go")
async def let_go(persona_id: str):
    data = persona_svc.let_go(persona_id)
    if not data:
        raise HTTPException(404, "Persona 不存在")
    return {
        "ok": True,
        "message": f"你放下了 {data['name']}。回忆仍在，但不再打扰。",
    }


@router.post("/{persona_id}/merge")
async def merge(persona_id: str, req: MergeRequest):
    """增量合并新的聊天记录"""
    data = persona_svc.get(persona_id)
    if not data:
        raise HTTPException(404, "Persona 不存在")

    dicts = [r.model_dump() for r in req.records]
    if not dicts:
        raise HTTPException(400, "至少需要一条新记录")

    try:
        merge_result = merge_records(
            existing_memory=data.get("memory_doc", ""),
            existing_persona=data.get("persona_doc", ""),
            new_records=dicts,
        )
    except Exception as e:
        raise HTTPException(500, f"增量合并失败: {str(e)}")

    updated = persona_svc.merge_new_records(persona_id, dicts, merge_result)
    if not updated:
        raise HTTPException(500, "保存失败")

    return {
        "ok": True,
        "has_new_info": merge_result.get("has_new_info", False),
        "new_version": updated["version"],
        "merge_count": updated.get("merge_count", 0),
        "persona": updated,
    }


@router.get("/{persona_id}/versions")
async def list_versions(persona_id: str):
    """列出所有历史版本"""
    data = persona_svc.get(persona_id)
    if not data:
        raise HTTPException(404, "Persona 不存在")
    return persona_svc.list_versions(persona_id)


@router.get("/{persona_id}/versions/{version}")
async def get_version(persona_id: str, version: int):
    """获取指定版本详情"""
    v = persona_svc.get_version(persona_id, version)
    if not v:
        raise HTTPException(404, f"版本 v{version} 不存在")
    return v


@router.post("/{persona_id}/rollback/{version}")
async def rollback(persona_id: str, version: int):
    """回滚到指定版本"""
    data = persona_svc.rollback(persona_id, version)
    if not data:
        raise HTTPException(404, "Persona 或版本不存在")
    return {
        "ok": True,
        "message": f"已回滚到 v{version}",
        "new_version": data["version"],
        "persona": data,
    }
