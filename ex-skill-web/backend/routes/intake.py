"""
对话式引导录入路由
"""
from fastapi import APIRouter, HTTPException
from models import IntakeRequest
from services.ai import intake_conversation

router = APIRouter(prefix="/api/intake", tags=["intake"])


@router.post("/start")
async def start_intake():
    """开始对话式引导录入"""
    try:
        reply = intake_conversation(collected="{}", user_message="")
        return {
            "reply": reply,
            "collected": "{}",
            "is_complete": False,
        }
    except Exception as e:
        raise HTTPException(500, f"AI 初始化失败: {str(e)}")


@router.post("/continue")
async def continue_intake(req: IntakeRequest):
    """继续对话式引导"""
    try:
        reply = intake_conversation(
            collected=req.collected,
            user_message=req.message,
        )
        # 检测是否收集完成
        is_complete = "差不多了" in reply or "足够" in reply or "可以开始" in reply
        return {
            "reply": reply,
            "collected": req.collected,  # AI 不更新 collected，由前端管理
            "is_complete": is_complete,
        }
    except Exception as e:
        raise HTTPException(500, f"AI 回复失败: {str(e)}")
