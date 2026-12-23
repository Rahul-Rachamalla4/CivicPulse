
import pandas as pd
import os

folder = "data/raw"

for file in sorted(os.listdir(folder)):

    if not file.endswith(".csv"):
        continue

    path = os.path.join(folder, file)
    df = pd.read_csv(path, dtype=str).fillna("")

    print("\n" + "=" * 50)
    print("FILE:", file)
    print("=" * 50)

    print("Total rows:", len(df))

    if "RAISED_ON" in df.columns:
        print("\nRaised date examples:")
        print(df["RAISED_ON"].value_counts().head(10).to_string())

    if "COMPLETED_ON" in df.columns:
        print("\nCompletion date examples:")
        print(df["COMPLETED_ON"].value_counts().head(10).to_string())

    for col in ["STATUS", "PRIORITY", "CATEGORY"]:
        if col in df.columns:
            print(f"\n{col} values:")
            print(df[col].value_counts().head(20).to_string())
