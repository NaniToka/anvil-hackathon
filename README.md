# Ascent Autonomous Customer Success Pipeline

A full-stack autonomous pipeline that triages support tickets, researches root causes using Gemini AI, and generates fix-it scripts.

## 🚀 Getting Started

### 1. Environment Setup
Create a `.env` file in the root directory (use `.env.example` as a template) and add your API keys:
```env
GOOGLE_API_KEY=your_gemini_key
SERPER_API_KEY=your_serper_dev_key
OMIUM_API_KEY=your_omium_key
```

### 2. Install Dependencies
```bash
# Install Python dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Install Frontend dependencies
cd frontend
npm install
cd ..
```

### 3. Running the Application
You need to run both the backend and the frontend simultaneously.

**Terminal 1: Start the Backend (API)**
```bash
.venv/bin/python api.py
```
*The API will run on http://localhost:8000*

**Terminal 2: Start the Frontend (React)**
```bash
cd frontend
npm run dev
```
*The UI will run on http://localhost:5173*

## 🛠 Features
- **Autonomous Agents**: Powered by CrewAI and Google Gemini.
- **Real-time UI**: Modern React dashboard with glassmorphism design.
- **Full Observability**: Instrumented with Omium for agent tracing and debugging.
- **Dynamic Input**: Paste any ticket into the UI to trigger the pipeline.
