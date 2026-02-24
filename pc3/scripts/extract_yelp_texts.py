from datasets import load_dataset, concatenate_datasets
import pandas as pd
import re

# =========================
# CONFIG 
# =========================
DATASET_NAME = "yelp_polarity"
SPLIT = "train"

MIN_WORDS = 100
MAX_WORDS = 200
TOTAL_SAMPLES = 10000
BALANCED = True
SEED = 42

OUTPUT_CSV = "dataset_clean.csv"
SHOW_SAMPLES = 5

# =========================
# Helpers
# =========================
WORD_RE = re.compile(r"\b[\w'-]+\b", flags=re.UNICODE)

def count_words(text: str) -> int:
    return len(WORD_RE.findall(str(text)))

def add_word_count_batch(batch):
    return {"word_count": [count_words(t) for t in batch["text"]]}

def in_range(example):
    wc = example["word_count"]
    return MIN_WORDS <= wc <= MAX_WORDS

def label_text(label: int) -> str:
    return "negative" if int(label) == 0 else "positive"

# =========================
# Main
# =========================
def main():
    print(f"Loading dataset: {DATASET_NAME} ({SPLIT}) ...")
    ds = load_dataset(DATASET_NAME, split=SPLIT)

    print("\nOriginal split:")
    print(ds)

    print("\nAdding word_count...")
    ds = ds.map(add_word_count_batch, batched=True)

    print(f"Filtering texts with {MIN_WORDS}..{MAX_WORDS} words...")
    ds = ds.filter(in_range)

    print("\nFiltered split:")
    print(ds)

    wcs = ds["word_count"]
    print(f"\nWord count stats after filtering:")
    print(f"  min={min(wcs)}, avg={sum(wcs)/len(wcs):.2f}, max={max(wcs)}")
    print(f"  total rows={len(ds)}")

    if BALANCED:
        needed_per_label = TOTAL_SAMPLES // 2
        print(f"\nSelecting balanced sample: {needed_per_label} negative + {needed_per_label} positive")

        neg = ds.filter(lambda x: x["label"] == 0).shuffle(seed=SEED)
        pos = ds.filter(lambda x: x["label"] == 1).shuffle(seed=SEED)

        if len(neg) < needed_per_label or len(pos) < needed_per_label:
            raise ValueError(
                f"Nu sunt suficiente exemple dupa filtrare. "
                f"negative={len(neg)}, positive={len(pos)}, necesar={needed_per_label}/label"
            )

        neg = neg.select(range(needed_per_label))
        pos = pos.select(range(needed_per_label))

        
        final_ds = concatenate_datasets([neg, pos]).shuffle(seed=SEED)
    else:
        print(f"\nSelecting random sample: {TOTAL_SAMPLES}")
        ds = ds.shuffle(seed=SEED)
        final_n = min(TOTAL_SAMPLES, len(ds))
        final_ds = ds.select(range(final_n))

    print("\nFinal dataset:")
    print(final_ds)

    df = final_ds.to_pandas()

    df["label_text"] = df["label"].apply(label_text)
    df = df.reset_index(drop=True)
    df.insert(0, "id", df.index + 1)

    df = df[["id", "text", "label", "label_text", "word_count"]]

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    print(f"\nSaved: {OUTPUT_CSV}")

    print("\nFinal CSV stats:")
    print(df["word_count"].describe())

    print("\nLabel counts:")
    print(df["label_text"].value_counts())

    print(f"\nShowing {min(SHOW_SAMPLES, len(df))} sample(s):")
    for _, row in df.head(SHOW_SAMPLES).iterrows():
        print("\n" + "=" * 90)
        print(f"id={row['id']} | label={row['label']} ({row['label_text']}) | word_count={row['word_count']}")
        print(row["text"])

if __name__ == "__main__":
    main()