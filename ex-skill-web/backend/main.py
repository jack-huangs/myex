"""
ex-skill-web 后端入口
启动: uvicorn main:app --reload --port 8765
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.personas import router as personas_router
from routes.chat import router as chat_router
from routes.parse import router as parse_router
from routes.intake import router as intake_router

app = FastAPI(
    title="ex-skill-web",
    description="克隆前任 Skill — Web 版",
    version="1.0.0",
)

# CORS — 允许前端跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(personas_router)
app.include_router(chat_router)
app.include_router(parse_router)
app.include_router(intake_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "ex-skill-web"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8765)
