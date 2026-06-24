import json
import pandas as pd
import os
from parser import load_all_documents
from extractor import basic_extract
from llm_enhancer import enhance_with_llm
from storage import deduplicate_and_store, load_all_facts

def main():
    print("🚀 Starting document processing...")
    
    # 1. Ensure output folder exists
    if not os.path.exists("output"):
        os.makedirs("output")
    
    # 2. Load all documents
    docs = load_all_documents("data")
    if not docs:
        print("❌ No documents found in data/ folder. Please check.")
        return
    
    # 3. Regex extraction (with built-in Anthropic filtering)
    raw_facts = basic_extract(docs)
    print(f"📊 Regex extraction found {len(raw_facts)} candidate facts (filtered for Anthropic)")
    
    # 4. LLM enhancement (only process first 20 facts to save cost)
    print("🧠 Calling LLM enhancement (first 20 facts)...")
    enhanced_facts = []
    for i, fact in enumerate(raw_facts):
        if i < 20:
            # Use the first 2000 characters of the corresponding document as context
            doc_index = i % len(docs)
            full_context = docs[doc_index]['content'][:2000]
            enhanced = enhance_with_llm(fact, full_context)
            enhanced_facts.append(enhanced)
        else:
            enhanced_facts.append(fact)
    
    # 5. Deduplicate and store
    deduplicate_and_store(enhanced_facts)
    
    # 6. Load all facts from database
    all_facts = load_all_facts()
    print(f"📦 Total {len(all_facts)} facts stored")
    
    # 7. Export to JSON
    with open("output/anthropic_profile.json", "w", encoding='utf-8') as f:
        json.dump(all_facts, f, indent=2, ensure_ascii=False, default=str)
    print("✅ JSON generated: output/anthropic_profile.json")
    
    # 8. Export to Excel
    df_all = pd.DataFrame(all_facts)
    with pd.ExcelWriter("output/anthropic_profile.xlsx", engine='openpyxl') as writer:
        df_all.to_excel(writer, sheet_name="All Facts", index=False)
        # Split by metric
        if 'metric' in df_all.columns:
            for metric in df_all['metric'].unique():
                if metric and metric != 'other':
                    df_metric = df_all[df_all['metric'] == metric]
                    if not df_metric.empty:
                        df_metric.to_excel(writer, sheet_name=metric.capitalize(), index=False)
    print("✅ Excel generated: output/anthropic_profile.xlsx")
    
    print("\n🎉 All done! Please check the output/ folder.")

if __name__ == "__main__":
    main()