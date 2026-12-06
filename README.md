# PlanPal

A prototype that uses local language models to review Swedish university course syllabi for common language and formal errors before they go to formal review.

Built for my bachelor's thesis in Computer Science at Karlstad University (2026): *AI-stöd för kvalitetssäkring av kursplaner inom högre utbildning*.

## What it checks

A Swedish course syllabus at Karlstad University follows a fixed template with sections like *Lärandemål* (learning outcomes) and *Examination*. PlanPal finds those sections and checks each one against Karlstad University's writing rules:

**Lärandemål (learning outcomes)**
- Spelling
- Starts with the required phrase, *"Efter avslutad kurs ska studenten kunna:"* ("After the course, the student should be able to:")
- Goals are numbered, start with a lowercase letter and use the right punctuation
- Uses "ska", not the outdated "skall"
- Each goal starts with an active verb from Bloom's taxonomy. If not, it suggests a better verb and estimates whether the course is at basic or advanced level

**Innehåll (course content)**
- Spelling

**Examination**
- Spelling
- Starts with the required phrase *"Kursen examineras genom"* ("The course is examined through")
- States whether each part is done individually or in a group

**Behörighetskrav (entry requirements)**
- Ends with the required sentence saying equivalent qualifications can also be accepted

**Kurslitteratur (course literature)**
- The section exists (simple rule, no AI)

These aren't all the rules for a course syllabus. They're the errors that came up most often in about 180 review comments from the faculty's education committee, which approves new and revised syllabi.

## Results from the thesis

Three local models were evaluated on 17 course syllabuses with manually inserted errors:

- **Qwen2.5-7B-Instruct**: best overall at finding errors, F1 0.94 on "skall" vs "ska"
- **Llama-3.1-8B-Instruct**: best at the verb check (F1 0.59), F1 1.00 on the Behörighetskrav check
- **EuroLLM-9B-Instruct**: slowest and often ignored the output format

No model could tell whether an examination part was individual or group work.

## Tech

- **Backend:** Python, FastAPI, Hugging Face Transformers, PyTorch, pypdf, regular expressions
- **Frontend:** HTML, CSS, JavaScript, Bootstrap, jQuery

## How to run

Requires Python 3.10+ and a GPU is strongly recommended. The models are 7 to 9 billion parameters. On an RTX 3070 (8 GB VRAM) with 32 GB RAM, one syllabus takes about 5 minutes with Qwen or Llama.

**Backend**

```
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows (source .venv/bin/activate on Mac/Linux)
pip install -r requirements.txt
python -m uvicorn server:app --port 8000
```

The model is downloaded from Hugging Face the first time. Qwen is the default. To use another model, set `PLANPAL_MODEL` before starting:

```
$env:PLANPAL_MODEL = "meta-llama/Llama-3.1-8B-Instruct"     # PowerShell
```

Llama requires accepting Meta's license on Hugging Face and logging in with `huggingface-cli login`.

**Frontend**

```
cd frontend
python -m http.server 5500
```

Then open http://localhost:5500.

## Project structure

```
backend/
  server.py          API: /upload and /analyze
  textExtractor.py   PDF text extraction and section splitting with regex
  aiAnalysis.py      Model loading and generation (one place to switch model)
  preprompt.py       The system prompts, one per check
frontend/
  index.html         Upload, loading and result views
  upload.js          Talks to the backend and builds the result cards
  helpers.js         View switching, cards, PDF viewer
  stylesheet.css
```

## Limitations

- Only handles PDF syllabuses that follow Karlstad University's template.
- Scanned PDFs (images only) are not supported.
- Every check runs on the same GPU one after another, so a full analysis takes minutes.
