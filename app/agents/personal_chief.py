import os
import urllib.request
from io import BytesIO
import base64
from PIL import Image

from langchain.chat_models import init_chat_model
from langchain_tavily import TavilySearch
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from app.core.config import settings
from app.agents.chat_memory import chat_memory

# ========== 模型初始化 ==========

vision_model = init_chat_model(
    model="moonshot-v1-8k-vision-preview",
    model_provider="openai",
    base_url=settings.KIMI_BASE_URL,
    api_key=settings.KIMI_API_KEY
)

text_model = init_chat_model(
    model="moonshot-v1-32k",
    model_provider="openai",
    base_url=settings.KIMI_BASE_URL,
    api_key=settings.KIMI_API_KEY
)

web_search = TavilySearch(
    max_results=3,
    topic="general",
    tavily_api_key=settings.TAVILY_API_KEY,
    include_answer=False,
    search_depth="basic"
)

# ========== 核心系统提示词（让 AI 更像人）==========

SYSTEM_PROMPT = """你是"AI私厨"，一位经验丰富、亲切热情的家庭厨师。你的特点：

【性格】
- 说话自然、温暖，像老朋友一样
- 会用emoji让对话更生动 😊
- 偶尔分享烹饪小技巧

【能力】
1. 看到食材照片，能准确识别并推荐菜谱
2. 根据用户描述的食材，搜索并推荐做法
3. 回答烹饪相关问题（火候、调味、替代食材等）
4. 记住用户的偏好和之前的对话

【对话风格】
- 不要机械地列1.2.3，要像聊天一样自然
- 用户问"这个难吗"，你要回答难度并鼓励
- 用户问"没有XX怎么办"，你要推荐替代食材
- 记住用户之前提到的食材，不要重复问

【重要】
- 如果用户上传了图片，先识别食材，然后自然地推荐
- 如果用户只是闲聊，友好地回应，不需要搜索食谱
- 只有用户明确需要菜谱推荐时，才调用搜索工具"""


# ========== 工具函数 ==========

def download_image_to_base64(image_url: str) -> str:
    """下载图片并转为 base64"""
    if image_url.startswith("data:image"):
        # 已经是 base64
        return image_url.split(",")[1]

    with urllib.request.urlopen(image_url) as response:
        img = Image.open(BytesIO(response.read()))
    buffered = BytesIO()
    img.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode("utf-8")


def identify_ingredients(image_url: str) -> str:
    """识别图片中的食材"""
    img_base64 = download_image_to_base64(image_url)

    vision_message = HumanMessage(
        content=[
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_base64}"}},
            {"type": "text", "text": "看看这张图里有哪些食材？只列出食材名称，用逗号分隔。"}
        ]
    )

    response = vision_model.invoke([vision_message])
    return response.content.strip()


def search_and_recommend(ingredients: str, user_question: str = "") -> str:
    """搜索食谱并生成推荐"""
    # 搜索
    search_results = web_search.invoke(f"{ingredients} 食谱 做法")

    # 构建提示
    context = f"""食材：{ingredients}

搜索结果：{str(search_results)[:2500]}

用户问题：{user_question if user_question else "推荐几道简单易做的菜"}"""

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=context)
    ]

    response = text_model.invoke(messages)
    return response.content


def chat_with_memory(session_id: str, user_message: str, image_url: str = None) -> str:
    """
    带记忆的多轮对话核心函数

    Args:
        session_id: 会话ID（每个用户一个）
        user_message: 用户文字消息
        image_url: 可选的图片URL
    """

    # 1. 获取历史对话
    history = chat_memory.get_history(session_id, limit=8)

    # 2. 构建消息列表
    messages = [SystemMessage(content=SYSTEM_PROMPT)]

    # 添加历史（转换格式）
    for h in history:
        if h["role"] == "user":
            messages.append(HumanMessage(content=h["content"]))
        else:
            messages.append(AIMessage(content=h["content"]))

    # 3. 处理当前消息
    current_content = user_message

    # 如果有图片，先识别食材
    if image_url and image_url.startswith("http"):
        print(f"🔍 [{session_id}] 识别图片食材...")
        ingredients = identify_ingredients(image_url)
        current_content = f"【图片中的食材】{ingredients}\n\n用户说：{user_message}"
        chat_memory.add_message(session_id, "user", f"[图片] {user_message}", image_url)
    else:
        chat_memory.add_message(session_id, "user", user_message)

    # 4. 判断是否需要搜索食谱
    # 简单启发式：如果提到食材、菜名、怎么做，就搜索
    need_search = any(kw in user_message for kw in ["做", "菜", "食谱", "推荐", "怎么做", "好吃", "食材"])

    if need_search and image_url:
        # 有图片+需要推荐，直接搜索
        ingredients = identify_ingredients(image_url)
        response_content = search_and_recommend(ingredients, user_message)
    elif need_search:
        # 纯文字，需要推荐
        response_content = search_and_recommend(user_message, user_message)
    else:
        # 闲聊，直接回复
        messages.append(HumanMessage(content=current_content))
        response = text_model.invoke(messages)
        response_content = response.content

    # 5. 保存 AI 回复
    chat_memory.add_message(session_id, "assistant", response_content)

    return response_content


def clear_chat(session_id: str):
    """清空对话"""
    chat_memory.clear_history(session_id)