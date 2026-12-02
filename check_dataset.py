from pathlib import Path

d = Path("Plant_leafs_Dataset/Plant_leafs_Dataset")
total = 0
for c in sorted(d.iterdir()):
    if c.is_dir():
        n = len([f for f in c.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}])
        total += n
        print(f"{c.name}: {n} images")

print(f"\nTotal classes: {len([c for c in d.iterdir() if c.is_dir()])}")
print(f"Total images: {total}")

# Check NewPlantsDataset
nd = Path("Plant_leafs_Dataset/NewPlantsDataset")
if nd.exists():
    print(f"\n--- NewPlantsDataset ---")
    ntotal = 0
    for c in sorted(nd.iterdir()):
        if c.is_dir():
            n = len([f for f in c.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}])
            ntotal += n
            print(f"{c.name}: {n} images")
    print(f"NewPlantsDataset Total: {ntotal}")
