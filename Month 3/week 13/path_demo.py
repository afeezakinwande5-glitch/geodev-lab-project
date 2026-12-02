from pathlib import Path
folder=Path("../data")
print("folder exists", folder.exists())

for path in sorted(folder.glob("*.csv")):
    print(path.name, "| stem:", path.stem, "| suffix:", path.suffix)
output = Path("../data/processed")/"abeokuta_points"
output.mkdir(parents=True, exist_ok=True)
print("Output folder ready:", output)    
