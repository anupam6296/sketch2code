import json
import re
import logging
from typing import Dict, Any, Tuple
import json_repair
from bs4 import BeautifulSoup

logger = logging.getLogger("sketch2code.codegen")

def repair_and_parse_json(raw_text: str) -> Tuple[Dict[str, Any], bool]:
    """
    Parses and repairs raw VLM JSON output.
    Returns: (parsed_dict, was_repaired_boolean)
    """
    cleaned_text = raw_text.strip()
    
    # Strip markdown code blocks if present (e.g. ```json ... ``` or ``` ...)
    json_block_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned_text, re.IGNORECASE)
    if json_block_match:
        cleaned_text = json_block_match.group(1).strip()
    else:
        # Try finding the first '{' and last '}'
        start = cleaned_text.find('{')
        end = cleaned_text.rfind('}')
        if start != -1 and end != -1 and end > start:
            cleaned_text = cleaned_text[start:end+1]

    # Try direct JSON parsing
    try:
        data = json.loads(cleaned_text)
        return data, False
    except Exception:
        pass

    # Try json-repair library
    try:
        repaired_str = json_repair.repair_json(cleaned_text)
        data = json.loads(repaired_str)
        logger.info("Successfully repaired malformed JSON output from VLM")
        return data, True
    except Exception as e:
        logger.warning(f"JSON repair failed: {e}. Generating fallback structured representation.")
        
    # Fallback structure if parsing completely fails
    fallback_data = {
        "page_title": "Generated UI Sketch",
        "theme_suggestion": "dark",
        "layout_type": "single_column",
        "components": [
            {
                "id": "comp_raw",
                "type": "container",
                "label": "Raw Sketch Content",
                "style_hints": "full width flex layout",
                "raw_text": raw_text[:500]
            }
        ]
    }
    return fallback_data, True


def clean_and_format_html(raw_code: str) -> str:
    """
    Extracts HTML code from model output, validates and cleans structure using BeautifulSoup.
    """
    cleaned = raw_code.strip()

    # Extract code inside ```html ... ``` or ``` ... ```
    match = re.search(r"```(?:html)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if match:
        html_content = match.group(1).strip()
    else:
        html_content = cleaned

    # Parse and repair HTML with BeautifulSoup
    soup = BeautifulSoup(html_content, "html.parser")
    
    # If the model returned just a fragment (e.g. <div>...</div> without html/head/body wrappers)
    if not soup.find("html"):
        full_soup = BeautifulSoup("<!DOCTYPE html><html><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width, initial-scale=1.0'><title>Sketch2Code Output</title></head><body></body></html>", "html.parser")
        if soup.body:
            full_soup.body.append(soup.body)
        else:
            full_soup.body.append(soup)
        soup = full_soup

    # Ensure DOCTYPE preamble
    formatted_html = soup.prettify()
    if not formatted_html.strip().startswith("<!DOCTYPE html>"):
        formatted_html = "<!DOCTYPE html>\n" + formatted_html

    return formatted_html


def generate_fallback_html(json_data: Dict[str, Any], framework: str = "html_css") -> str:
    """Deterministic template fallback code generator if Ollama code model is unavailable."""
    title = json_data.get("page_title", "Sketch2Code Design")
    components = json_data.get("components", [])

    comp_html_list = []
    for comp in components:
        c_type = comp.get("type", "div").lower()
        label = comp.get("label", "Component")
        hints = comp.get("style_hints", "")
        
        if c_type in ["navbar", "nav"]:
            comp_html_list.append(f"""
            <nav class="navbar">
                <div class="logo">{label}</div>
                <div class="nav-links">
                    <a href="#">Home</a>
                    <a href="#">Features</a>
                    <a href="#">About</a>
                </div>
            </nav>""")
        elif c_type in ["hero", "header"]:
            comp_html_list.append(f"""
            <header class="hero">
                <h1>{label}</h1>
                <p class="subtitle">Built automatically from hand-drawn sketch ({hints})</p>
                <button class="btn btn-primary">Get Started</button>
            </header>""")
        elif c_type in ["button", "btn"]:
            comp_html_list.append(f'<button class="btn">{label}</button>')
        elif c_type in ["form", "input"]:
            comp_html_list.append(f"""
            <form class="form-card">
                <label>{label}</label>
                <input type="text" placeholder="Enter {label}..." class="input-field" />
                <button type="submit" class="btn">Submit</button>
            </form>""")
        elif c_type in ["card"]:
            comp_html_list.append(f"""
            <div class="card">
                <h3>{label}</h3>
                <p>{hints or "Card component generated from UI sketch layout."}</p>
            </div>""")
        else:
            comp_html_list.append(f"""
            <div class="block-comp">
                <h4>{label} ({c_type})</h4>
                <p>{hints}</p>
            </div>""")

    body_content = "\n".join(comp_html_list)

    if framework.lower() == "tailwind":
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-900 text-slate-100 min-h-screen p-8 flex flex-col gap-6">
    {body_content}
</body>
</html>"""
    else:
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #f8fafc; padding: 2rem; display: flex; flex-direction: column; gap: 1.5rem; }}
        .navbar {{ display: flex; justify-content: space-between; align-items: center; background: #1e293b; padding: 1rem 2rem; border-radius: 8px; }}
        .nav-links {{ display: flex; gap: 1rem; }}
        .nav-links a {{ color: #94a3b8; text-decoration: none; }}
        .hero {{ background: linear-gradient(135deg, #1e293b, #334155); padding: 3rem; border-radius: 12px; text-align: center; }}
        .subtitle {{ color: #94a3b8; margin: 1rem 0 1.5rem; }}
        .btn {{ background: #3b82f6; color: white; border: none; padding: 0.75rem 1.5rem; border-radius: 6px; cursor: pointer; font-weight: 600; }}
        .card, .form-card, .block-comp {{ background: #1e293b; padding: 1.5rem; border-radius: 8px; border: 1px solid #334155; }}
        .input-field {{ width: 100%; padding: 0.75rem; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: white; margin: 0.5rem 0 1rem; }}
    </style>
</head>
<body>
    {body_content}
</body>
</html>"""
