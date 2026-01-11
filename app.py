import streamlit as st
import pandas as pd
import plotly.express as px
import io
import json
import re
from typing import List, Optional
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langgraph.graph import StateGraph, END
import pypdf

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Agentic HR Shortlister", page_icon="🕵️‍♀️", layout="wide")

# --- 1. SECRETS & AUTH SETUP ---
try:
    if "GROQ_API_KEY" in st.secrets:
        api_key = st.secrets["GROQ_API_KEY"]
    else:
        st.error("❌ Missing GROQ_API_KEY in secrets.")
        st.stop()
except FileNotFoundError:
    st.error("❌ Secrets file not found. App cannot run.")
    st.stop()

# Helper to extract the Service Account Email for display
def get_service_email():
    try:
        # Check for new "clean" format
        if "google" in st.secrets and "client_email" in st.secrets["google"]:
            return st.secrets["google"]["client_email"]
        # Check for old "json string" format
        if "google" in st.secrets and "service_account_json" in st.secrets["google"]:
            d = json.loads(st.secrets["google"]["service_account_json"])
            return d.get("client_email")
    except:
        return None
    return None

sa_email = get_service_email()

# --- SIDEBAR ---
with st.sidebar:
    st.header("🤖 Configuration")
    st.success("System Status: Online ✅")
    
    model_choice = st.selectbox(
        "Select Model", 
        ["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
        index=0
    )
    
    st.divider()
    st.markdown("### ☁️ Google Drive Guide")
    if sa_email:
        st.info("To use Drive, you must share your folder with this 'Robot' email:")
        st.code(sa_email, language="text")
    else:
        st.warning("Service Account email not found in secrets.")

# --- 2. DATA SCHEMAS ---
class ResumeStructure(BaseModel):
    name: str = Field(description="Candidate's full name")
    email: Optional[str] = Field(description="Email address")
    years_of_experience: float = Field(description="Total years of professional experience")
    skills: List[str] = Field(description="List of technical and soft skills")
    summary: str = Field(description="Brief professional summary")

class Evaluation(BaseModel):
    score: int = Field(description="0-100 Score based on JD alignment")
    match_reasoning: str = Field(description="Detailed reasoning for the score")
    matching_skills: List[str] = Field(description="Skills from JD found in resume")
    missing_critical_skills: List[str] = Field(description="Critical skills from JD missing in resume")
    recommendation: str = Field(description="Shortlist, Maybe, or Reject")

class AgentState(BaseModel):
    resume_text: str
    job_description: str
    filename: str
    structured_data: Optional[ResumeStructure] = None
    evaluation: Optional[Evaluation] = None

# --- 3. HELPER FUNCTIONS ---

def get_drive_service():
    if "google" not in st.secrets:
        return None
    try:
        # Support for both dictionary (clean) and string (old) formats
        if "service_account_json" in st.secrets["google"]:
            creds_dict = json.loads(st.secrets["google"]["service_account_json"])
        else:
            creds_dict = dict(st.secrets["google"])

        scopes = ['https://www.googleapis.com/auth/drive.readonly']
        creds = service_account.Credentials.from_service_account_info(creds_dict, scopes=scopes)
        return build('drive', 'v3', credentials=creds)
    except Exception as e:
        st.error(f"❌ Auth Error: {e}")
        return None

def extract_folder_id(link):
    match = re.search(r'folders/([a-zA-Z0-9_-]+)', link)
    return match.group(1) if match else None

def download_from_drive(folder_link):
    service = get_drive_service()
    if not service: return []
    
    folder_id = extract_folder_id(folder_link)
    if not folder_id:
        st.error("❌ Invalid Link. Please use a standard folder link.")
        return []
        
    try:
        results = service.files().list(
            q=f"'{folder_id}' in parents and mimeType='application/pdf' and trashed=false",
            fields="files(id, name)"
        ).execute()
    except Exception as e:
        st.error("❌ Permission Denied. Did you share the folder with the email in the sidebar?")
        return []
    
    files = results.get('files', [])
    downloaded = []
    
    if not files:
        st.warning("Folder found, but no PDFs were visible. (Check permissions or empty folder)")
        return []

    status_msg = st.empty()
    for f in files:
        status_msg.text(f"Downloading {f['name']}...")
        request = service.files().get_media(fileId=f['id'])
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        fh.seek(0)
        downloaded.append((f['name'], fh))
        
    status_msg.empty()
    return downloaded

def read_pdf(file_stream):
    try:
        pdf_reader = pypdf.PdfReader(file_stream)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() or ""
        return text
    except:
        return ""

# --- 4. AGENT NODES ---

def get_llm():
    return ChatGroq(model=model_choice, api_key=api_key, temperature=0)

def extract_node(state: AgentState):
    if not state.resume_text.strip():
        return {"structured_data": ResumeStructure(name="Read Failed", years_of_experience=0, skills=[], summary="Error", email=None)}
    
    llm = get_llm()
    parser = PydanticOutputParser(pydantic_object=ResumeStructure)
    prompt = ChatPromptTemplate.from_template("Extract data:\n{resume_text}\n{format_instructions}")
    chain = prompt | llm | parser
    try:
        res = chain.invoke({"resume_text": state.resume_text, "format_instructions": parser.get_format_instructions()})
        return {"structured_data": res}
    except:
        return {"structured_data": ResumeStructure(name="Unknown", years_of_experience=0, skills=[], summary="Error", email=None)}

def grade_node(state: AgentState):
    if state.structured_data.name == "Read Failed":
        return {"evaluation": Evaluation(score=0, match_reasoning="Failed", matching_skills=[], missing_critical_skills=[], recommendation="Reject")}
        
    llm = get_llm()
    parser = PydanticOutputParser(pydantic_object=Evaluation)
    prompt = ChatPromptTemplate.from_template("Evaluate vs JD:\nJD: {jd}\nCandidate: {profile}\n{format_instructions}")
    chain = prompt | llm | parser
    try:
        res = chain.invoke({"jd": state.job_description, "profile": state.structured_data.model_dump_json(), "format_instructions": parser.get_format_instructions()})
        return {"evaluation": res}
    except:
        return {"evaluation": Evaluation(score=0, match_reasoning="Error", matching_skills=[], missing_critical_skills=[], recommendation="Reject")}

def build_agent():
    workflow = StateGraph(AgentState)
    workflow.add_node("extractor", extract_node)
    workflow.add_node("grader", grade_node)
    workflow.set_entry_point("extractor")
    workflow.add_edge("extractor", "grader")
    workflow.add_edge("grader", END)
    return workflow.compile()

# --- 5. UI LAYOUT ---
st.title("🕵️‍♀️ Agentic HR Shortlister")
st.markdown("Paste a Job Description and import resumes (Upload or Drive).")

col_jd, col_files = st.columns([1, 1])

with col_jd:
    st.subheader("1. Job Description")
    jd_text = st.text_area("Paste JD here...", height=200, placeholder="Required: Python, AWS, 3+ years experience...")

with col_files:
    st.subheader("2. Resumes")
    tab_manual, tab_drive = st.tabs(["📂 Upload", "☁️ Google Drive"])
    files_to_process = [] 

    with tab_manual:
        uploaded_files = st.file_uploader("Select PDFs", type=["pdf"], accept_multiple_files=True)
        if uploaded_files: files_to_process = [(f.name, f) for f in uploaded_files]

    with tab_drive:
        st.info(f"**Step 1:** Copy this email: `{sa_email}`")
        st.info("**Step 2:** Share your Google Drive folder with it.")
        drive_link = st.text_input("**Step 3:** Paste Folder Link")
        if st.button("Fetch"):
            with st.spinner("Connecting..."):
                drive_files = download_from_drive(drive_link)
                if drive_files:
                    st.session_state['drive_files'] = drive_files 
                    st.success(f"Fetched {len(drive_files)} files!")
        if 'drive_files' in st.session_state:
            files_to_process = st.session_state['drive_files']
            st.info(f"Using {len(files_to_process)} cached files.")

if st.button("🚀 Run Analysis", type="primary") and files_to_process and jd_text:
    results = []
    agent = build_agent()
    bar = st.progress(0)
    
    for i, (fname, fstream) in enumerate(files_to_process):
        text = read_pdf(fstream)
        if len(text) > 50:
            state = AgentState(resume_text=text, job_description=jd_text, filename=fname)
            final = agent.invoke(state)
            if final['structured_data'].name != "Unknown":
                results.append({
                    "Name": final['structured_data'].name,
                    "Score": final['evaluation'].score,
                    "Recommendation": final['evaluation'].recommendation,
                    "Skills": ", ".join(final['evaluation'].matching_skills),
                    "Missing": ", ".join(final['evaluation'].missing_critical_skills),
                    "Reasoning": final['evaluation'].match_reasoning,
                    "Years_of_Experience": final['structured_data'].years_of_experience
                })
        bar.progress((i+1)/len(files_to_process))
        
    if results:
        df = pd.DataFrame(results).sort_values(by="Score", ascending=False)
        
        # --- Create Tabs for Data vs Charts ---
        tab1, tab2 = st.tabs(["📋 Detailed List", "📊 Visual Insights"])
        
        # TAB 1: The Table & Download
        with tab1:
            st.dataframe(
                df.style.map(lambda x: 'background-color: #d4edda' if x == 'Shortlist' else ('background-color: #f8d7da' if x == 'Reject' else ''), subset=['Recommendation']),
                use_container_width=True, 
                hide_index=True
            )
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download CSV", data=csv, file_name="report.csv", mime="text/csv")

        # TAB 2: The Graphs (Visual Dashboard)
        with tab2:
            st.subheader("Talent Pool Analytics")
            col1, col2 = st.columns(2)
            
            with col1:
                # 1. Score Distribution (Histogram)
                fig_hist = px.histogram(
                    df, 
                    x="Score", 
                    nbins=10, 
                    title="Score Distribution", 
                    color="Recommendation",
                    color_discrete_map={'Shortlist':'#2ecc71', 'Maybe':'#f1c40f', 'Reject':'#e74c3c'}
                )
                st.plotly_chart(fig_hist, use_container_width=True)
                
            with col2:
                # 2. Recommendation Split (Pie Chart)
                fig_pie = px.pie(
                    df, 
                    names='Recommendation', 
                    title="Recommendation Breakdown",
                    color='Recommendation',
                    color_discrete_map={'Shortlist':'#2ecc71', 'Maybe':'#f1c40f', 'Reject':'#e74c3c'}
                )
                st.plotly_chart(fig_pie, use_container_width=True)

            # 3. Experience vs Score (Scatter Plot)
            fig_scatter = px.scatter(
                df, 
                x="Years_of_Experience", 
                y="Score", 
                color="Recommendation",
                hover_data=["Name"],
                title="Experience vs. Score Correlation"
            )
            st.plotly_chart(fig_scatter, use_container_width=True)
