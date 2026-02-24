import pandas as pd
import os

INPUT_PATH = "data/processed/dataset_final_clean.csv"
OUT_PATH = "data/eval/agreement_2000.csv"
N = 2000
SEED = 42

def main():
    os.makedirs("data/eval", exist_ok=True)
    df = pd.read_csv(INPUT_PATH)

    df = df.dropna(subset=["text"]).copy()
    df["text"] = df["text"].astype(str).str.strip()
    df = df[df["text"] != ""]

    sample = df.sample(n=min(N, len(df)), random_state=SEED)[["id","text"]]
    sample.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")

    print("Saved:", OUT_PATH)

if __name__ == "__main__":
    main()