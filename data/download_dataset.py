"""
Run this script once to download the dataset:
    python data/download_dataset.py
"""
import os
import requests

url = "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv"
out = os.path.join(os.path.dirname(__file__), "owid_co2.csv")

print("Downloading Our World in Data CO2 dataset...")
r = requests.get(url, timeout=60)
r.raise_for_status()
with open(out, "wb") as f:
    f.write(r.content)
print(f"Saved to {out}  ({len(r.content)/1024/1024:.1f} MB)")
