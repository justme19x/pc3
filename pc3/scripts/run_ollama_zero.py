# scripts/run_ollama_zero.py
import os
import json
import time
import sys
import argparse
from datetime import timedelta

import requests
import pandas as pd

OLLAMA_URL = "http://localhost:11434/api/generate"

PROMPT_PATH = "prompts/zero_shot_triples.txt"
SCHEMA_PATH = "schemas/relation_schema.json"

GOLD_PATH = "data/annotations/gold_test_triples.jsonl"
AGREE_PATH = "data/eval/agreement_2000.csv"

OUT_DIR = "outputs"
os.makedirs(OUT_DIR, exist_ok=True)


def load_prompt_template() -> str:
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def load_schema_json() -> str:
    schema = json.load(open(SCHEMA_PATH, "r", encoding="utf-8"))
    return json.dumps(schema, ensure_ascii=False)


def count_lines(path: str) -> int:
    with open(path, "r", encoding="utf-8") as f:
        return sum(1 for _ in f)


def count_agreement_rows(path: str) -> int:
    return len(pd.read_csv(path))


def iter_gold(limit: int | None = None):
    n = 0
    with open(GOLD_PATH, "r", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            yield obj["id"], obj["text"]
            n += 1
            if limit and n >= limit:
                break


def iter_agreement(limit: int | None = None):
    df = pd.read_csv(AGREE_PATH)
    if limit:
        df = df.head(limit)
    for _, r in df.iterrows():
        yield int(r["id"]), str(r["text"])


def extract_json(s: str) -> str:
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
        s = s[start : end + 1]
    return s


def ollama_generate(model: str, prompt: str, timeout_s: int = 300, retries: int = 2, backoff_s: float = 2.0) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,
        },
    }

    last_err = None
    for attempt in range(retries + 1):
        try:
            r = requests.post(OLLAMA_URL, json=payload, timeout=timeout_s)
            r.raise_for_status()
            return r.json().get("response", "")
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(backoff_s * (attempt + 1))
            else:
                raise last_err


def run_split(
    items,
    out_path: str,
    template: str,
    schema_json: str,
    model: str,
    total: int | None = None,
    log_every: int = 10,
):
    t0 = time.time()
    done = 0
    errors = 0


    if total:
        print(f"▶ writing {out_path} (total={total})", flush=True)
    else:
        print(f"▶ writing {out_path}", flush=True)

    with open(out_path, "w", encoding="utf-8") as w:
        for _id, text in items:
            one_t0 = time.time()

            prompt = template.replace("{RELATION_SCHEMA_JSON}", schema_json).replace("{TEXT}", text)

            raw = ""
            try:
                raw = ollama_generate(model, prompt)
                cleaned = extract_json(raw)
                pred = json.loads(cleaned)
                if "triples" not in pred or pred["triples"] is None:
                    pred["triples"] = []
            except Exception:
                errors += 1
                pred = {"triples": [], "raw": raw}

            w.write(json.dumps({"id": _id, **pred}, ensure_ascii=False) + "\n")
            done += 1

            # progress logs
            if done == 1 or (log_every and done % log_every == 0):
                elapsed = time.time() - t0
                avg = elapsed / done
                last = time.time() - one_t0

                if total:
                    remaining = max(0, total - done)
                    eta_s = int(remaining * avg)
                    pct = 100.0 * done / total
                    msg = (
                        f"[{done}/{total} | {pct:5.1f}%] "
                        f"last={last:5.2f}s avg={avg:5.2f}s "
                        f"ETA={timedelta(seconds=eta_s)} "
                        f"errors={errors}  -> id={_id}"
                    )
                else:
                    msg = (
                        f"[{done}] last={last:5.2f}s avg={avg:5.2f}s "
                        f"elapsed={timedelta(seconds=int(elapsed))} "
                        f"errors={errors} -> id={_id}"
                    )

                print(msg, flush=True)
                sys.stdout.flush()

    elapsed = int(time.time() - t0)
    print(f"✅ done: wrote {out_path} | items={done} errors={errors} elapsed={timedelta(seconds=elapsed)}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--model",
        default="qwen2.5:7b-instruct",
        help="ex: qwen2.5:7b-instruct / mistral:7b-instruct",
    )
    ap.add_argument("--limit", type=int, default=0, help="0 = full, altfel ruleaza doar primele N exemple")
    ap.add_argument("--which", choices=["gold", "agree", "both"], default="both")
    ap.add_argument("--log-every", type=int, default=10, help="printeaza progresul la fiecare N itemi")
    args = ap.parse_args()

    template = load_prompt_template()
    schema_json = load_schema_json()

    limit = args.limit if args.limit and args.limit > 0 else None

    if args.which in ("gold", "both"):
        total_gold = limit if limit else count_lines(GOLD_PATH)
        out_gold = os.path.join(OUT_DIR, f"ollama_gold_{'all' if not limit else limit}.jsonl")
        run_split(
            iter_gold(limit),
            out_gold,
            template,
            schema_json,
            args.model,
            total=total_gold,
            log_every=args.log_every,
        )

    if args.which in ("agree", "both"):
        total_ag = limit if limit else count_agreement_rows(AGREE_PATH)
        out_ag = os.path.join(OUT_DIR, f"ollama_agreement_{'all' if not limit else limit}.jsonl")
        run_split(
            iter_agreement(limit),
            out_ag,
            template,
            schema_json,
            args.model,
            total=total_ag,
            log_every=args.log_every,
        )


if __name__ == "__main__":
    main()