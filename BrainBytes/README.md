# 🧠 BrainBytes — AI-Powered Student Mistake Analysis Agent

> **"Don't just know the answer. Understand your mistake."**

BrainBytes is a Python + Streamlit educational AI application powered by Google Gemini (`google-genai`). Instead of only giving students the final answer, BrainBytes examines their actual step-by-step work, pinpoints the **first incorrect step**, identifies the **underlying misconception**, explains the concept in simple language with analogies, and generates **3 personalized practice questions** (Easy → Medium → Hard) to confirm understanding.

---

## 1. The Problem It Solves

Most learning tools show students the *correct answer* without explaining *why their own answer was wrong*. Students end up memorizing solutions and repeating the same mistakes on exams.

**BrainBytes fixes this** by acting like a patient tutor:
1. Reads the student's actual question and attempted working (typed, photo JPG/PNG, or PDF).
2. Pinpoints the **first incorrect step** without inventing steps the student didn't write.
3. Distinguishes between calculation slips, missed steps, and conceptual misunderstandings.
4. Accepts valid alternative solution methods and equivalent formats (e.g., `1/2` vs `0.5`).
5. Explains the idea simply with real-world analogies and a mini example.
6. Generates 3 targeted practice questions and checks if the original misconception is resolved.

---

## 2. Features

- **Home** — Clean dark-navy welcome dashboard with feature overview and step-by-step flow.
- **Analyse My Mistake** — Subject selection, typed question/working, JPG/PNG image upload (Gemini Vision), PDF upload (PyPDF text extraction + direct Gemini input for scanned/handwritten PDFs), and structured 11-part analysis.
- **Explain Even Simpler** — One-click follow-up explanation using everyday language, analogies, common traps, and a memory tip.
- **Practice Zone** — 3 personalized questions progressing **Easy → Medium → Hard**. Answers stay hidden until you attempt them, with optional hints and misconception-resolution checking.
- **My Learning** — Real session-based dashboard (no fake numbers!) tracking questions analysed, outcomes, recurring misconceptions, practice accuracy trend, and past session history.
- **About BrainBytes** — Explains the educational mission, responsible AI rules, tech stack, and in-memory privacy design.

---

## 3. Technologies Used

- **Python 3.10+** — Primary programming language
- **Streamlit** — Interactive frontend and dashboard
- **Google GenAI SDK (`google-genai`)** — Official Gemini API client
- **python-dotenv** — Secure `.env` environment variable loading
- **PyPDF** — Extracting text from text-based PDFs
- **Pillow (PIL)** — Validating and optimizing uploaded JPG/PNG images
- **Altair & Pandas** — Dark-themed progress visualizations
- **pytest** — Automated unit tests

*(No React, no Node.js, no unnecessary paid services.)*

---

## 4. Project Folder Structure

```text
BrainBytes/
│
├── app.py                     # Main Streamlit app, styling, navigation & page flows
├── requirements.txt           # Python dependencies
├── README.md                  # Full setup, usage, testing & deployment guide
├── .env.example               # Template for GEMINI_API_KEY and GEMINI_MODEL
├── .gitignore                 # Excludes .env, .venv/, __pycache__/, temp files
│
├── core/                      # AI brain & educational engines
│   ├── __init__.py
│   ├── ai_engine.py           # Reusable Gemini API client (google-genai SDK)
│   ├── mistake_detector.py    # Analyses student work & validates 11-part output
│   ├── explanation.py         # Generates simpler analogy-based explanations
│   └── practice_generator.py  # Generates & evaluates 3 targeted practice questions
│
├── components/                # Reusable Streamlit UI modules
│   ├── __init__.py
│   ├── upload.py              # Question/working inputs + JPG/PNG/PDF uploads
│   ├── analysis_display.py    # Renders structured mistake diagnosis cards
│   └── dashboard.py           # Session progress KPIs, charts & history
│
├── utils/                     # Pure Python helpers (easy to test)
│   ├── __init__.py
│   ├── file_processor.py      # In-memory Pillow image & PyPDF processing
│   └── validators.py          # Input, file, API key & JSON response validators
│
├── prompts/
│   └── system_prompt.py       # All Gemini tutor instructions & JSON prompts
│
├── data/
│   └── README.md              # Notes on session state & future DB upgrades
│
└── tests/
    ├── __init__.py
    └── test_brainbytes.py     # pytest suite (includes 2x + 5 = 15 sample case)
```

---

## 5. Installation & Setup

### Step 1: Open the project folder in your terminal

```bash
cd BrainBytes
```

### Step 2: Create and activate a virtual environment

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Step 3: Install Python dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure your Gemini API key

1. Visit [Google AI Studio](https://aistudio.google.com/apikey) and create a free-tier Gemini API key.
2. Copy `.env.example` to `.env`:

   **macOS / Linux:**
   ```bash
   cp .env.example .env
   ```

   **Windows (PowerShell):**
   ```powershell
   Copy-Item .env.example .env
   ```

3. Open `.env` in a text editor and paste your key:

   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```

> **Security:** Never commit `.env` to GitHub or share your API key publicly. `.gitignore` already protects `.env` for you.

---

## 6. Run the Application

```bash
streamlit run app.py
```

Your browser will open automatically (usually at `http://localhost:8501`).

> If `GEMINI_API_KEY` is not set yet, BrainBytes still opens cleanly and displays setup instructions instead of crashing.

---

## 7. Run Tests

```bash
pytest -v
```

This tests:
- Input validation and empty answer submissions
- File type, emptiness, and 5 MB size limit validation
- Image and corrupt PDF error handling
- API key validation
- JSON extraction (including markdown code fences)
- Mistake analysis output structure, including the required sample case:
  - **Question:** `Solve 2x + 5 = 15.`
  - **Working:** `2x + 5 = 15`, `2x = 10`, `x = 10`
  - **Expected focus:** First incorrect step (`x = 10`), correct answer (`x = 5`), inverse operations concept
- Explanation and practice question sorting/evaluation parsing

*(Note: Unit tests verify validation and parsing logic offline using sample JSON payloads — they do not consume your Gemini API quota.)*

---

## 8. Troubleshooting Common Errors

| Issue | Likely Cause | Fix |
|---|---|---|
| `API Key Missing` banner | `.env` file missing or `GEMINI_API_KEY` blank | Copy `.env.example` to `.env`, add your key, and restart `streamlit run app.py`. |
| `API_KEY_INVALID` / 401 error | Typo, extra quotes, or revoked key | Double-check the key in `.env` with no extra spaces or quotes. |
| `Model ... could not be used` (404) | Invalid or deprecated model name | Set `GEMINI_MODEL=gemini-2.5-flash` in `.env` and restart. |
| `429 / RESOURCE_EXHAUSTED` | Free-tier rate limit reached | Wait 15–60 seconds and try again. |
| `ModuleNotFoundError: No module named 'google.genai'` | Dependencies not installed in active venv | Activate `.venv` and run `pip install -r requirements.txt`. |
| `File is too large` | Upload exceeds 5 MB | Resize/compress the image or split the PDF before uploading. |
| `PDF is password-protected` | Encrypted PDF | Unlock or export an unprotected copy before uploading. |

---

## 9. Upload the Project to GitHub

Make sure `.env` is **not** staged (it is ignored by `.gitignore`):

```bash
git init
git add .
git status   # Confirm .env is NOT listed!
git commit -m "Initial commit: BrainBytes AI Student Mistake Analysis Agent"
git branch -M main
git remote add origin https://github.com/<your-username>/BrainBytes.git
git push -u origin main
```

---

## 10. Deploy Using Streamlit Community Cloud

1. Push your `BrainBytes` repository to GitHub (confirm `.env` is NOT in the repo).
2. Sign in to [share.streamlit.io](https://share.streamlit.io/) with your GitHub account.
3. Click **New app**, choose your `BrainBytes` repository, branch `main`, and main file path `app.py`.
4. Open **Advanced settings → Secrets** and add:

   ```toml
   GEMINI_API_KEY = "your_actual_gemini_api_key_here"
   GEMINI_MODEL = "gemini-2.5-flash"
   ```

5. Click **Deploy**! BrainBytes automatically checks Streamlit Cloud secrets when `.env` is absent.

---

## 11. Privacy Note

By default, BrainBytes uses **Streamlit session state** (`st.session_state`) and processes uploaded images and PDFs **strictly in memory**. No student documents are permanently saved to disk.
