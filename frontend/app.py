
import json
import requests
import streamlit as st

# 页面设置
st.set_page_config(
    page_title="My First LLM Chatbot",
    page_icon="🤖",
    layout="centered"
)

API_URL = "http://127.0.0.1:8000/chat/stream"

st.title("🤖 My First LLM Chatbot")
st.caption("基于 FastAPI + 大模型 API 的智能对话系统")

# 初始化对话历史
if "messages" not in st.session_state:
    st.session_state.messages = []

# 清空历史按钮
if st.button("清空对话"):
    st.session_state.messages = []
    st.rerun()

# 展示已有对话
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 用户输入
prompt = st.chat_input("请输入你想问的问题...")

if prompt:

    # 保存用户问题
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    # 显示模型回答
    with st.chat_message("assistant"):
        answer_box = st.empty()
        full_response = ""

        try:
            # 向后端发送完整对话历史
            response = requests.post(
                API_URL,
                json={
                    "messages": st.session_state.messages
                },
                stream=True,
                timeout=(10, 180)
            )

            response.raise_for_status()

            # 接收后端的 SSE 数据
            for line in response.iter_lines(
                decode_unicode=True
            ):

                if not line:
                    continue

                if isinstance(line, bytes):
                    line = line.decode("utf-8")

                if not line.startswith("data: "):
                    continue

                data = line[6:]

                if data == "[DONE]":
                    break

                result = json.loads(data)

                if "error" in result:
                    raise RuntimeError(result["error"])

                full_response += result["content"]

                answer_box.markdown(full_response + "▌")

            answer_box.markdown(full_response)

            # 保存模型回答
            st.session_state.messages.append({
                "role": "assistant",
                "content": full_response
            })

        except Exception as e:
            answer_box.error(f"请求失败：{e}")
