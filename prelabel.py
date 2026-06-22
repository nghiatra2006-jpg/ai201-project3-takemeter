"""
Pre-label rnba_raw.csv using Groq llama-3.3-70b-versatile.
Outputs: rnba_prelabeled.csv — review and correct every label before using in training.
Usage: GROQ_API_KEY=your_key python prelabel.py
"""

import csv
import os
import time
from groq import Groq

VALID_LABELS = {"analysis", "hot_take", "reaction"}

SYSTEM_PROMPT = """You are a precise text classifier for r/nba Reddit posts.

Classify each post into EXACTLY ONE of these three labels:

analysis — structured argument using specific, verifiable evidence (stats, historical comparisons, tactical observations). The argument holds even if you strip the opinion framing.

hot_take — bold, confident opinion stated without supporting evidence. The post asserts a claim (often contrarian/provocative) but does not argue for it.

reaction — immediate emotional response to a specific recent event (game, trade, injury, play). Expressing a feeling in the moment; little to no argument.

Decision rules:
- A single cherry-picked stat supporting an extreme claim → hot_take, not analysis
- A reaction post with 1-2 sentences of incidental reasoning → reaction, not hot_take
- Emotional framing around a battery of specific stats → analysis, not hot_take

Respond with ONLY the label: analysis, hot_take, or reaction. Nothing else."""

def classify(client: Groq, text: str) -> str:
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text[:1000]},  # cap to avoid token waste
        ],
        max_tokens=10,
        temperature=0,
    )
    label = resp.choices[0].message.content.strip().lower().replace("-", "_")
    return label if label in VALID_LABELS else "UNPARSEABLE"

def main():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("Set GROQ_API_KEY environment variable first.")
    client = Groq(api_key=api_key)

    with open("rnba_raw.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    unparseable = 0
    for i, row in enumerate(rows):
        label = classify(client, row["text"])
        row["label"] = label
        row["prelabeled"] = "1"
        if label == "UNPARSEABLE":
            unparseable += 1
        if (i + 1) % 10 == 0:
            print(f"  {i+1}/{len(rows)} done...")
        time.sleep(2.1)  # stay under rate limit (30 RPM = 2s per request)

    out = "rnba_prelabeled.csv"
    fieldnames = ["id", "title", "selftext", "text", "label", "prelabeled", "notes"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved to {out}")
    print(f"Unparseable: {unparseable}/{len(rows)}")
    print("IMPORTANT: Review and correct every label before uploading to Colab.")

    # Print distribution
    from collections import Counter
    dist = Counter(r["label"] for r in rows)
    for label, count in sorted(dist.items()):
        print(f"  {label}: {count}")

if __name__ == "__main__":
    main()
