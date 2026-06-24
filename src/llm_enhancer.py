import json
import re
import requests
import os

API_KEY = os.getenv("HKBU_API_KEY", "24bd59ad-1c64-457d-9fef-e7b7e8f5f303")
BASE_URL = "https://genai.hkbu.edu.hk/api/v0/rest"
MODEL_NAME = "gpt-4.1"
API_VERSION = "2024-12-01-preview"

def enhance_with_llm(fact, full_context):
    """
    Enhance a fact using the HKBU GenAI API
    """
    if not API_KEY:
        print("⚠️ API Key not configured. Skipping LLM enhancement.")
        return fact

    prompt = f"""
You are a financial data analyst. Below is a financial data snippet extracted from a news article. Please help me:
1. Determine which metric it belongs to (choose only one: revenue / valuation / burn / token / funding / other)
2. Confirm the amount (keep only the number and unit, e.g., 20 billion)
3. Confirm the time period (e.g., Q1 2026 or FY2025)
4. Assign a confidence level (high / medium / low)

Data snippet:
"{fact['quote']}"

Please return in JSON format with fields: metric, value, as_of, confidence.
Return only JSON, no other text.
"""

    url = f"{BASE_URL}/deployments/{MODEL_NAME}/chat/completions?api-version={API_VERSION}"
    
    headers = {
        "accept": "application/json",
        "Content-Type": "application/json",
        "api-key": API_KEY,
    }
    
    messages = [
        {"role": "user", "content": prompt}
    ]
    
    payload = {
        "messages": messages,
        "temperature": 0,
        "max_tokens": 200,
        "top_p": 1,
        "stream": False
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        
        if response.status_code == 200:
            response_data = response.json()
            result_text = response_data['choices'][0]['message']['content']
            
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                llm_data = json.loads(json_match.group(0))
                fact['metric'] = llm_data.get('metric', fact['metric'])
                fact['value'] = llm_data.get('value', fact['value'])
                fact['as_of'] = llm_data.get('as_of', fact['as_of'])
                fact['confidence'] = llm_data.get('confidence', fact['confidence'])
                print(f"   ✅ LLM enhancement successful: {fact['metric']} -> {fact['value']} ({fact['confidence']})")
            else:
                print(f"   ⚠️ LLM returned non-JSON: {result_text[:50]}")
        else:
            print(f"   ⚠️ LLM API error ({response.status_code}): {response.text[:100]}")
            
    except Exception as e:
        print(f"   ⚠️ LLM request exception: {e}")
    
    return fact