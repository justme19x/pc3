import json
import os

IN_PATH = "outputs/gemini_gold.jsonl"   
OUT_PATH = "outputs/gemini_gold_fixed.jsonl"

def extract_json_from_markdown(s: str) -> str:
    if not s:
        return ""
    s = s.strip()


    if s.startswith("```"):
        lines = s.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        s = "\n".join(lines).strip()


    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        s = s[start:end+1]
    return s

def main():
    n_total = 0
    n_fixed = 0
    n_failed = 0

    with open(IN_PATH, "r", encoding="utf-8") as f_in, open(OUT_PATH, "w", encoding="utf-8") as f_out:
        for line in f_in:
            n_total += 1
            obj = json.loads(line)

            raw = obj.get("raw", "")
            if raw:
                cleaned = extract_json_from_markdown(raw)
                try:
                    parsed = json.loads(cleaned)
                    triples = parsed.get("triples", [])
                    obj["triples"] = triples
                    n_fixed += 1
                except Exception:
                    n_failed += 1

            f_out.write(json.dumps(obj, ensure_ascii=False) + "\n")

    print(f"✅ Done. total={n_total}, fixed={n_fixed}, failed={n_failed}")
    print("Wrote:", OUT_PATH)

if __name__ == "__main__":
    main()