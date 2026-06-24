# Private Company Intelligence Tracker

A system that ingests documents from multiple sources (HTML, PDF, images), extracts financially-relevant facts about Anthropic, and outputs a structured financial profile (JSON + Excel).

---

## 📁 Project Structure

```
private_company_tracker/
├── data/                          # Store source files (HTML, PDF, PNG, JPG, etc.)
├── output/                        # Auto-generated output files
│   ├── anthropic_profile.json
│   └── anthropic_profile.xlsx
├── src/
│   ├── parser.py                  # Document parser (HTML / PDF / Image OCR)
│   ├── extractor.py               # Regex-based financial data extraction
│   ├── llm_enhancer.py            # Optional LLM enhancement module
│   ├── storage.py                 # SQLite storage, deduplication & merge logic
│   └── export.py                  # Main entry point, generate JSON & Excel
├── facts.db                       # Auto-generated SQLite database
├── requirements.txt               # Python dependencies list
├── README.md                      # Project documentation
└── DESIGN.md                      # System design document
```

---

## 🚀 Setup

### 1. Enter project directory
```bash
cd private_company_tracker
```

### 2. Create and activate virtual environment (Recommended)
```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
# venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Prepare source files
Place all HTML, PDF and image files into the `data/` folder.

---

## 🏃 Running the System

Run the main script directly:
```bash
python src/export.py
```

### Execution Workflow
| Step | Module | Description |
|------|--------|-------------|
| 1 | `parser.py` | Read all files under `data/`, parse HTML, PDF and images via OCR |
| 2 | `extractor.py` | Extract financial figures with billion/million units using regex |
| 3 | `extractor.py` | Classify data into different metrics (revenue, valuation, burn, token, funding, etc.) |
| 4 | `llm_enhancer.py` | Optional LLM refinement (disabled by default) |
| 5 | `storage.py` | Deduplicate and merge records with identical `metric + as_of + value` |
| 6 | `export.py` | Export final results to JSON and Excel in `output/` |

---

## 📤 Output

| File | Description |
|------|-------------|
| `output/anthropic_profile.json` | Structured JSON file containing all extracted facts |
| `output/anthropic_profile.xlsx` | Multi-sheet Excel workbook |

### Excel Sheet Structure
| Sheet Name | Content |
|------------|---------|
| All Facts | Full dataset including source, confidence and time information |
| Revenue | Filtered revenue data |
| Valuation | Filtered valuation data |
| Burn | Filtered cash burn & spending data |
| Token | Filtered token & computing resource data |
| Funding | Filtered funding & investment data |

---

> **Note**: LLM enhancement is optional. The system works perfectly with regex-only extraction by default.

---

## 📋 Requirements
- Python 3.9 or higher
- Refer to `requirements.txt` for full dependency list

---

## 🧪 Tested On
- macOS (Apple Silicon)
- Python 3.9 / 3.10 / 3.11

---

## 📝 Notes

### Confidence Scoring Rules
The confidence level is determined by source credibility:

| Source Type | Confidence Level |
|-------------|------------------|
| WSJ, Bloomberg, Reuters | `high` |
| The Information, TechCrunch | `medium` |
| PDFs, images, unknown sources | `low` |

### LLM Module Status
- LLM enhancement module is included but **disabled by default**
- The pipeline falls back to regex extraction automatically if LLM API is unavailable
- System will always generate valid output without relying on external API

---

## 🏁 Quick Start (One Command)
```bash
pip install -r requirements.txt && python src/export.py
```
This command will parse all documents in `data/`, extract facts, and generate output files inside the `output/` folder.
```