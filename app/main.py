from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

from app.agents.personal_chief import chat_with_memory, clear_chat

app = FastAPI(
    title="AI私厨 API",
    description="你的智能烹饪助手，有记忆、会聊天",
    version="0.2.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== 数据模型 ==========

class ChatRequest(BaseModel):
    session_id: str = Field(description="会话ID，每个用户唯一")
    message: str = Field(default="", description="用户文字消息")
    image_url: Optional[str] = Field(default=None, description="图片URL（可选）")

class ChatResponse(BaseModel):
    reply: str
    session_id: str

class ClearRequest(BaseModel):
    session_id: str

# ========== API 路由 ==========

@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    多轮对话接口
    - 支持纯文字聊天
    - 支持图片+文字
    - 自动维护对话记忆
    """
    reply = chat_with_memory(
        session_id=request.session_id,
        user_message=request.message,
        image_url=request.image_url
    )
    return ChatResponse(reply=reply, session_id=request.session_id)


@app.post("/api/v1/clear")
async def clear(request: ClearRequest):
    """清空对话历史"""
    clear_chat(request.session_id)
    return {"status": "success", "message": "对话已清空"}


@app.get("/")
async def root():
    return {
        "message": "AI私厨服务运行中",
        "version": "0.2.0",
        "features": ["多轮对话", "图片识别", "食谱推荐", "对话记忆"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8001, reload=True)