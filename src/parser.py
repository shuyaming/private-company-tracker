import os
import logging
import warnings
from bs4 import BeautifulSoup

logging.getLogger("pdfplumber").setLevel(logging.ERROR)
logging.getLogger("pdfminer").setLevel(logging.ERROR)

warnings.filterwarnings("ignore", message="Could not get FontBBox")

def parse_html(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'html.parser')
            for tag in soup(['script', 'style']):
                tag.decompose()
            return soup.get_text(separator='\n', strip=True)
    except Exception as e:
        print(f"⚠️ Failed to read HTML {file_path}: {e}")
        return ""

def parse_pdf(file_path):
    try:
        import pdfplumber
        text = ""
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Could not get FontBBox")
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() or ""
        return text
    except Exception as e:
        print(f"⚠️ Failed to read PDF {file_path}: {e}")
        return ""

def parse_image(file_path):
    try:
        from PIL import Image
        import pytesseract
        image = Image.open(file_path)
        return pytesseract.image_to_string(image)
    except Exception as e:
        print(f"⚠️ Failed to OCR image {file_path}: {e}")
        return ""

def load_all_documents(data_folder="data"):
    all_texts = []
    if not os.path.exists(data_folder):
        print(f"❌ Folder {data_folder} does not exist. Please create it and add files.")
        return all_texts
    for filename in os.listdir(data_folder):
        file_path = os.path.join(data_folder, filename)
        if filename.startswith('.'):
            continue
        text = ""
        if filename.endswith('.html') or filename.endswith('.htm'):
            text = parse_html(file_path)
        elif filename.endswith('.pdf'):
            text = parse_pdf(file_path)
        elif filename.endswith('.png') or filename.endswith('.jpg') or filename.endswith('.jpeg'):
            text = parse_image(file_path)
        else:
            continue
        if text.strip():
            all_texts.append({"source": filename, "content": text})
            print(f"✅ Loaded: {filename} ({len(text)} characters)")
    return all_texts