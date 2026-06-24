# Private_Company_Intelligence_Tracker.md
```markdown
# Design Document: Private Company Intelligence Tracker

## 1. Data Model
### Why SQLite?
| Reason | Explanation |
|--------|-------------|
| Zero configuration | No separate database server needed — runs entirely from a single file |
| Portable | The entire database is contained in `facts.db`, easy to share and backup |
| Sufficient for prototype | Handles hundreds of facts easily; no need for a heavy database |
| Queryable | Investors can run SQL queries directly for ad-hoc analysis |
| Built into Python | No extra installation required (`sqlite3` is in the standard library) |

### Schema Design
```sql
CREATE TABLE facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metric TEXT,           -- revenue / valuation / burn / token / funding / other
    value TEXT,            -- "$2.0B annualized"
    numeric_value REAL,    -- 2.0 (for sorting, filtering, charting)
    unit TEXT,             -- billion / million / trillion
    as_of TEXT,            -- "Q1 2026", "FY2025", "2025"
    reported_date TEXT,    -- when the information became public
    source TEXT,           -- file name(s) where this fact appears
    quote TEXT,            -- original snippet with context (up to 300 chars)
    confidence TEXT,       -- high / medium / low
    corroborating TEXT,    -- other sources confirming the same fact
    contradictions TEXT,   -- conflicting data points (if any)
    company TEXT           -- Anthropic / OpenAI
);
```

### Versioning and Temporal Handling
- `as_of`: The time period the data point refers to (e.g., "Q1 2026", "FY2025")
- `reported_date`: When the information was published (e.g., "2026-06-01")

This dual-timestamp design enables tracking how forward-looking projections evolve over time. Multiple snapshots of the same metric can coexist with different `as_of` values.

### Deduplication Strategy
When a fact with the same `(metric, as_of, numeric_value)` appears from multiple sources:
1. First occurrence: Inserted as a new row
2. Subsequent occurrences: Update the existing row's `source` and `corroborating` fields, preserving all provenance
3. Confidence upgrade: If a new source has higher confidence, the overall confidence is upgraded

### Why This Works for Investors
| Investor Need | How the Design Addresses It |
|--------------|-----------------------------|
| "Show me all revenue facts for Q1 2026" | `SELECT * FROM facts WHERE metric='revenue' AND as_of='Q1 2026'` |
| "Which sources support this?" | Check `source` and `corroborating` fields |
| "Is this fact reliable?" | Check `confidence` field |
| "How did projections change over time?" | Compare records with different `as_of` and `reported_date` |

## 2. Architecture
### Layer Overview
```
┌─────────────────────────────────────────────────────────────────────────┐
│                         DATA ACQUISITION                              │
│                         parser.py                                     │
│  HTML (BeautifulSoup)  →  PDF (pdfplumber)  →  Images (Tesseract OCR) │
│                                                                       │
│  Output: Plain text content with source filename                      │
└─────────────────────────────────────────────────────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                           EXTRACTION                                  │
│                         extractor.py                                  │
│                                                                       │
│  1. Regex: $X billion/million/trillion                               │
│  2. Time extraction: Q1 2026, FY2025, in 2025, etc.                  │
│  3. Metric classification: revenue / valuation / burn / token / funding│
│  4. Confidence: heuristic based on source reliability                │
│  5. Company filter: Anthropic vs OpenAI                              │
│                                                                       │
│  Output: List of structured fact dictionaries                        │
└─────────────────────────────────────────────────────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          ENHANCEMENT (Optional)                       │
│                         llm_enhancer.py                               │
│                                                                       │
│  Calls GPT-4.1 API to refine:                                        │
│  - Metric classification                                             │
│  - Value parsing                                                     │
│  - Time extraction                                                   │
│  - Confidence scoring                                                │
│                                                                       │
│  Note: Disabled by default; falls back gracefully if API unavailable │
└─────────────────────────────────────────────────────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       STORAGE & EXPORT                                │
│                    storage.py + export.py                             │
│                                                                       │
│  storage.py:                                                         │
│  - SQLite insertion with deduplication                               │
│  - Confidence merging (highest wins)                                │
│                                                                       │
│  export.py:                                                          │
│  - JSON export (anthropic_profile.json)                              │
│  - Excel export (anthropic_profile.xlsx) with per-metric sheets      │
└─────────────────────────────────────────────────────────────────────────┘
```

### Key Design Principles
| Principle | Implementation |
|-----------|----------------|
| Single command | `python src/export.py` runs the entire pipeline |
| Loose coupling | Each layer can be swapped independently |
| Graceful degradation | LLM failure → regex-only still works |
| Idempotent | Running multiple times merges rather than duplicates |
| Traceable | Every fact has source citation and quote |

### Component Interaction Diagram
```
User runs: python src/export.py
                    │
                    ▼
            ┌───────────────┐
            │   export.py   │
            │    (main)     │
            └───────┬───────┘
                    │
    ┌───────────────┼───────────────┐
    │               │               │
    ▼               ▼               ▼
┌─────────┐   ┌──────────┐   ┌──────────┐
│ parser  │──▶│extractor │──▶│ storage  │
│  .py    │   │  .py     │   │  .py     │
└─────────┘   └────┬─────┘   └────┬─────┘
                   │              │
                   ▼              ▼
            ┌───────────┐  ┌──────────┐
            │  llm_     │  │  facts   │
            │ enhancer  │  │  .db     │
            │  .py      │  └──────────┘
            └───────────┘
                   │
                   ▼
            ┌───────────┐
            │  export   │
            │  JSON +   │
            │  Excel    │
            └───────────┘
```

## 3. LLM Usage
### Approach
A hybrid approach: regex for initial extraction, with optional LLM enhancement.

### Initial Plan
| Task | Method | Rationale |
|------|--------|-----------|
| Find numbers | Regex `(\$?[\d,]+\s*(billion|million))` | Fast, deterministic, free |
| Extract time | Regex patterns (Q1 2026, FY2025, etc.) | Reliable for common formats |
| Classify metric | Keyword matching | Good for clear patterns (revenue, valuation) |
| Refine ambiguous cases | LLM (GPT-4.1) | Handles edge cases and ambiguous contexts |

### Models Considered
| Model | Status | Reason |
|-------|--------|--------|
| GPT-4.1 | Attempted | HKBU GenAI Platform model; API returned 404 |
| GPT-4.1 mini | Alternative | Lighter, cheaper; not used due to API issue |

### Cost Considerations
| Scenario | Estimated Cost | Notes |
|----------|----------------|-------|
| Regex only | $0 | No API calls |
| LLM on 20 facts (~500 tokens each) | ~$0.02-0.05 | GPT-4.1 pricing |
| LLM on all 158 facts | ~$0.20-0.40 | Would only do this in production with batching |

### Why the LLM Module Is Disabled by Default
1. API availability: The provided endpoint returned a web page, not a valid API response
2. Cost control: Avoids unexpected API charges during testing
3. Graceful fallback: The system works without it, so the pipeline is never blocked

### If LLM Were Available
#### Usage Scenarios
- Ambiguous contexts: "The company raised $30B" → funding, not revenue
- Time extraction: "by the end of the year" → interpret as "FY2026" based on context
- Confidence calibration: Upgrade confidence when multiple facts corroborate each other

#### Trade-offs
| Aspect | Regex | LLM |
|--------|-------|-----|
| Speed | Fast (seconds) | Slow (seconds per call) |
| Cost | Free | ~$0.001-0.01 per call |
| Accuracy | 70-80% on clean text | 90%+ on ambiguous text |
| Determinism | Fully deterministic | Probabilistic |
| Edge cases | Misses unusual formats | Handles well |

## 4. New Data Ingestion
### Handling New Documents
When a new document is added to `data/`, simply rerun the command:
```bash
python src/export.py
```

### Step-by-Step Process
```
1. Parse new document
          │
          ▼
2. Extract facts (regex)
          │
          ▼
3. For each fact, check SQLite:
   │
   ├─ Already exists (same metric + as_of + numeric_value)?
   │  │
   │  └─ YES → Update source and corroborating fields
   │           → Upgrade confidence if new source is more reliable
   │
   └─ No match → Insert as new row
          │
          ▼
4. Regenerate JSON and Excel
```

### Deduplication Logic
```python
# Check if fact already exists
c.execute('''
    SELECT id, source, corroborating, confidence
    FROM facts
    WHERE metric = ? AND as_of = ? AND numeric_value = ?
''', (fact['metric'], fact['as_of'], fact['numeric_value']))

if existing:
    # Merge: update source, corroborating, and confidence
    update existing row with new sources
else:
    # Insert new row
    insert fact
```

### Handling Material Changes
| Change Type | How It's Handled |
|-------------|------------------|
| New source for existing fact | `source` and `corroborating` fields update |
| New fact | Inserted as new row |
| Contradicting fact | Added as separate row; `contradictions` field can be populated |
| Updated fact (revision) | Different `as_of` or `reported_date` → separate row |

### Scale Considerations
| Scenario | Approach |
|----------|----------|
| Single company | Current pipeline works as-is |
| Multiple companies | Add company column; already present in schema |
| 50+ companies | Batch processing with company-specific data folders |

## 5. Generalization
### Applying to Another Company (e.g., OpenAI)
#### Minimal Changes Required
| What to Change | Where | Why |
|----------------|-------|-----|
| Output filename | `export.py` | Change "anthropic" to "openai" |
| Company filter logic | `extractor.py` | Adjust `is_likely_anthropic` function |
| (Optional) Keywords | `extractor.py` | If company uses different terminology |

#### Unchanged Components
- The regex extraction patterns
- The confidence scoring heuristics
- The SQLite schema
- The Excel export logic

#### Operation Example
1. Copy the project
2. Replace `data/` with OpenAI documents
3. Rename `is_likely_anthropic` to `is_likely_openai`
4. Run command: `python src/export.py` → generates `openai_profile.json` and `openai_profile.xlsx`

### Scaling to 50+ Companies
| Component | Current | Scalable Design |
|-----------|---------|-----------------|
| Data folder | `data/` | `data/{company}/` for each company |
| Database | One `facts.db` | One database with company column and index |
| Processing | Sequential | Parallel processing per company |
| Output | Per company | `output/{company}_profile.json` |
| Caching | None | Cache parsed text to avoid re-parsing |

#### Unchanged Components
- All extraction logic
- All confidence rules
- All storage and export logic

## 6. Limitations & Next Steps
### Current Limitations
| Limitation | Impact | Priority |
|------------|--------|----------|
| OCR is brittle | Tesseract produces garbled text for complex images; misses tables | High |
| Regex misses some formats | Facts without "billion" or "million" may be missed | High |
| Confidence is heuristic-only | Based solely on source, not semantic consistency | Medium |
| No HTML table parsing | Tables become plain text, losing structure | Medium |
| No web crawling | Only supports local files, not online sources | Low |
| Single-threaded | Slow for large document sets | Low |
| `as_of` sometimes null | Time extraction fails for unusual date formats | Medium |

### Specific Known Issues in Current Output
| Issue | Example | Cause |
|-------|---------|-------|
| Head count as money | $1900.0 billion (ID 236) | Regex matched "1,900" + "billion" from "1,900 employees" |
| GPUs as money | $333333.0 billion (ID 43) | Regex matched "333,333" + "billion" from "333,333 GPUs" |
| Year as money | $2024.0 million (ID 206) | Regex matched "2024" + "million" from "in 2024" |

### Next Steps
| Priority | Improvement | Approach |
|----------|-------------|----------|
| 1 | Better OCR | Replace Tesseract with multimodal LLM (GPT-4V) for images |
| 2 | Table parsing | Use `pandas.read_html()` for HTML; camelot or tabula for PDF tables |
| 3 | Filter head count/employee data | Add regex for employees, head count, people in context |
| 4 | Better time extraction | Use `dateparser` library with context-aware fallback |
| 5 | Filter years as amounts | Add condition: if 1900 < value < 2100 and unit is "million", skip |
| 6 | Confidence calibration | Combine source reliability + corroboration count + context |
| 7 | Parameterize company name | Make company a command-line argument: `python src/export.py --company openai` |
| 8 | Production scaling | PostgreSQL, batch processing, task queue |
| 9 | Web crawling | Add HTTP fetching for online sources |
| 10 | Semantic validation | Check if facts are internally consistent (e.g., revenue growth vs YoY % matches) |

### Production-Ready Changes
For a production system, implement the following:
1. Replace SQLite with PostgreSQL: Better concurrency and indexing
2. Add web crawling: Scrape news sites and regulatory filings
3. Use a better NER model: Train a small financial NER model for number + metric extraction
4. Add CI/CD: Automated testing on new documents
5. Add monitoring: Track extraction accuracy and confidence over time

## Appendix: Confidence Rules
### Heuristic Logic
```python
def get_confidence(source, quote=""):
    # Top-tier financial media
    if 'WSJ' in source or 'Bloomberg' in source or 'Reuters' in source:
        return 'high'

    # Reputable tech media
    if 'The Information' in source or 'TechCrunch' in source or 'FT' in source:
        return 'medium'

    # Images, screenshots, social media
    if 'image' in source.lower() or 'screenshot' in source.lower() or 'png' in source.lower():
        return 'low'

    # Default fallback
    if quote and re.search(r'\$[\d,]+\.?[\d]*\s*(billion|million)', quote):
        return 'medium'

    return 'low'
```

### Confidence Upgrade on Merge
- Two medium sources → upgraded to high
- Multiple low sources → stay low (but corroboration is noted)

## Conclusion
This design balances simplicity (works out of the box) with extensibility (each component can be swapped independently). The system successfully extracts financial facts from messy, multi-format documents and presents them in a structure that investors can immediately use.
```

---
