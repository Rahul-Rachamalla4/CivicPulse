
import pandas as pd
import os

folder = "data/raw"

for file in os.listdir(folder):

    if file.endswith(".csv"):

        path = os.path.join(folder, file)

        df = pd.read_csv(path)

        print("\n-----------------------------")
        print("FILE NAME:", file)
        print("-----------------------------")

        print("Total Rows:", len(df))
        print("Total Columns:", len(df.columns))

        print("\nColumn Names:")
        print(list(df.columns))

        print("\nMissing Values:")
        print(df.isnull().sum().to_string())
