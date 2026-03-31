# SCAPE — Semantic Confidence-Aware Paper Evaluator
### Full Implementation Plan

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Technology Stack](#3-technology-stack)
4. [Prerequisites](#4-prerequisites)
5. [Phase 1 — Environment Setup](#5-phase-1--environment-setup)
6. [Phase 2 — Project Structure](#6-phase-2--project-structure)
7. [Phase 3 — Module Implementation](#7-phase-3--module-implementation)
8. [Phase 4 — Flask Backend](#8-phase-4--flask-backend)
9. [Phase 5 — Frontend Pages](#9-phase-5--frontend-pages)
10. [Phase 6 — API Integration](#10-phase-6--api-integration)
11. [Phase 7 — Testing Plan](#11-phase-7--testing-plan)
12. [Phase 8 — Day-by-Day Schedule](#12-phase-8--day-by-day-schedule)
13. [Phase 9 — Demo Script](#13-phase-9--demo-script)
14. [Novelty Summary](#14-novelty-summary)
15. [References](#15-references)

---

## 1. Project Overview

SCAPE is an end-to-end automated handwritten exam evaluation system that combines a Vision Language Model (VLM) and a Large Language Model (LLM) in a dual-pipeline architecture. The system evaluates student handwritten answer scripts through eight sequential modules — from image quality verification to personalised cognitive gap analysis — without requiring any GPU infrastructure.

### Problem Statement

Manual exam correction is:
- Time consuming for teachers
- Inconsistent between evaluators
- Keyword dependent (unfair to students)
- Unable to evaluate diagrams
- Incapable of providing meaningful feedback

### Key Novelties

| # | Novelty | What it Solves |
|---|---|---|
| 1 | Confidence-based iterative self-correction | VLM hallucination problem |
| 2 | LLM-based automatic rubric decomposition | Vague rubric problem |
| 3 | Semantic context evaluation | Keyword matching problem |
| 4 | Diagram evaluation via VLM description | Ignored diagrams problem |
| 5 | Three-level explainable AI feedback | Black-box grading problem |
| 6 | Bloom's Taxonomy cognitive gap analysis | No feedback problem |

---

## 2. System Architecture

```
TEACHER PORTAL                    STUDENT PORTAL
──────────────                    ──────────────
Question + Answer Key       →     Handwritten Answer Image
Marks per step              →     Student Name + Roll No

                        ↓
            ┌───────────────────────┐
            │  M1: Image Quality    │  OpenCV + Pillow
            │  Check                │  Blur / Brightness / Contrast
            └──────────┬────────────┘
                       │ Pass
                       ↓
            ┌───────────────────────┐
            │  M2: VLM Extraction   │  LLaVA 1.6
            │  (LLaVA 1.6)          │  HuggingFace Inference API
            └──────────┬────────────┘
                       │ Text + Confidence Score C
                       ↓
            ┌───────────────────────┐
            │  M3: Confidence       │  3-Tier Routing
            │  Router               │  ≥85 / 60-84 / <60
            └──────────┬────────────┘
                       │ Verified Text
                       ↓
            ┌───────────────────────┐
            │  M4: Rubric           │  Llama 3.1 8B
            │  Decomposer           │  Groq API
            └──────────┬────────────┘
                       │ Sub-criteria JSON
                       ↓
            ┌───────────────────────┐
            │  M5: Semantic         │  Llama 3.1 8B
            │  Evaluator            │  Context-based marking
            └──────────┬────────────┘
                       │ Marks per sub-criterion
                       ↓
            ┌───────────────────────┐
            │  M6: XAI Generator    │  Llama 3.1 8B
            │  (Explainable AI)     │  3-level justification
            └──────────┬────────────┘
                       │ Natural language reasons
                       ↓
            ┌───────────────────────┐
            │  M7: Cognitive Gap    │  Llama 3.1 8B
            │  Analyzer             │  Bloom's Taxonomy mapping
            └──────────┬────────────┘
                       │ Gap profile + Recommendations
                       ↓
            ┌───────────────────────┐
            │  M8: Results +        │  Chart.js + FPDF2
            │  PDF Report           │  Dashboard + Download
            └───────────────────────┘
```

---

## 3. Technology Stack

| Layer | Technology | Version | Cost |
|---|---|---|---|
| Language | Python | 3.13+ | Free |
| Web Framework | Flask | Latest | Free |
| VLM Model | LLaVA 1.6 | 1.6 | Free |
| VLM Host | HuggingFace Inference API | — | Free |
| LLM Model | Llama 3.1 8B | 8B | Free |
| LLM Host | Groq API | — | Free |
| Image Processing | OpenCV | 4.8 | Free |
| Image Processing | Pillow | 10.0 | Free |
| PDF Generation | FPDF2 | Latest | Free |
| Charts | Chart.js | Latest | Free |
| Frontend | HTML + CSS + JS | — | Free |
| Environment | Python venv | — | Free |

**Total infrastructure cost: $0**

---

## 4. Prerequisites

### Software Required
```
Python 3.13+         → Already installed ✅
VS Code              → code.visualstudio.com
Chrome Browser       → For testing frontend
Git (optional)       → For version control
```

### API Keys Required (Both Free)

**Key 1 — HuggingFace (for LLaVA 1.6)**
```
1. Go to huggingface.co
2. Click Sign Up → Create free account
3. Go to Settings → Access Tokens
4. Click New Token → Name it "scape"
5. Copy the token → save it safely
```

**Key 2 — Groq (for Llama 3.1)**
```
1. Go to console.groq.com
2. Click Sign Up → Create free account
3. Go to API Keys → Create New Key
4. Name it "scape" → Copy the key
5. Save it safely
```

### Verify Python Version
```bash
python --version
# Should show: Python 3.13.x
```

---

## 5. Phase 1 — Environment Setup

### Step 1: Create Project Folder
```bash
# Create and navigate to project folder
mkdir scape
cd scape

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate

# You should see (venv) in terminal now
```

### Step 2: Install All Libraries
```bash
pip install flask
pip install flask-cors
pip install pillow
pip install opencv-python
pip install groq
pip install requests
pip install fpdf2
pip install python-dotenv
```

### Step 3: Create .env File
```bash
# Create .env file in root folder
# Add your API keys:

HUGGINGFACE_API_KEY=your_huggingface_key_here
GROQ_API_KEY=your_groq_key_here
```

### Step 4: Create requirements.txt
```bash
pip freeze > requirements.txt
```

---

## 6. Phase 2 — Project Structure

```
scape/
│
├── app.py                          # Main Flask application
├── .env                            # API keys (never share this)
├── requirements.txt                # All Python dependencies
├── README.md                       # This file
│
├── modules/                        # Core AI pipeline modules
│   ├── __init__.py                 # Makes modules a package
│   ├── m1_quality_check.py         # Image quality verification
│   ├── m2_vlm_extractor.py         # LLaVA handwriting extraction
│   ├── m3_confidence_router.py     # Confidence-based routing
│   ├── m4_rubric_decomposer.py     # LLM rubric decomposition
│   ├── m5_semantic_evaluator.py    # Semantic grading engine
│   ├── m6_xai_generator.py         # Explainable AI layer
│   ├── m7_cognitive_gap.py         # Bloom's taxonomy analysis
│   └── m8_pdf_generator.py         # PDF report generation
│
├── templates/                      # HTML templates
│   ├── index.html                  # Home page
│   ├── teacher.html                # Teacher portal
│   ├── student.html                # Student portal
│   ├── verify.html                 # Verification screen
│   └── results.html                # Results dashboard
│
├── static/                         # Static assets
│   ├── css/
│   │   └── style.css               # Main stylesheet
│   └── js/
│       └── script.js               # Frontend JavaScript
│
├── uploads/                        # Student uploaded images (auto-created)
├── rubrics/                        # Teacher rubric JSONs (auto-created)
└── reports/                        # Generated PDF reports (auto-created)
```

---

## 7. Phase 3 — Module Implementation

---

### M1 — Image Quality Check
**File:** `modules/m1_quality_check.py`

**Purpose:** Verify the uploaded image is clear enough for VLM extraction before sending it to LLaVA.

**Logic:**
```
Input  → Image file path
Process→ Run 3 quality checks using OpenCV

Check 1: Blur Detection
  → Apply Laplacian filter to grayscale image
  → Calculate variance of result
  → Threshold τb = 100
  → If variance < 100 → BLURRY → reject

Check 2: Brightness Check
  → Calculate mean pixel intensity μ
  → If μ < 40  → TOO DARK  → reject
  → If μ > 220 → TOO BRIGHT → reject

Check 3: Contrast Check
  → Calculate standard deviation σ
  → If σ < 30 → LOW CONTRAST → reject

Output → {"status": "pass"} or
         {"status": "fail", "reason": "blurry/dark/low_contrast"}
```

---

### M2 — VLM Extraction (LLaVA 1.6)
**File:** `modules/m2_vlm_extractor.py`

**Purpose:** Extract handwritten text, describe diagrams, and estimate confidence using LLaVA 1.6.

**Logic:**
```
Input  → Image file path
Process→
  1. Convert image to base64
  2. Send to HuggingFace Inference API
  3. Use structured prompt (see below)
  4. Parse JSON response

Prompt:
  "You are a handwritten exam extraction assistant.
   Read the attached answer sheet carefully.
   1. Transcribe all handwritten text exactly as written
   2. Describe any diagrams in natural language
   3. Mark uncertain words as [UNCERTAIN: best_guess]
   4. Rate your overall confidence from 0 to 100

   Return JSON:
   {
     extracted_text: string,
     diagram_description: string,
     confidence_score: number (0-100),
     uncertain_words: array of strings
   }"

Output → JSON with all 4 fields
```

**Confidence Formula:**
```
C = (1/N) × Σ p(tᵢ | t<ᵢ, v)

Where:
N = total generated tokens
p(tᵢ | t<ᵢ, v) = token probability given
                  previous tokens and image v
```

---

### M3 — Confidence Router
**File:** `modules/m3_confidence_router.py`

**Purpose:** Route the extraction result based on confidence score C.

**Routing Logic:**
```
IF C >= 85:
  → Status: "auto_proceed"
  → Pass extracted text directly to M4
  → No human intervention needed

IF 60 <= C < 85:
  → Status: "self_correct"
  → Find uncertain word locations using OpenCV
  → Crop each uncertain region from original image
  → Add 10px padding around crop
  → Upscale crop by 3x using bicubic interpolation
  → Send upscaled crop to LLaVA with focused prompt:
    "Read only this specific word. What does it say?"
  → Replace [UNCERTAIN] markers with corrections
  → Recalculate confidence score
  → If new C >= 85 → proceed to M4
  → If new C still < 85 → request re-upload

IF C < 60:
  → Status: "reupload"
  → Return error: "Image quality insufficient
    for reliable extraction. Please re-upload
    a clearer photograph."

Route(C) = {
  Proceed      : C ≥ 85
  Self-correct : 60 ≤ C < 85
  Re-upload    : C < 60
}
```

---

### M4 — Rubric Decomposer
**File:** `modules/m4_rubric_decomposer.py`

**Purpose:** Transform teacher's vague marking scheme into precise, independently assessable sub-criteria.

**Logic:**
```
Input  → question text, answer key, total marks
Process→ Send to Groq (Llama 3.1 8B)

Prompt:
  "You are an expert examiner.
   Question: {question}
   Answer Key: {answer_key}
   Total Marks: {total_marks}

   Decompose this into measurable sub-criteria.
   For each sub-criterion:
   - Write a clear, specific criterion description
   - Assign marks proportional to cognitive demand
   - Tag the Bloom's Taxonomy level:
     (Remember / Understand / Apply /
      Analyse / Evaluate / Create)

   Return JSON array:
   [{
     step_no: number,
     criterion: string,
     marks: number,
     blooms_level: string
   }]"

Output → Array of sub-criteria JSON objects
```

**Example:**
```
Teacher input:
  "Explain photosynthesis (6 marks)"

LLM output:
  [
    {"step_no": 1, "criterion": "Define photosynthesis
     as food-making process in plants",
     "marks": 1, "blooms_level": "Remember"},

    {"step_no": 2, "criterion": "Identify raw materials:
     CO2, water, sunlight",
     "marks": 2, "blooms_level": "Remember"},

    {"step_no": 3, "criterion": "Explain glucose
     production and oxygen release",
     "marks": 2, "blooms_level": "Understand"},

    {"step_no": 4, "criterion": "State location of
     process (chloroplast)",
     "marks": 1, "blooms_level": "Remember"}
  ]
```

---

### M5 — Semantic Evaluator
**File:** `modules/m5_semantic_evaluator.py`

**Purpose:** Evaluate student answer against each sub-criterion based on conceptual meaning, not keyword matching.

**Logic:**
```
Input  → verified_text, diagram_description,
         decomposed_rubric (array from M4)
Process→ For EACH sub-criterion independently:
          → Send to Groq (Llama 3.1 8B)
          → Get marks awarded + one-line reason
         Compile all results into final JSON

Prompt per sub-criterion:
  "Evaluate whether the student has demonstrated
   understanding of the following concept:
   Criterion: {criterion}
   Maximum marks: {marks}

   Student answer: {extracted_text}
   Diagram content: {diagram_description}

   Rules:
   - Evaluate MEANING, not keywords
   - Do not penalise different vocabulary
   - Do not penalise informal phrasing
   - Award partial marks for partial understanding
   - If diagram description matches criterion, award marks

   Return JSON:
   {
     marks_awarded: number,
     reason: string (one sentence)
   }"

Output → {
  sub_criteria_results: [
    {
      step_no: number,
      criterion: string,
      marks_awarded: number,
      max_marks: number,
      reason: string
    }
  ],
  diagram_marks: number,
  total_marks: number,
  max_total: number,
  percentage: number,
  grade: string
}
```

---

### M6 — XAI Generator
**File:** `modules/m6_xai_generator.py`

**Purpose:** Generate natural language justifications at three levels of granularity for every mark decision.

**Three Levels:**
```
Level 1 — Sub-criterion level:
  → One sentence per sub-criterion
  → Already generated in M5 reason field
  → "Student mentioned CO2 but omitted
     water as a raw material"

Level 2 — Step level:
  → Send step results to Llama
  → Generate paragraph per step
  → What student understood vs missed

  Prompt:
  "Summarise student performance on this
   step: {step_results}
   Write 2-3 sentences covering:
   - What the student understood correctly
   - What the student missed or got wrong
   - Specific concept gap identified"

Level 3 — Answer level:
  → Send all results to Llama
  → Generate overall assessment paragraph
  → Key strengths + primary gaps

  Prompt:
  "Generate an overall assessment based on
   these results: {all_results}
   Include: overall conceptual coverage,
   key strengths, primary knowledge gaps,
   and one sentence of encouragement."

Output → {
  criterion_explanations: array,
  step_summaries: array,
  answer_summary: string
}
```

---

### M7 — Cognitive Gap Analyzer
**File:** `modules/m7_cognitive_gap.py`

**Purpose:** Map student performance to Bloom's Taxonomy levels, classify the cognitive gap, and generate personalised study recommendations.

**Bloom's Taxonomy Levels:**
```
Level 1 → Remember   (recall facts)
Level 2 → Understand (explain concepts)
Level 3 → Apply      (use in new situation)
Level 4 → Analyse    (break down components)
Level 5 → Evaluate   (judge and critique)
Level 6 → Create     (produce new ideas)
```

**Gap Categories:**
```
Knowledge gap    → Student fails at Level 1
                   (cannot recall basic facts)

Comprehension gap→ Student passes Level 1
                   but fails Level 2
                   (recalls but cannot explain)

Application gap  → Student passes Level 2
                   but fails Level 3
                   (understands but cannot apply)
```

**Logic:**
```
Input  → all evaluation results,
         blooms levels per sub-criterion
Process→ Send to Groq (Llama 3.1 8B)

Prompt:
  "Analyse this student's performance:
   Results: {evaluation_results}
   Target Bloom's levels: {blooms_levels}

   Identify:
   1. Highest Bloom's level student achieved
   2. Gap type (knowledge/comprehension/application)
   3. Specific weak areas (list)
   4. Specific strong areas (list)
   5. Three targeted study recommendations

   Return JSON:
   {
     highest_blooms_achieved: string,
     gap_type: string,
     weak_areas: array,
     strong_areas: array,
     recommendations: array of 3 strings
   }"

Output → Full cognitive gap profile JSON
```

---

### M8 — PDF Report Generator
**File:** `modules/m8_pdf_generator.py`

**Purpose:** Generate a downloadable PDF marksheet containing all evaluation results, explanations, and recommendations.

**PDF Structure:**
```
Page 1 — Header and Score Summary
  → SCAPE logo + Report title
  → Student name, roll number, date
  → Subject and question number
  → Total score: XX/YY
  → Grade: A/B/C/D/F
  → Percentage: XX%

Page 2 — Score Breakdown Table
  → Step | Max Marks | Awarded | Status
  → One row per sub-criterion
  → Total row at bottom

Page 3 — Detailed Feedback
  → Per-step XAI explanations
  → What was correct (green)
  → What was missing (red)
  → Extracted text shown

Page 4 — Cognitive Analysis
  → Bloom's level achieved
  → Strong areas list
  → Weak areas list
  → Three study recommendations
  → Evaluator stamp + timestamp

Technology: FPDF2 Python library
Output: PDF saved to /reports/ folder
```

---

## 8. Phase 4 — Flask Backend

**File:** `app.py`

### Routes

```python
GET  /
     → Render home page (index.html)

GET  /teacher
     → Render teacher portal (teacher.html)

POST /teacher/submit
     → Accept: question, answer_key, marks
     → Save rubric as JSON in /rubrics/
     → Generate unique rubric_id
     → Return: {"rubric_id": "XXXX"}

GET  /student
     → Render student portal (student.html)

POST /student/submit
     → Accept: name, roll_no, image, rubric_id
     → Save image to /uploads/
     → Run M1 quality check
     → If fail → return error
     → Run M2 VLM extraction
     → Run M3 confidence routing
     → If reupload → return error
     → If self_correct → run correction
     → Run M4 rubric decomposition
     → Run M5 semantic evaluation
     → Run M6 XAI generation
     → Run M7 cognitive gap analysis
     → Run M8 PDF generation
     → Save all results as JSON
     → Return: {"eval_id": "XXXX"}

GET  /verify/<eval_id>
     → Show verification screen (verify.html)
     → Display flagged uncertain words
     → Show original image alongside

POST /verify/confirm
     → Accept: corrected_text, eval_id
     → Update extracted text
     → Continue pipeline from M4
     → Return: {"eval_id": "XXXX"}

GET  /results/<eval_id>
     → Load results JSON
     → Render results dashboard (results.html)

GET  /download/<eval_id>
     → Return PDF file as download
     → Content-Type: application/pdf
```

---

## 9. Phase 5 — Frontend Pages

---

### Page 1 — Home (index.html)
```
Content:
→ SCAPE name and tagline
→ Brief description of what system does
→ Two large buttons:
   "I am a Teacher" → /teacher
   "I am a Student" → /student
```

---

### Page 2 — Teacher Portal (teacher.html)
```
Form fields:
→ Subject (dropdown: Biology/Physics/History/Other)
→ Question text (textarea)
→ Answer key (textarea)
→ Total marks (number input)
→ Steps section:
   "Add Step" button
   Each step row:
   → Step description (text input)
   → Marks for step (number input)
   → Remove button
→ Submit button

On submit:
→ POST to /teacher/submit
→ Show: "Rubric saved!"
→ Display Rubric ID in large text
→ "Share this ID with your students"
```

---

### Page 3 — Student Portal (student.html)
```
Form fields:
→ Full name (text input)
→ Roll number (text input)
→ Subject (dropdown)
→ Rubric ID (text input — from teacher)
→ Upload answer image (file input)
→ Image preview box (shows selected image)
→ Submit button

Loading states (shown during processing):
→ "Checking image quality..."
→ "Reading your handwriting..."
→ "Evaluating your answer..."
→ "Generating feedback..."
→ "Preparing your report..."

On complete:
→ Redirect to /results/<eval_id>
```

---

### Page 4 — Verify Screen (verify.html)
```
Shown when confidence is 60-84:

Left panel:
→ Original uploaded image

Right panel:
→ Extracted text displayed
→ Uncertain words highlighted in red
→ Click any red word → edit box appears
→ Type correction → press Enter
→ "Confirm and Evaluate" button

Note: "Please check the highlighted words.
       Edit any that were misread."
```

---

### Page 5 — Results Dashboard (results.html)
```
Section 1 — Score Summary
→ Large circular score display
→ XX / YY marks
→ Grade badge (A/B/C/D/F)
→ Percentage bar

Section 2 — Step Breakdown Table
→ Step | Criterion | Max | Awarded | Status
→ Color coded: green (full) / yellow (partial) / red (zero)

Section 3 — Score Chart
→ Chart.js horizontal bar chart
→ One bar per step
→ Green portion = marks awarded
→ Red portion = marks missed

Section 4 — Detailed Feedback
→ Expandable accordion per step
→ Click step → see XAI explanation
→ Shows exactly what was correct/missing

Section 5 — Cognitive Gap Analysis
→ Bloom's Taxonomy level meter
→ Strong areas (green tags)
→ Weak areas (red tags)
→ Three study recommendations (numbered)

Section 6 — Download
→ Large "Download PDF Report" button
→ → GET /download/<eval_id>
```

---

## 10. Phase 6 — API Integration

---

### HuggingFace API (LLaVA 1.6)
```python
# Endpoint
https://api-inference.huggingface.co/models/
llava-hf/llava-1.5-7b-hf

# Headers
{
  "Authorization": "Bearer {HUGGINGFACE_API_KEY}",
  "Content-Type": "application/json"
}

# Request body
{
  "inputs": {
    "image": "base64_encoded_image_string",
    "text": "your prompt here"
  }
}
```

---

### Groq API (Llama 3.1 8B)
```python
# Using official Groq Python library
from groq import Groq

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

response = client.chat.completions.create(
    model="llama-3.1-8b-instant",
    messages=[
        {"role": "user", "content": "your prompt"}
    ],
    temperature=0.1,
    max_tokens=2000
)

result = response.choices[0].message.content
```

---

### Environment Variables
```python
# Load at top of app.py
from dotenv import load_dotenv
import os

load_dotenv()

HF_API_KEY   = os.getenv("HUGGINGFACE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
```

---

## 11. Phase 7 — Testing Plan

### 8 Test Cases

| # | Test Case | Input | Expected Output |
|---|---|---|---|
| 1 | Clear handwriting | High quality image | C ≥ 85, auto proceed, high accuracy |
| 2 | Average handwriting | Moderate quality | C 60-84, self-correction triggered |
| 3 | Poor handwriting | Blurry image | C < 60, re-upload requested |
| 4 | Answer with diagram | Image with drawing | Diagram described + marks awarded |
| 5 | Completely wrong answer | All wrong content | 0 marks, clear feedback |
| 6 | Partially correct answer | Half right content | Partial marks, specific feedback |
| 7 | Biology subject | Biology answer | Correct semantic evaluation |
| 8 | Vague teacher rubric | General marking scheme | LLM decomposes into clear criteria |

### How to Run Tests
```bash
# Start the Flask server
python app.py

# Open browser
http://localhost:5000

# Run each test case manually
# Record: confidence score, marks, feedback quality
# Compare: system marks vs your manual marks
# Calculate: MAE = |system_marks - manual_marks|
```

---

## 12. Phase 8 — Day-by-Day Schedule

---

### Day 1 — Foundation

```
Morning (9am - 12pm):
□ Setup Python virtual environment
□ Install all libraries
□ Get HuggingFace API key
□ Get Groq API key
□ Create .env file with keys
□ Create complete folder structure

Afternoon (1pm - 5pm):
□ Build M1 (quality check) completely
□ Test M1 with 3 sample images
   - one clear, one blurry, one dark
□ Build M2 (LLaVA extraction)
□ Test M2 with one handwritten image
□ Verify JSON output is correct format

Evening (6pm - 9pm):
□ Build basic Flask app.py
□ Build home page (index.html)
□ Build teacher portal (teacher.html)
□ Test rubric saving to JSON file
□ End of Day 1 checkpoint:
   → M1 working ✅
   → M2 working ✅
   → Teacher portal working ✅
```

---

### Day 2 — Core AI Pipeline

```
Morning (9am - 12pm):
□ Build M3 (confidence router)
□ Test all 3 routing paths:
   - Force confidence > 85 → auto proceed
   - Force confidence 60-84 → self correct
   - Force confidence < 60 → re-upload
□ Build M4 (rubric decomposer)
□ Test with Biology question

Afternoon (1pm - 5pm):
□ Build M5 (semantic evaluator)
□ Test with 3 different answers:
   - Perfect answer → full marks
   - Partial answer → partial marks
   - Wrong answer → zero marks
□ Build M6 (XAI generator)
□ Test all 3 explanation levels

Evening (6pm - 9pm):
□ Build student portal (student.html)
□ Build verification screen (verify.html)
□ Connect full pipeline: M1→M2→M3→M4→M5→M6
□ Run one complete end-to-end test
□ End of Day 2 checkpoint:
   → Full pipeline connected ✅
   → Student portal working ✅
   → Semantic evaluation working ✅
```

---

### Day 3 — Polish and Demo

```
Morning (9am - 12pm):
□ Build M7 (cognitive gap analyzer)
□ Build M8 (PDF generator)
□ Build results dashboard (results.html)
□ Add Chart.js score visualization

Afternoon (1pm - 5pm):
□ Run all 8 test cases
□ Fix any bugs found
□ Style all pages with CSS
□ Test PDF download
□ Collect 5 real handwritten sample scripts

Evening (6pm - 9pm):
□ Final end-to-end test with real scripts
□ Record actual accuracy numbers
□ Prepare demo script
□ Practice demo flow (10 minute run)
□ End of Day 3 checkpoint:
   → Complete system working ✅
   → PDF generation working ✅
   → Demo rehearsed ✅
   → Real test results recorded ✅
```

---

## 13. Phase 9 — Demo Script

**Total demo time: 10 minutes**

---

### Opening (1 minute)
```
"Exam correction today is manual, slow,
and inconsistent. Existing automated tools
use keyword matching which is unfair to
students who express correct ideas
differently. SCAPE solves this."
```

---

### Teacher Side Demo (2 minutes)
```
Action: Open teacher portal
→ Enter: "Explain photosynthesis (6 marks)"
→ Enter answer key with 4 steps
→ Set marks per step
→ Click Submit
→ Show Rubric ID generated

Say: "Teacher sets up once.
      Students use the Rubric ID."
```

---

### Student Side Demo (3 minutes)
```
Action: Open student portal
→ Enter student name + roll number
→ Enter Rubric ID from teacher
→ Upload handwritten answer photo
→ Click Submit
→ Show loading states animating
→ Show confidence score appearing

Say: "LLaVA reads the handwriting.
      Confidence score determines
      whether we auto-proceed or
      self-correct uncertain regions."
```

---

### Results Demo (3 minutes)
```
Action: Show results dashboard
→ Point to step-by-step score table
→ Click on XAI explanation for one step

Say: "This is what existing systems
      cannot do. Every mark has a reason."

→ Show cognitive gap section
→ Show Bloom's level achieved
→ Show study recommendations

Say: "The system tells the student
      exactly where understanding
      broke down and what to study."

→ Click Download PDF Report
→ Show downloaded PDF
```

---

### Novelty Pitch (1 minute)
```
Show side-by-side comparison:

Keyword system:
"Student writes: plants use sunlight
 to make energy" → 0 marks
(keyword "photosynthesis" missing)

SCAPE:
"Student writes: plants use sunlight
 to make energy" → Full marks
(correct concept conveyed)

Say: "This is the difference between
      keyword matching and semantic
      understanding. That is our
      core contribution."
```

---

## 14. Novelty Summary

For IEEE paper and demo presentation, these are the five contributions that no prior system has:

### Contribution 1 — Confidence-Based Iterative Self-Correction
```
Prior systems: Accept all VLM outputs blindly
Our system:    VLM rates its own confidence
               Low confidence → targeted re-examination
               of ambiguous regions with upscaled crops
               before evaluation proceeds
```

### Contribution 2 — Automatic Rubric Decomposition
```
Prior systems: Use teacher rubric as-is (vague)
Our system:    LLM converts vague rubric into
               precise measurable sub-criteria
               tagged with Bloom's Taxonomy levels
```

### Contribution 3 — Semantic Context Evaluation
```
Prior systems: Keyword matching or cosine similarity
Our system:    LLM evaluates conceptual meaning
               Awards marks for correct ideas
               expressed through different words
```

### Contribution 4 — Diagram Evaluation via VLM
```
Prior systems: Completely ignore diagrams
Our system:    VLM describes diagram content
               LLM evaluates description against
               diagram-related sub-criteria
```

### Contribution 5 — Three-Level Explainable AI
```
Prior systems: Score only, no explanation
Our system:    Natural language justification at:
               - Sub-criterion level (one sentence)
               - Step level (paragraph)
               - Answer level (overall summary)
               Grounded in rubric criteria,
               not statistical feature attributions
```

### Contribution 6 — Bloom's Taxonomy Cognitive Gap
```
Prior systems: No learning feedback whatsoever
Our system:    Maps performance to Bloom's levels
               Classifies gap type:
               Knowledge / Comprehension / Application
               Generates personalised study recommendations
```

---

## 15. References

```
[1]  R. Singh et al., "Gradescope," ACM Learning @ Scale, 2017.
[2]  M. Li et al., "TrOCR," arXiv:2109.10282, 2021.
[3]  H. Ghavidel et al., "BERT and XLNet for Short Answer Grading," 2021.
[4]  N. Reimers and I. Gurevych, "Sentence-BERT," EMNLP, 2019.
[5]  M. Ribeiro et al., "Why Should I Trust You?", KDD, 2016.
[6]  A. Mizumoto and M. Eguchi, "LLM for Essay Scoring," 2023.
[7]  M. Mohler et al., "Grading Short Answer Questions," ACL, 2011.
[8]  L.W. Anderson and D.R. Krathwohl, "A Taxonomy for Learning," 2001.
[9]  E.H.S. Yue, "Bloom's Taxonomy in AI-Supported Learning," 2024.
[10] J. Devlin et al., "BERT," NAACL, 2019.
[11] H. Liu et al., "LLaVA: Visual Instruction Tuning," NeurIPS, 2023.
[12] H. Liu et al., "Improved Baselines with Visual Instruction Tuning," CVPR, 2024.
[13] H. Touvron et al., "Llama 2," arXiv:2307.09288, 2023.
[14] S. Lundberg and S. Lee, "SHAP," NeurIPS, 2017.
[15] U. Marti and H. Bunke, "The IAM Database," IJDAR, 2002.
[16] Y. Lee et al., "GNHK Dataset," DAS, 2022.
```

---

## Quick Start

```bash
# 1. Clone or create project
mkdir scape && cd scape

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add API keys to .env file
HUGGINGFACE_API_KEY=your_key
GROQ_API_KEY=your_key

# 5. Run the application
python app.py

# 6. Open browser
http://localhost:5000
```

---

*SCAPE — Semantic Confidence-Aware Paper Evaluator*
*Built with LLaVA 1.6 + Llama 3.1 8B — 100% Free Infrastructure*
