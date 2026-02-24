import pandas as pd
import re

# =========================
# CONFIG
# =========================
INPUT_CSV = "dataset_clean.csv"            
OUTPUT_CSV = "dataset_final_clean.csv"     

MIN_WORDS = 50  
SHOW_SAMPLES = 5

# =========================
# Helpers
# =========================
WORD_RE = re.compile(r"\b[\w'-]+\b", flags=re.UNICODE)

def count_words(text: str) -> int:
    return len(WORD_RE.findall(str(text)))

def clean_text(text: str) -> str:
    """Curata escape-uri, caractere de control, ghilimele escapate si spatii."""
    if pd.isna(text):
        return ""

    text = str(text)


    text = text.replace("\\n", " ")
    text = text.replace("\\r", " ")
    text = text.replace("\\t", " ")
    text = text.replace("\\b", " ")

    text = text.replace('\\"', '"')
    text = text.replace("\\'", "'")

    text = text.replace("\\\\", "\\")


    text = text.replace("\n", " ")
    text = text.replace("\r", " ")
    text = text.replace("\t", " ")
    text = text.replace("\x08", " ")  


    text = text.replace('""', '"')


    text = re.sub(r"\s+", " ", text).strip()

    return text

# =========================
# Main
# =========================
def main():
    print(f"Loading: {INPUT_CSV}")
    df = pd.read_csv(INPUT_CSV)

    if "text" not in df.columns:
        raise ValueError("CSV-ul trebuie sa aiba coloana 'text'.")

    initial_rows = len(df)
    print(f"Rows before cleaning: {initial_rows}")
    print(f"Columns found: {list(df.columns)}")


    df = df[["text"]].copy()

    print("\nCleaning text...")
    df["text"] = df["text"].apply(clean_text)


    before_empty = len(df)
    df = df[df["text"].str.len() > 0].copy()
    after_empty = len(df)

    print(f"Removing texts with < {MIN_WORDS} words...")
    df["tmp_word_count"] = df["text"].apply(count_words)
    before_short = len(df)
    df = df[df["tmp_word_count"] >= MIN_WORDS].copy()
    after_short = len(df)

    print("Removing duplicate texts...")
    before_dups = len(df)
    df = df.drop_duplicates(subset=["text"], keep="first").copy()
    after_dups = len(df)

    df = df.drop(columns=["tmp_word_count"])

    df = df.reset_index(drop=True)
    df.insert(0, "id", df.index + 1)

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")

    # =========================
    # Summary
    # =========================
    print("\n=== CLEANING SUMMARY ===")
    print(f"Initial rows                 : {initial_rows}")
    print(f"After empty removal          : {after_empty}  (removed {before_empty - after_empty})")
    print(f"After short-text filter      : {after_short}  (removed {before_short - after_short}, MIN_WORDS={MIN_WORDS})")
    print(f"After duplicate removal      : {after_dups}  (removed {before_dups - after_dups})")
    print(f"Final rows saved             : {len(df)}")
    print(f"Saved to                     : {OUTPUT_CSV}")

    wc_series = df["text"].apply(count_words)
    print("\nFinal word-count quick stats:")
    print(f"  min={int(wc_series.min())}, avg={wc_series.mean():.2f}, max={int(wc_series.max())}")

    print(f"\nShowing {min(SHOW_SAMPLES, len(df))} sample(s):")
    for _, row in df.head(SHOW_SAMPLES).iterrows():
        print("\n" + "=" * 100)
        print(f"id={row['id']}")
        print(row["text"])

if __name__ == "__main__":
    main()