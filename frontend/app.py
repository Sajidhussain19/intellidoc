# frontend/app.py
# Production Streamlit UI — calls FastAPI backend

import streamlit as st
import requests
import os

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Document Assistant",
    page_icon="📄",
    layout="wide"
)

if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None
if "current_doc" not in st.session_state:
    st.session_state.current_doc = None
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []


def api_post(endpoint, data, auth=False):
    headers = {}
    if auth and st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    try:
        response = requests.post(
            f"{API_URL}{endpoint}", json=data, headers=headers
        )
        return response.json(), response.status_code
    except Exception as e:
        return {"detail": str(e)}, 500


def api_get(endpoint):
    headers = {}
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    try:
        response = requests.get(f"{API_URL}{endpoint}", headers=headers)
        return response.json(), response.status_code
    except Exception as e:
        return {"detail": str(e)}, 500


def api_upload(file_bytes, filename):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    try:
        response = requests.post(
            f"{API_URL}/documents/upload",
            files={"file": (filename, file_bytes)},
            headers=headers
        )
        return response.json(), response.status_code
    except Exception as e:
        return {"detail": str(e)}, 500

def api_delete(doc_id):
    token = st.session_state.token
    if not token:
        st.error("No token found — please login again")
        return 401
    headers = {"Authorization": f"Bearer {token}"}
    try:
        response = requests.delete(
            f"{API_URL}/documents/{doc_id}",
            headers=headers
        )
        print(f"Delete response: {response.status_code} - {response.text}")
        return response.status_code
    except Exception as e:
        print(f"Delete error: {e}")
        return 500

def confidence_badge(level):
    icons = {
        "HIGH": "🟢",
        "MEDIUM": "🟡",
        "LOW": "🔴",
        "WEB": "🌐"
    }
    icon = icons.get(level, "⚪")
    return f"{icon} {level} confidence"


def show_login_page():
    st.title("📄 Document Assistant")
    st.markdown("*Turn any document into an expert you can talk to*")
    st.divider()

    tab1, tab2 = st.tabs(["Login", "Sign Up"])

    with tab1:
        st.subheader("Welcome back")
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")

        if st.button("Login", use_container_width=True):
            if email and password:
                data, status = api_post("/auth/login", {
                    "email": email,
                    "password": password
                })
                if status == 200:
                    st.session_state.token = data["access_token"]
                    st.session_state.user = data
                    st.rerun()
                else:
                    st.error(data.get("detail", "Login failed"))
            else:
                st.warning("Please enter email and password")

    with tab2:
        st.subheader("Create account")
        new_email = st.text_input("Email", key="signup_email")
        new_username = st.text_input("Username", key="signup_user")
        new_password = st.text_input(
            "Password (min 8 chars)", type="password", key="signup_pass"
        )

        if st.button("Create Account", use_container_width=True):
            if new_email and new_username and new_password:
                data, status = api_post("/auth/signup", {
                    "email": new_email,
                    "username": new_username,
                    "password": new_password
                })
                if status == 200:
                    st.session_state.token = data["access_token"]
                    st.session_state.user = data
                    st.success("Account created!")
                    st.rerun()
                else:
                    st.error(data.get("detail", "Signup failed"))
            else:
                st.warning("Please fill all fields")


def show_main_app():

    with st.sidebar:
        st.title("📄 Document Assistant")
        user = st.session_state.user
        st.markdown(f"👤 **{user['username']}**")
        st.divider()

        st.subheader("Upload Document")
        uploaded_file = st.file_uploader("PDF or Word file", type=["pdf", "docx"])

        if uploaded_file:
            if st.button("Process Document", use_container_width=True):
                with st.spinner("Uploading..."):
                    data, status = api_upload(
                        uploaded_file.read(), uploaded_file.name
                    )
                if status == 200:
                    st.success("Uploaded! Processing in background...")
                    st.info("Refresh the document list in a moment.")
                else:
                    st.error(data.get("detail", "Upload failed"))

        st.divider()

        st.subheader("My Documents")
        if st.button("Refresh", use_container_width=True):
            st.rerun()

        docs, status = api_get("/documents/")
        if status == 200 and docs:
            for doc in docs:
                status_icon = {
                    "ready": "✅",
                    "processing": "⏳",
                    "error": "❌"
                }.get(doc["status"], "❓")

                label = f"{status_icon} {doc['original_filename']}"
                col1, col2 = st.columns([4, 1])

                with col1:
                    if doc["status"] == "ready":
                        if st.button(
                            label,
                            use_container_width=True,
                            key=f"select_{doc['id']}"
                        ):
                            st.session_state.current_doc = doc
                            st.session_state.session_id = None
                            st.session_state.messages = []
                            st.rerun()
                    else:
                        st.text(label)

                with col2:
                    if st.button("🗑️", key=f"delete_{doc['id']}",
                                 help="Delete document"):
                        status_code = api_delete(doc["id"])
                        if status_code == 200:
                            if (st.session_state.current_doc and
                                    st.session_state.current_doc["id"] == doc["id"]):
                                st.session_state.current_doc = None
                                st.session_state.messages = []
                            st.rerun()
                        else:
                            st.error("Delete failed")
        else:
            st.info("No documents yet. Upload one above.")

        st.divider()
        st.subheader("Demo")
        st.markdown("Upload the NASA handbook PDF to try a demo.")
        st.divider()

        if st.button("Logout", use_container_width=True):
            st.session_state.token = None
            st.session_state.user = None
            st.session_state.current_doc = None
            st.session_state.messages = []
            st.rerun()

    if not st.session_state.current_doc:
        st.title("📄 Document Assistant")
        st.info(
            "Select a document from the sidebar to start chatting, "
            "or upload a new one."
        )

        docs, status = api_get("/documents/")
        if status == 200:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Documents", len(docs))
            with col2:
                ready = sum(1 for d in docs if d["status"] == "ready")
                st.metric("Ready", ready)
            with col3:
                processing = sum(
                    1 for d in docs if d["status"] == "processing"
                )
                st.metric("Processing", processing)
        return

    doc = st.session_state.current_doc
    st.title(f"📄 {doc['original_filename']}")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Chunks", doc.get("total_chunks", 0))
    with col2:
        st.metric("Pages", doc.get("total_pages", 0))
    with col3:
        st.metric("Status", doc["status"].upper())

    if doc.get("summary"):
        with st.expander("Document Summary", expanded=False):
            st.markdown(doc["summary"])

    st.divider()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
            if message["role"] == "assistant":
                col1, col2 = st.columns([1, 4])
                with col1:
                    st.markdown(
                        confidence_badge(message.get("confidence", "MEDIUM"))
                    )
                with col2:
                    sources = message.get("sources", [])
                    if sources:
                        if isinstance(sources[0], dict) and "page" in sources[0]:
                            pages = [f"Page {s['page']}" for s in sources]
                            st.markdown(" · ".join(pages))
                        elif isinstance(sources[0], dict) and "url" in sources[0]:
                            for s in sources[:2]:
                                st.markdown(
                                    f"[{s.get('title','Source')}]({s.get('url','')})"
                                )

    question = st.chat_input("Ask anything about this document...")

    if question:
        st.session_state.messages.append({
            "role": "user",
            "content": question
        })
        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            with st.spinner("Searching..."):
                data, status = api_post(
                    "/chat/ask",
                    {
                        "question": question,
                        "document_id": doc["id"],
                        "session_id": st.session_state.session_id
                    },
                    auth=True
                )

            if status == 200:
                st.session_state.session_id = data["session_id"]
                st.write(data["answer"])

                col1, col2 = st.columns([1, 4])
                with col1:
                    st.markdown(
                        confidence_badge(data.get("confidence", "MEDIUM"))
                    )
                with col2:
                    sources = data.get("sources", [])
                    if sources:
                        if isinstance(sources[0], dict) and "page" in sources[0]:
                            pages = [f"Page {s['page']}" for s in sources]
                            st.markdown(" · ".join(pages))
                        elif isinstance(sources[0], dict) and "url" in sources[0]:
                            for s in sources[:2]:
                                st.markdown(
                                    f"[{s.get('title','Source')}]({s.get('url','')})"
                                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": data["answer"],
                    "confidence": data.get("confidence", "MEDIUM"),
                    "sources": data.get("sources", [])
                })
            else:
                st.error(data.get("detail", "Something went wrong"))


if not st.session_state.token:
    show_login_page()
else:
    show_main_app()