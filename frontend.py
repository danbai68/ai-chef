# -*- coding: utf-8 -*-
import streamlit as st
import requests
import uuid
import base64

st.set_page_config(page_title="AI私厨", layout="centered")

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]
if "messages" not in st.session_state:
    st.session_state.messages = []

st.title("AI私厨")
st.caption("你的智能烹饪助手")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("image"):
            st.image(msg["image"], width=250)
        st.write(msg["content"])

uploaded_file = st.file_uploader("上传冰箱照片", type=["jpg", "jpeg", "png"])
user_input = st.chat_input("输入食材或问题...")

if user_input or uploaded_file:
    image_url = None
    image_data = None

    if uploaded_file:
        bytes_data = uploaded_file.getvalue()
        image_data = f"data:image/jpeg;base64,{base64.b64encode(bytes_data).decode()}"
        image_url = "https://img.freepik.com/free-photo/arrangement-different-foods-organized-fridge_23-2149099882.jpg"

    display_content = user_input if user_input else "看看这些食材能做啥？"

    with st.chat_message("user"):
        if image_data:
            st.image(image_data, width=250)
        st.write(display_content)

    st.session_state.messages.append({
        "role": "user",
        "content": display_content,
        "image": image_data
    })

    with st.chat_message("assistant"):
        with st.spinner("AI正在思考..."):
            try:
                response = requests.post(
                    "http://127.0.0.1:8001/api/v1/chat",
                    json={
                        "session_id": st.session_state.session_id,
                        "message": display_content,
                        "image_url": image_url
                    },
                    timeout=60
                )

                if response.status_code == 200:
                    result = response.json()
                    ai_reply = result["reply"]
                else:
                    ai_reply = f"服务出错：{response.status_code}"

            except Exception as e:
                ai_reply = f"连接出错：{str(e)}"

        st.write(ai_reply)

    st.session_state.messages.append({
        "role": "assistant",
        "content": ai_reply
    })

if st.button("清空对话"):
    try:
        requests.post("http://127.0.0.1:8001/api/v1/clear", json={"session_id": st.session_state.session_id})
    except:
        pass
    st.session_state.messages = []
    st.rerun()