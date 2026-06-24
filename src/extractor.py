import re

def get_confidence(source, quote=""):
    """Determine confidence level based on source and content"""
    if 'WSJ' in source or 'Bloomberg' in source or 'Reuters' in source:
        return 'high'
    if 'The Information' in source or 'TechCrunch' in source or 'FT' in source:
        return 'medium'
    if 'image' in source.lower() or 'screenshot' in source.lower() or 'png' in source.lower():
        return 'low'
    if quote and re.search(r'\$[\d,]+\.?[\d]*\s*(billion|million)', quote):
        return 'medium'
    return 'low'

def is_likely_anthropic(quote, source):
    """Check if this fact is related to Anthropic"""
    text = (quote + " " + source).lower()
    if 'openai' in text and 'anthropic' not in text:
        return False
    if 'anthropic' not in text and 'openai' in text:
        return False
    return True

def extract_numbers_with_units(text):
    results = []
    pattern = r'(?:USD\s*)?\$?([\d,]+(?:\.\d+)?)\s*(billion|million|trillion|B|M)'
    matches = re.finditer(pattern, text, re.IGNORECASE)
    for match in matches:
        num_str = match.group(1).replace(',', '')
        if not num_str:
            continue
        value = float(num_str)
        unit = match.group(2).lower()
        if unit in ['b', 'billion']:
            unit = 'billion'
        elif unit in ['m', 'million']:
            unit = 'million'
        
        # Filter out anomalous values
        if unit == 'billion' and value > 1000:
            continue
        if unit == 'trillion' and value > 100:
            continue

        start = max(0, match.start() - 60)
        end = min(len(text), match.end() + 60)
        context = text[start:end].replace('\n', ' ')
        
        if re.search(r'\b(employees?|head count|people|staff|workers?|headcount)\b', context, re.IGNORECASE):
            continue

        if 1900 < value < 2100:
            continue

        results.append({
            "value": value,
            "unit": unit,
            "context": context.strip()
        })
    return results

def extract_time_period(text):
    patterns = [
        r'Q[1-4]\s*20\d{2}',
        r'FY\s*20\d{2}',
        r'as of\s+[A-Za-z]+\s+20\d{2}',
        r'for\s+[A-Za-z]+\s+20\d{2}',
        r'in\s+20\d{2}',
        r'by\s+the\s+end\s+of\s+20\d{2}',
        r'through\s+20\d{2}',
        r'20\d{2}'
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0)
    return "Unknown"

def classify_metric(text):
    text_lower = text.lower()
    keywords = {
        "revenue": ["revenue", "arr", "annualized revenue", "sales", "income"],
        "valuation": ["valuation", "valued at", "worth", "market cap"],
        "burn": ["cash burn", "burn rate", "spend", "expense"],
        "token": ["token", "tokens", "compute", "gpu"],
        "funding": ["raised", "funding", "investment", "round"]
    }
    for metric, kw_list in keywords.items():
        for kw in kw_list:
            if kw in text_lower:
                return metric
    return "other"

def basic_extract(documents):
    all_facts = []
    for doc in documents:
        text = doc["content"]
        source = doc["source"]
        num_results = extract_numbers_with_units(text)
        for item in num_results:
            if not is_likely_anthropic(item["context"], source):
                continue

            if "anthropic" in source.lower() and "openai" not in source.lower():
                company = "Anthropic"
            elif "openai" in source.lower() and "anthropic" not in source.lower():
                company = "OpenAI"
            else:
                company = "Anthropic" if "anthropic" in item["context"].lower() else "OpenAI"

            fact = {
                "source": source,
                "metric": classify_metric(item["context"]),
                "value": f"${item['value']} {item['unit']}",
                "numeric_value": item['value'],
                "unit": item['unit'],
                "as_of": extract_time_period(item["context"]),
                "reported_date": "2026-06-01",
                "quote": item["context"][:300],
                "confidence": get_confidence(source, item["context"]),
                "company": company
            }
            all_facts.append(fact)
    return all_facts