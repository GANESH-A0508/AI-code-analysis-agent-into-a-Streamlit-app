import os
import git
import json
import streamlit as st
import google.generativeai as genai

# =============== CONFIGURATION ==================
LOCAL_CLONE_PATH = "./cloned_repo"
# =================================================

# Gemini configuration
def setup_gemini(api_key):
    genai.configure(api_key=api_key)

def clone_repo(repo_url, username, app_password):
    """Clone Bitbucket repo"""
    if os.path.exists(LOCAL_CLONE_PATH):
        return "Repo already cloned. Delete folder if you want fresh clone."

    repo_auth_url = repo_url.replace(
        "https://", f"https://{username}:{app_password}@"
    )
    git.Repo.clone_from(repo_auth_url, LOCAL_CLONE_PATH)
    return "Repo cloned successfully."

def extract_code_files():
    """Collect Java/YAML/Properties files"""
    code_files = []
    for root, _, files in os.walk(LOCAL_CLONE_PATH):
        for file in files:
            if file.endswith((".java", ".yml", ".xml", ".properties")):
                code_files.append(os.path.join(root, file))
    return code_files

def analyze_with_gemini(file_path, model_name="gemini-1.5-flash"):
    """Analyze code file with Gemini"""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        code = f.read()

    prompt = f"""
    You are an expert Java/Spring Boot architect. Analyze the following code and explain:

    - High-level purpose of this file
    - Code patterns (Controller, Service, Repository, Config, DTO, etc.)
    - Functional behaviour and logic
    - Endpoints (input/output details)
    - Entities and database tables involved
    - Dependencies on other microservices
    - Architectural role

    Return your answer in structured JSON.

    Code:
    {code}
    """

    model = genai.GenerativeModel(model_name)
    response = model.generate_content(prompt)
    return response.text

def generate_system_report():
    files = extract_code_files()
    report = {}

    for file in files:
        try:
            analysis = analyze_with_gemini(file)
            report[file] = analysis
        except Exception as e:
            report[file] = f"Error analyzing {file}: {e}"
    return report

# ================= STREAMLIT UI ==================
st.set_page_config(page_title="AI Code Analysis Agent", layout="wide")

st.title("🤖 AI Agent for Spring Boot Microservices")
st.write("Analyze Bitbucket-hosted microservices with Gemini AI")

with st.sidebar:
    st.header("🔑 Configuration")
    gemini_api = st.text_input("Gemini API Key", type="password")
    repo_url = st.text_input("Bitbucket Repo URL")
    username = st.text_input("Bitbucket Username")
    app_password = st.text_input("Bitbucket App Password", type="password")
    model_choice = st.selectbox("Gemini Model", ["gemini-1.5-flash", "gemini-1.5-pro"])

if gemini_api and repo_url and username and app_password:
    setup_gemini(gemini_api)

    if st.button("🚀 Clone & Analyze Repo"):
        with st.spinner("Cloning repository..."):
            status = clone_repo(repo_url, username, app_password)
            st.success(status)

        with st.spinner("Analyzing code with Gemini AI..."):
            report = generate_system_report()
            st.session_state["report"] = report
            st.success("Analysis completed!")

if "report" in st.session_state:
    st.subheader("📊 Analysis Results")

    for file, analysis in st.session_state["report"].items():
        with st.expander(f"📂 {file}"):
            st.json(analysis)

    # Download button
    st.download_button(
        label="📥 Download Report as JSON",
        data=json.dumps(st.session_state["report"], indent=4),
        file_name="microservice_analysis.json",
        mime="application/json"
    )
