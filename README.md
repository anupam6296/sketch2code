# Sketch2Code 🎨⚡

**Sketch2Code** is a local, privacy-first web application that converts hand-drawn UI sketches (uploaded images or drawn on an in-browser canvas) into clean, responsive front-end code (HTML/CSS or Tailwind CSS) using local Vision-Language Models (VLMs) served via **Ollama**.

---

## 🚀 Key Features

- **100% Local Inference**: Operates entirely locally using Ollama VLM models — no cloud APIs, token costs, or privacy leaks.
- **Hardware-Constrained Efficiency**: Engineered specifically for **16GB System RAM / 8GB VRAM** setups:
  - Single-worker queue lock (`asyncio.Lock`) prevents parallel requests from overflowing GPU memory.
  - Conservative context window (`num_ctx: 2048`).
  - Image downscaling and adaptive sharpening before VLM ingestion to optimize token footprint.
- **Dual Sketch Input**:
  - **File Upload**: Drop PNG, JPG, or WEBP UI sketches.
  - **In-Browser HTML5 Canvas**: Draw UI components directly using pencil, box, eraser, brush size slider, color picker, and clear/undo tools.
- **Two-Stage Generation Pipeline**:
  1. **Stage 1 (Vision Extraction)**: VLM extracts structured JSON UI component tree (layout, navigation, cards, form inputs, labels, styles).
  2. **Stage 2 (Code Generation)**: Codegen engine converts structured JSON into semantic HTML5 + Vanilla CSS or Tailwind CSS.
- **Auto JSON & HTML Repair**: Robust repair layer using `json-repair` and `beautifulsoup4` to seamlessly handle VLM JSON formatting quirks and repair unclosed HTML tags.
- **Interactive Studio Workspace**: Side-by-side view with sketch preview, JSON component tree inspector, live iframe preview, code viewer, and chat refinement loop ("*Make the button purple gradient*", "*Add mobile layout*").
- **Session History & File Export**: SQLite-backed session storage with one-click `.html` code export.

---

## 💻 Hardware Constraints & Model Selection Guide

Sketch2Code is tuned to run comfortably within **8GB VRAM / 16GB RAM** budget with headroom for your OS, browser, and app server.

| Model | Size | VRAM at Q4 | Layout Comprehension | Recommended Use |
| :--- | :--- | :--- | :--- | :--- |
| **`llava-phi3`** *(Default)* | **3.8B** | **~4–5 GB** | **Good balance of speed & accuracy** | **Recommended starting choice** |
| `moondream` | 1.8B | ~2–3 GB | Ultra-fast, lightweight layout extraction | Low VRAM or CPU-only setups |
| `minicpm-v` | 8B | ~6–7 GB | Strongest sketch & UI component understanding | Best quality (tight fit on 8GB VRAM) |
| `bakllava` | 7B | ~5–6 GB | Strong vision alternative | Swappable fallback |

> **Model Swapping**: Change models anytime via the UI dropdown or by setting `OLLAMA_VLM_MODEL` in your `.env` file.

---

## 🛠️ Quickstart Setup Instructions

### Step 1: Install Ollama & Pull a Vision Model
Download and install Ollama from [ollama.com](https://ollama.com). Then start the Ollama service and pull your preferred vision model:

```bash
# Start Ollama service (if not already running)
ollama serve

# Pull default recommended VLM model (llava-phi3)
ollama pull llava-phi3
```

### Step 2: Install Python Dependencies
Ensure Python 3.10+ is installed:

```bash
# Create and activate a virtual environment (optional)
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Copy `.env.example` to `.env` (already configured with default settings):

```bash
cp .env.example .env
```

Default configuration in `.env`:
```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_VLM_MODEL=llava-phi3
OLLAMA_CODEGEN_MODEL=llava-phi3
OLLAMA_NUM_CTX=2048
MAX_IMAGE_DIM=1024
DATABASE_PATH=sketch2code.db
STORAGE_DIR=storage
```

### Step 4: Run Application Server
Launch the FastAPI app server with Uvicorn:

```bash
uvicorn app.main:app --reload --port 8000
```

Open your browser and navigate to: **`http://localhost:8000`**

---

## 🧪 Running Automated Tests

Run the test suite using `pytest`:

```bash
pytest
```

Tests cover:
- JSON repair logic & malformed VLM output recovery (`tests/test_json_repair.py`).
- HTML cleanup, BeautifulSoup tag repair, and fallback codegen (`tests/test_codegen.py`).
- Image downscaling, RGB conversion, CLAHE contrast enhancement, and edge sharpening (`tests/test_image_utils.py`).

---

## 🏗️ Architecture & Directory Layout

```
sketch2code/
├── app/
│   ├── __init__.py
│   ├── config.py          # Pydantic configuration & env parser
│   ├── image_utils.py     # Pillow & OpenCV sketch preprocessing (resize, CLAHE, sharpen)
│   ├── prompts.py         # Structured extraction & codegen prompts
│   ├── ollama_client.py   # Async Ollama client with asyncio.Lock VRAM protection
│   ├── codegen.py         # json-repair & BeautifulSoup HTML formatter
│   ├── database.py        # SQLite persistence helper
│   └── main.py            # FastAPI REST endpoints
├── templates/
│   └── index.html         # Unified tabbed UI template
├── static/
│   ├── css/styles.css     # Modern dark mode & glassmorphism CSS
│   ├── js/canvas.js       # HTML5 Canvas drawing module
│   └── js/app.js          # Main app & API interaction controller
├── tests/                 # Pytest automated test suite
├── requirements.txt
├── .env.example
└── README.md
```

---

## 📄 License
MIT License. Built for local AI experimentation and privacy-first UI prototyping.
