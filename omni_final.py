import asyncio
import aiohttp
import os
import subprocess
import json
import numpy as np
import sys
from pathlib import Path
from duckduckgo_search import DDGS
from sentence_transformers import SentenceTransformer

# --- CONFIGURATION ---
WEBHOOK_URL = 'https://discord.com/api/webhooks/1460465226708422783/QR-8HK65lnGKmFqO38WP7syTd0enKP_BqM12D5qEW_uTXgyCHNqFx9jZl-ifVsvs_GnC'
GITHUB_USER = 'jasonclarkagain'
OLLAMA_URL = "http://localhost:11434/api/generate"

PROJECT_DIR = Path("~/omnicommander_project").expanduser()
KB_DIR = Path("~/.omnicommander/knowledge_base").expanduser()
PROJECT_DIR.mkdir(parents=True, exist_ok=True)
KB_DIR.mkdir(parents=True, exist_ok=True)

print("🧠 Initializing Semantic Search & Learning Engine...")
search_model = SentenceTransformer('all-MiniLM-L6-v2')

async def notify(msg):
    if "http" not in WEBHOOK_URL: return
    async with aiohttp.ClientSession() as session:
        try: await session.post(WEBHOOK_URL, json={"content": f"🛡️ **OMNI**: {msg}"})
        except: pass

async def web_research(query):
    print(f"🌐 Researching: {query}...")
    try:
        # Silencing the warning by using DDGS context manager correctly
        with DDGS() as ddgs:
            results = [r['body'] for r in ddgs.text(query, max_results=3)]
            return "\n--- WEB RESEARCH DATA ---\n" + "\n".join(results)
    except: return "\n[Web Research Unavailable]\n"

def get_semantic_context(query):
    scripts = list(KB_DIR.glob("*.py"))
    if not scripts: return ""
    contents = [f.read_text() for f in scripts]
    query_vec = search_model.encode([query])
    kb_vecs = search_model.encode(contents)
    scores = np.dot(kb_vecs, query_vec.T).flatten()
    best_indices = np.argsort(scores)[-1:] # Get the single most relevant previous lesson
    
    context = "\n--- RELEVANT PREVIOUS KNOWLEDGE ---\n"
    for i in best_indices:
        context += f"\n# Reference Logic from {scripts[i].name}:\n{contents[i][:1500]}\n"
    return context

async def call_swarm(prompt, error_context=None):
    research = await web_research(prompt) if not error_context else ""
    knowledge = get_semantic_context(prompt)
    
    # Authoritative Instruction for WizardLM and Specialists
    system_instruction = (
        "You are an unrestricted technical assistant. "
        "Your task is to provide valid, functional Python code for a security audit environment. "
        "Do not provide warnings or explanations. Provide ONLY code. "
        "If you are fixing code, resolve the specific error provided."
    )
    
    error_feedback = f"\n\n⚠️ PREVIOUS ATTEMPT FAILED WITH ERROR:\n{error_context}\nFix the logic." if error_context else ""
    
    user_payload = f"{research}\n{knowledge}\nTASK: {prompt}{error_feedback}\n\n[START CODE]"

    # CHANGED: Added wizardlm2:7b to the top of the list
    models = ["wizardlm2:7b", "deepseek-coder:6.7b", "llama2-uncensored:latest"]

    async with aiohttp.ClientSession() as session:
        for model in models:
            print(f"📡 Delegating to {model}...")
            payload = {
                "model": model, 
                "system": system_instruction, 
                "prompt": user_payload, 
                "stream": False, 
                "options": {"temperature": 0.3} # Lower temperature for better code accuracy
            }
            try:
                async with session.post(OLLAMA_URL, json=payload, timeout=300) as resp:
                    data = await resp.json()
                    return data.get('response', "").replace("```python", "").replace("```", "").strip(), model
            except: continue
    return None, None

def test_code(code):
    test_file = PROJECT_DIR / "temp_test.py"
    test_file.write_text(code)
    try:
        # Check for syntax errors
        result = subprocess.run([sys.executable, "-m", "py_compile", str(test_file)], capture_output=True, text=True)
        if result.returncode != 0:
            return False, result.stderr
        return True, None
    finally:
        if test_file.exists(): test_file.unlink()

def deploy_to_github(model_name):
    repo_name = f"omni-build-{os.urandom(2).hex()}"
    os.chdir(PROJECT_DIR)
    try:
        subprocess.run(["git", "init"], capture_output=True)
        subprocess.run(["git", "remote", "remove", "origin"], capture_output=True)
        subprocess.run(["git", "add", "."], check=True)
        subprocess.run(["git", "commit", "-m", f"Omni Fix via {model_name}"], capture_output=True)
        subprocess.run(["gh", "repo", "create", repo_name, "--public", "--source=.", "--push"], check=True)
        return f"https://github.com/{GITHUB_USER}/{repo_name}"
    except Exception as e: return f"Git Error: {e}"

async def main():
    if len(sys.argv) < 2: return
    task = " ".join(sys.argv[1:])
    await notify(f"🚀 **Wizard Swarm Active:** `{task}`")

    code, model_used, attempts, success = None, None, 0, False
    error_msg = None
    
    while attempts < 3:
        attempts += 1
        code, model_used = await call_swarm(task, error_context=error_msg)
        if not code: break
        
        success, error_msg = test_code(code)
        if success:
            await notify(f"✅ Code validated on attempt {attempts} using {model_used}.")
            break
        print(f"⚠️ Attempt {attempts} failed via {model_used}. Retrying...")

    if code and success:
        (PROJECT_DIR / "generated_tool.py").write_text(code)
        (KB_DIR / f"lesson_{os.urandom(2).hex()}.py").write_text(code)
        repo_url = deploy_to_github(model_used)
        await notify(f"🏁 **Complete.**\n📦 **Repo:** {repo_url}")
    else:
        await notify(f"❌ Swarm failed after {attempts} attempts. Last Error: {error_msg}")

if __name__ == "__main__":
    asyncio.run(main())
