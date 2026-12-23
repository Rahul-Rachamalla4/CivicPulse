
import pandas as pd
import os
from collections import Counter

folder = "data/raw"
os.makedirs("output", exist_ok=True)

rows = []
dates = Counter()
statuses = Counter()
priorities = Counter()
categories = Counter()

for file in sorted(os.listdir(folder)):
    if not file.endswith(".csv") or "targets" in file.lower():
        continue

    path = os.path.join(folder, file)
    df = pd.read_csv(path, dtype=str, keep_default_na=False)

    rows.append(f"{file}: {len(df)} rows")

    for col, counter in [
        ("RAISED_ON", dates),
        ("COMPLETED_ON", dates),
        ("STATUS", statuses),
        ("PRIORITY", priorities),
        ("CATEGORY", categories)
    ]:
        if col in df.columns:
            counter.update(
                value.strip() for value in df[col]
            )

with open("output/step9_summary.txt", "w", encoding="utf-8") as f:

    f.write("MONTHLY FILE ROW COUNTS\n")
    f.write("\n".join(rows))

    for title, counter in [
        ("DATE VALUES", dates),
        ("STATUS VALUES", statuses),
        ("PRIORITY VALUES", priorities),
        ("CATEGORY VALUES", categories)
    ]:
        f.write(f"\n\n{title}\n")
        for value, count in counter.most_common():
            f.write(f"{value!r}: {count}\n")

print("Summary file created successfully!")
print("Location: output/step9_summary.txt")
