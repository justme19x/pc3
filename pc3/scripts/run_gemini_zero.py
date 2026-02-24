import os, json
import pandas as pd

from google import genai

# === CONFIG ===
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")  
MODEL = "models/gemini-2.5-flash" 
PROMPT_PATH = "prompts/zero_shot_triples.txt"
SCHEMA_PATH = "schemas/relation_schema.json"

GOLD_PATH = "data/annotations/gold_test_triples.jsonl"
AGREE_PATH = "data/eval/agreement_2000.csv"

OUT_DIR = "outputs"
os.makedirs(OUT_DIR, exist_ok=True)

def load_prompt_template():
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()

def load_schema():
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def run_on_text(client, model, prompt_text):
    resp = client.models.generate_content(
        model=model,
        contents=prompt_text,
        config={"temperature": 0}
    )
    return resp.text

def iter_gold():
    with open(GOLD_PATH, "r", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            yield obj["id"], obj["text"]

def iter_agreement():
    df = pd.read_csv(AGREE_PATH)
    for _, r in df.iterrows():
        yield int(r["id"]), str(r["text"])

def main():
    if not GEMINI_API_KEY:
        raise RuntimeError("Setează GEMINI_API_KEY în environment.")

    client = genai.Client(api_key=GEMINI_API_KEY)
    template = load_prompt_template()
    schema = load_schema()
    schema_json = json.dumps(schema, ensure_ascii=False)

    def make_prompt(text):
        return template.replace("{RELATION_SCHEMA_JSON}", schema_json).replace("{TEXT}", text)

    # === PLOT ===
    out_gold = os.path.join(OUT_DIR, "gemini_gold.jsonl")
    with open(out_gold, "w", encoding="utf-8") as w:
        for _id, text in iter_gold():
            prompt = make_prompt(text)
            raw = run_on_text(client, MODEL, prompt)

            try:
                pred = json.loads(raw)
            except Exception:
                pred = {"triples": [], "raw": raw}

            w.write(json.dumps({"id": _id, **pred}, ensure_ascii=False) + "\n")

    print("✅ wrote", out_gold)

    # === AGREEMENT ===
    out_ag = os.path.join(OUT_DIR, "gemini_agreement.jsonl")
    with open(out_ag, "w", encoding="utf-8") as w:
        for _id, text in iter_agreement():
            prompt = make_prompt(text)
            raw = run_on_text(client, MODEL, prompt)
            try:
                pred = json.loads(raw)
            except Exception:
                pred = {"triples": [], "raw": raw}
            w.write(json.dumps({"id": _id, **pred}, ensure_ascii=False) + "\n")

    print("✅ wrote", out_ag)

if __name__ == "__main__":
    main()