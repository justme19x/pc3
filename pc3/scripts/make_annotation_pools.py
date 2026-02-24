import pandas as pd
import os

INPUT_PATH = "data/processed/dataset_final_clean.csv"  
OUT_DIR = "data/annotations"

FEWSHOT_POOL_N = 200
GOLD_POOL_N = 300
SEED = 42

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    df = pd.read_csv(INPUT_PATH)

    assert "id" in df.columns and "text" in df.columns, 

    df = df.dropna(subset=["text"]).copy()
    df["text"] = df["text"].astype(str).str.strip()
    df = df[df["text"] != ""].copy()

    fewshot_pool = df.sample(n=min(FEWSHOT_POOL_N, len(df)), random_state=SEED).copy()
    remaining = df[~df["id"].isin(fewshot_pool["id"])].copy()
    gold_pool = remaining.sample(n=min(GOLD_POOL_N, len(remaining)), random_state=SEED + 1).copy()

    fewshot_pool.to_csv(f"{OUT_DIR}/fewshot_candidates.csv", index=False, encoding="utf-8-sig")
    gold_pool.to_csv(f"{OUT_DIR}/gold_candidates.csv", index=False, encoding="utf-8-sig")

    print("✅ Saved:")
    print(f"- {OUT_DIR}/fewshot_candidates.csv ({len(fewshot_pool)})")
    print(f"- {OUT_DIR}/gold_candidates.csv ({len(gold_pool)})")

if __name__ == "__main__":
    main()