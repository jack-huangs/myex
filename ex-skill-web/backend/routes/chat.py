"""
聊天路由 — 支持三模式: full / memory / persona
"""
from fastapi import APIRouter, HTTPException
from models import ChatRequest
from services import persona as persona_svc
from services.ai import chat as ai_chat, correct_response as ai_correct

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.get("/{persona_id}")
async def get_history(persona_id: str):
    persona = persona_svc.get(persona_id)
    if not persona:
        raise HTTPException(404, "Persona 不存在")
    messages = persona_svc.get_chat_history(persona_id)
    return {
        "persona_id": persona_id,
        "persona_name": persona["name"],
        "messages": messages,
    }


@router.post("/{persona_id}")
async def send_message(persona_id: str, req: ChatRequest):
    """发送消息并获取回复。mode: full / memory / persona"""
    persona = persona_svc.get(persona_id)
    if not persona:
        raise HTTPException(404, "Persona 不存在")
    if persona.get("is_let_go"):
        raise HTTPException(400, "你已经放下了这个人，无法继续对话")

    mode = req.mode or "full"
    if mode not in ("full", "memory", "persona"):
        raise HTTPException(400, "mode 必须是 full / memory / persona")

    history = persona_svc.get_chat_history(persona_id)

    # 保存用户消息
    persona_svc.save_chat_message(persona_id, "user", req.message)

    # AI 生成回复
    try:
        reply = ai_chat(
            persona_doc=persona.get("persona_doc", ""),
            memory_doc=persona.get("memory_doc", ""),
            history=history,
            user_message=req.message,
            mode=mode,
            name=persona.get("name", "ta"),
        )
    except Exception as e:
        raise HTTPException(500, f"AI 回复失败: {str(e)}")

    # 保存 AI 回复
    persona_svc.save_chat_message(persona_id, "assistant", reply)

    return {
        "reply": reply,
        "persona_id": persona_id,
        "mode": mode,
    }


@router.post("/{persona_id}/correct")
async def correct_last_reply(persona_id: str, req: ChatRequest):
    """纠正上一个回复"""
    persona = persona_svc.get(persona_id)
    if not persona:
        raise HTTPException(404, "Persona 不存在")

    history = persona_svc.get_chat_history(persona_id)

    # 移除最后一条 assistant 消息
    persona_svc.remove_last_assistant_message(persona_id)
    if history and history[-1]["role"] == "assistant":
        history.pop()

    try:
        new_reply = ai_correct(
            persona_doc=persona.get("persona_doc", ""),
            memory_doc=persona.get("memory_doc", ""),
            history=history,
            feedback=req.message,
            name=persona.get("name", "ta"),
        )
    except Exception as e:
        raise HTTPException(500, f"AI 纠正失败: {str(e)}")

    persona_svc.save_chat_message(persona_id, "assistant", new_reply)
    return {"reply": new_reply, "persona_id": persona_id}


@router.delete("/{persona_id}")
async def clear_history(persona_id: str):
    persona_svc.clear_chat_history(persona_id)
    return {"ok": True}
