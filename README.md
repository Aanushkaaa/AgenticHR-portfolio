Here is the updated `README.md` with the **Author Name** and a **Live Demo Link** section.

Copy and paste this into your repository.

```markdown
# 🕵️‍♀️ AgenticHR: AI-Powered Resume Shortlister

**AgenticHR** is an intelligent recruitment assistant that uses **Agentic AI workflows** to automate the resume screening process.

Unlike simple keyword matchers, this application uses **LangGraph** to orchestrate a multi-step reasoning process: extracting structured data, analyzing skills against a Job Description, and providing a justified "Shortlist/Reject" decision with visual analytics.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B)
![LangGraph](https://img.shields.io/badge/LangGraph-Agentic_Workflow-orange)
![Groq](https://img.shields.io/badge/Groq-Llama_3-purple)
![Plotly](https://img.shields.io/badge/Plotly-Data_Viz-green)

---

## 🔗 Try it Out
### [🚀 Click Here to Launch the Live App](https://agentichr-portfolio-2d7mcfknrx9jjdl6mkx33g.streamlit.app/)

---

## 🚀 Key Features

* **📄 Intelligent PDF Parsing:** Converts unstructured PDF text into structured JSON (Skills, Experience, Education) using Pydantic schemas.
* **🧠 Logic-Based Grading:** Evaluates candidates based on semantic meaning and context, not just keyword matching.
* **☁️ Google Drive Integration:** Fetches resumes directly from secure Google Drive folders using Service Account authentication.
* **📂 Batch Processing:** Handles bulk uploads (Manual or Drive) efficiently with resilient error handling.
* **📊 Analytics Dashboard:** Visualizes the talent pool with **Plotly** (Score Distribution, Recommendation Split, Experience Correlation).
* **📥 Exportable Reports:** Generates detailed CSV reports for HR teams.

---

## 🛠️ Tech Stack

* **Orchestration:** [LangGraph](https://langchain-ai.github.io/langgraph/) (Stateful multi-agent workflows)
* **LLM Inference:** [Groq API](https://groq.com/) (Llama 3.3 70B Versatile) for ultra-fast, low-latency processing.
* **Frontend:** [Streamlit](https://streamlit.io/)
* **Data Validation:** [Pydantic](https://docs.pydantic.dev/)
* **PDF Processing:** `pypdf` (Robust PDF extraction)
* **Cloud Storage:** Google Drive API (Service Account Authentication)

---

## 🧠 The Agent Workflow

This application implements a **Stateful Graph Architecture**:

1.  **Ingestion Node:** Reads raw bytes from PDF files (handles local streams or Drive downloads).
2.  **Extraction Agent:** Uses strict JSON mode to normalize candidate data into a `ResumeStructure` schema.
3.  **Grading Agent:** Compares the normalized profile against the Job Description constraints to populate an `Evaluation` schema.
4.  **Visualization Layer:** Aggregates results into interactive dashboards.

---

## 📦 Installation & Setup

### 1. Clone the Repository
```bash
git clone 
cd AgenticHR

```

### 2. Install Dependencies

```bash
pip install -r requirements.txt

```

### 3. Configure Secrets

The app requires a **Groq API Key** and **Google Cloud Credentials**.
Create a file at `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "gsk_..."

[google]
type = "service_account"
project_id = "your-project-id"
private_key_id = "..."
# Note: Use triple quotes for multi-line private keys
private_key = """-----BEGIN PRIVATE KEY-----
...YOUR_LONG_KEY_HERE...
-----END PRIVATE KEY-----"""
client_email = "your-bot@your-project.iam.gserviceaccount.com"
client_id = "..."
auth_uri = "[https://accounts.google.com/o/oauth2/auth](https://accounts.google.com/o/oauth2/auth)"
token_uri = "[https://oauth2.googleapis.com/token](https://oauth2.googleapis.com/token)"
auth_provider_x509_cert_url = "[https://www.googleapis.com/oauth2/v1/certs](https://www.googleapis.com/oauth2/v1/certs)"
client_x509_cert_url = "..."

```

### 4. Run Locally

```bash
streamlit run app.py

```

---

## ☁️ How to Use (Google Drive Mode)

To analyze resumes stored in Google Drive, the app uses a **Service Account** (a "Robot" user).

1. Open the app and switch to the **Google Drive** tab.
2. Copy the **Service Account Email** displayed in the sidebar (e.g., `resume-bot@project.iam.gserviceaccount.com`).
3. Go to your Google Drive folder.
4. **Share** the folder with that email address (Viewer or Editor access).
5. Paste the **Folder Link** into the app and click **Fetch**.

---

## 📈 Dashboard Insights

The **Visual Insights** tab provides key metrics:

* **Score Distribution:** Histogram showing the quality spread of the candidate pool.
* **Recommendation Breakdown:** Pie chart of "Shortlist", "Maybe", and "Reject".
* **Experience vs. Score:** Scatter plot to identify high-potential candidates who might have less experience but high skill matches.

---

## 👤 Author

**Anushka Pathak** *(www.linkedin.com/in/anushka-pathak-ap)*

```

```
