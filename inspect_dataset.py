import os
import sys
import struct

dataset_dir = r"Plant_leafs_Dataset\Plant_leafs_Dataset"
if not os.path.exists(dataset_dir):
    print(f"Error: {dataset_dir} does not exist")
    sys.exit(1)

def get_image_info(filepath):
    """Parses PNG and JPEG headers using standard library struct."""
    with open(filepath, "rb") as f:
        head = f.read(32)
        if len(head) < 24:
            return None, None, "File too small (<24 bytes)", None
        
        # PNG Check
        if head.startswith(b"\x89PNG\r\n\x1a\n"):
            # IHDR chunk starts at byte 12
            width, height, bit_depth, color_type = struct.unpack(">IIBB", head[16:26])
            # Color types: 0=Grayscale, 2=RGB, 3=Indexed, 4=Grayscale+Alpha, 6=RGBA
            color_modes = {0: "L (Grayscale)", 2: "RGB", 3: "P (Indexed)", 4: "LA", 6: "RGBA"}
            mode = color_modes.get(color_type, f"ColorType_{color_type}")
            return "PNG", (width, height), None, mode
        
        # JPEG Check
        if head.startswith(b"\xff\xd8"):
            f.seek(2)
            while True:
                marker_bytes = f.read(2)
                if len(marker_bytes) < 2:
                    break
                marker = struct.unpack(">H", marker_bytes)[0]
                if marker in (0xFFC0, 0xFFC1, 0xFFC2): # SOF0, SOF1, SOF2
                    length, precision, height, width, components = struct.unpack(">HHHBB", f.read(8))
                    mode = "RGB" if components == 3 else ("L" if components == 1 else f"{components}comp")
                    return "JPEG", (width, height), None, mode
                elif marker in (0xFFD9, 0xFFDA): # EOI or SOS
                    break
                else:
                    length_bytes = f.read(2)
                    if len(length_bytes) < 2:
                        break
                    length = struct.unpack(">H", length_bytes)[0]
                    f.seek(length - 2, os.SEEK_CUR)
            return "JPEG", None, None, "Unknown"

        return "Unknown", None, "Unsupported format / unreadable signature", "Unknown"

classes = sorted(os.listdir(dataset_dir))
results = []
all_files_count = 0

for c in classes:
    c_path = os.path.join(dataset_dir, c)
    if not os.path.isdir(c_path):
        continue
    files = sorted(os.listdir(c_path))
    formats = set()
    modes = set()
    widths = []
    heights = []
    invalid = []
    for f in files:
        f_path = os.path.join(c_path, f)
        all_files_count += 1
        fmt, dims, err, mode = get_image_info(f_path)
        if err:
            invalid.append(f"{f}: {err}")
        else:
            formats.add(fmt)
            modes.add(mode)
            if dims:
                widths.append(dims[0])
                heights.append(dims[1])
                if dims[0] < 50 or dims[1] < 50:
                    invalid.append(f"{f}: Extremely small ({dims[0]}x{dims[1]})")

    min_dim = f"{min(widths)}x{min(heights)}" if widths else "N/A"
    max_dim = f"{max(widths)}x{max(heights)}" if widths else "N/A"

    results.append({
        "class": c,
        "count": len(files),
        "formats": list(formats) if formats else ["None"],
        "modes": list(modes) if modes else ["Unknown"],
        "min_dim": min_dim,
        "max_dim": max_dim,
        "invalid": invalid
    })

print(f"Total Detected Classes: {len(results)}")
print(f"Total Images: {all_files_count}")
print("=" * 95)
print(f"{'Class Name':<15} | {'Images':<6} | {'Format':<8} | {'Color Mode':<15} | {'Min Dim':<11} | {'Max Dim':<11} | {'Invalid':<7}")
print("-" * 95)
for r in results:
    fmt_str = ", ".join(r["formats"])
    mode_str = ", ".join(r["modes"])
    inv_str = "None" if len(r["invalid"]) == 0 else str(len(r["invalid"]))
    print(f"{r['class']:<15} | {r['count']:<6} | {fmt_str:<8} | {mode_str:<15} | {r['min_dim']:<11} | {r['max_dim']:<11} | {inv_str:<7}")
print("=" * 95)

