"""
文件上传与解析路由
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from services.file_parser import parse_file

router = APIRouter(prefix="/api/parse", tags=["parse"])

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/chat")
async def parse_chat_file(
    file: UploadFile = File(...),
    me_name: str = Form(default=""),
):
    """
    上传聊天记录文件，自动解析格式并返回对话列表。

    支持: .txt / .csv / .json / .html
    可选参数 me_name: 你的名字，用于自动区分"我"和"对方"
    """
    # 校验扩展名
    filename = file.filename or "chat.txt"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"
    allowed = {"txt", "csv", "json", "html", "htm"}
    if ext not in allowed:
        raise HTTPException(400, f"不支持的文件格式: .{ext}。支持: {', '.join(allowed)}")

    # 读取文件内容
    raw = await file.read()
    if len(raw) > MAX_FILE_SIZE:
        raise HTTPException(400, f"文件过大，最大 {MAX_FILE_SIZE // 1024 // 1024}MB")
    if len(raw) == 0:
        raise HTTPException(400, "文件为空")

    # 解析
    try:
        result = parse_file(filename, raw, me_name)
    except Exception as e:
        raise HTTPException(422, f"文件解析失败: {str(e)}")

    if not result.records:
        raise HTTPException(422, "未能从文件中解析出任何聊天记录。请检查文件格式，或尝试手动粘贴。")

    return {
        "filename": filename,
        "format": result.source_format,
        "participants": result.participants,
        "records": result.records,
        "total": len(result.records),
    }
