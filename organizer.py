"""
ECG Dataset Organizer
=====================
Moves downloaded ECG images from /downloads into the correct
dataset folder, renames them, and logs to metadata.csv.

Workflow:
  1. Generate ECG image using prompt_generator.py
  2. Download the image into the /downloads folder
  3. Run this script: python organizer.py
  4. Answer 3 questions (generator / condition / prompt ID)
  5. Done — file renamed, moved, logged.
"""

import csv
import os
import shutil
from datetime import datetime

# ─── CONFIG ───────────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DOWNLOADS_DIR  = os.path.join(BASE_DIR, "downloads")
DATASET_DIR    = os.path.join(BASE_DIR, "dataset")
SYNTHETIC_DIR  = os.path.join(DATASET_DIR, "synthetic")
METADATA_PATH  = os.path.join(BASE_DIR, "metadata", "metadata.csv")

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}

METADATA_FIELDS = [
    "image_id",
    "prompt_id",
    "generator",
    "generator_code",
    "condition",
    "condition_code",
    "filename",
    "folder_path",
    "date_collected",
    "status",
]

GENERATORS = {
    "1": {"name": "Gemini",     "code": "GEM", "folder": "gemini"},
    "2": {"name": "ChatGPT",    "code": "GPT", "folder": "gpt"},
    "3": {"name": "Claude",     "code": "CLU", "folder": "claude"},
    "4": {"name": "NanoBanana", "code": "NAN", "folder": "nanobanana"},
}

CONDITIONS = {
    "1": {"name": "Normal Sinus Rhythm",    "code": "NSR"},
    "2": {"name": "Atrial Fibrillation",    "code": "AFIB"},
    "3": {"name": "Myocardial Infarction",  "code": "MI"},
    "4": {"name": "Ventricular Tachycardia","code": "TACHY"},
    "5": {"name": "Sinus Bradycardia",      "code": "BRADY"},
}

# ─── SETUP ────────────────────────────────────────────────────────────────────

def ensure_structure():
    """Create all required directories if they don't exist."""
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(METADATA_PATH), exist_ok=True)
    os.makedirs(os.path.join(DATASET_DIR, "real"), exist_ok=True)
    for gen in GENERATORS.values():
        os.makedirs(os.path.join(SYNTHETIC_DIR, gen["folder"]), exist_ok=True)


def init_metadata():
    """Create metadata.csv with headers if it doesn't exist."""
    if not os.path.exists(METADATA_PATH):
        with open(METADATA_PATH, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=METADATA_FIELDS)
            writer.writeheader()
        print("[✓] Created metadata.csv")

# ─── HELPERS ──────────────────────────────────────────────────────────────────

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def divider(char="=", width=62):
    print(char * width)

def get_downloads():
    """Return list of image files sitting in /downloads."""
    if not os.path.isdir(DOWNLOADS_DIR):
        return []
    return [
        f for f in os.listdir(DOWNLOADS_DIR)
        if os.path.splitext(f)[1].lower() in IMAGE_EXTS
    ]

def get_next_counter(gen_code, cond_code, folder_path):
    """
    Find the highest existing counter for gen+condition combo
    and return next value.
    """
    prefix = f"{gen_code}_{cond_code}_"
    if not os.path.isdir(folder_path):
        return 1

    existing = [
        f for f in os.listdir(folder_path)
        if f.startswith(prefix)
    ]

    if not existing:
        return 1

    counters = []
    for fname in existing:
        try:
            stem = os.path.splitext(fname)[0]           # GEM_NSR_0003
            num  = stem.replace(prefix, "", 1)          # 0003
            counters.append(int(num))
        except ValueError:
            pass

    return (max(counters) + 1) if counters else 1

def append_metadata(row):
    with open(METADATA_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=METADATA_FIELDS)
        writer.writerow(row)

def select_menu(title, options_dict):
    """Generic numbered menu selector. Returns selected value dict."""
    print(f"\n  {title}\n")
    for key, data in options_dict.items():
        code = data.get("code", "")
        print(f"    {key}. {data['name']}  [{code}]")
    while True:
        choice = input("\n  Enter number: ").strip()
        if choice in options_dict:
            return options_dict[choice]
        print("  [!] Invalid choice. Try again.")

# ─── CORE ─────────────────────────────────────────────────────────────────────

def process_batch(files, generator, condition, prompt_id):
    """
    Rename + move a list of files.
    All files assumed to be same generator + condition.
    Returns count of successfully processed files.
    """
    gen_code  = generator["code"]
    gen_name  = generator["name"]
    gen_folder= generator["folder"]
    cond_code = condition["code"]
    cond_name = condition["name"]

    target_dir = os.path.join(SYNTHETIC_DIR, gen_folder)
    counter    = get_next_counter(gen_code, cond_code, target_dir)
    processed  = 0

    print()
    divider("-")
    print(f"  Moving files → dataset/synthetic/{gen_folder}/")
    divider("-")

    for filename in files:
        ext          = os.path.splitext(filename)[1].lower()
        new_filename = f"{gen_code}_{cond_code}_{str(counter).zfill(4)}{ext}"
        image_id     = f"IMG_{gen_code}_{cond_code}_{str(counter).zfill(4)}"

        src = os.path.join(DOWNLOADS_DIR, filename)
        dst = os.path.join(target_dir, new_filename)

        try:
            shutil.move(src, dst)

            append_metadata({
                "image_id":       image_id,
                "prompt_id":      prompt_id if prompt_id else "UNKNOWN",
                "generator":      gen_name,
                "generator_code": gen_code,
                "condition":      cond_name,
                "condition_code": cond_code,
                "filename":       new_filename,
                "folder_path":    os.path.join("dataset", "synthetic", gen_folder),
                "date_collected": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "status":         "collected",
            })

            print(f"  [✓]  {filename:<35} →  {new_filename}")
            counter   += 1
            processed += 1

        except Exception as e:
            print(f"  [✗]  {filename}  →  ERROR: {e}")

    return processed

# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    clear()
    divider()
    print("  ECG DATASET ORGANIZER")
    divider()

    ensure_structure()
    init_metadata()

    files = get_downloads()

    if not files:
        print(f"\n  [!] No images found in /downloads")
        print(f"\n      Put your generated ECG images here first:")
        print(f"      {DOWNLOADS_DIR}")
        print()
        input("  Press Enter to exit...")
        return

    print(f"\n  Found {len(files)} image(s) in /downloads:\n")
    for f in files:
        size_kb = os.path.getsize(os.path.join(DOWNLOADS_DIR, f)) // 1024
        print(f"    • {f}  ({size_kb} KB)")

    # ── Batch or one-by-one ──────────────────────────────────────────────────
    if len(files) > 1:
        print(f"\n  Are all {len(files)} images from the SAME generator and condition?")
        print("    1. Yes — process all together (faster)")
        print("    2. No  — process one by one")
        while True:
            batch_choice = input("\n  Enter 1 or 2: ").strip()
            if batch_choice in ["1", "2"]:
                break
            print("  [!] Enter 1 or 2.")
        batch_mode = (batch_choice == "1")
    else:
        batch_mode = True

    # ── Batch mode ───────────────────────────────────────────────────────────
    if batch_mode:
        generator = select_menu("Select generator:", GENERATORS)
        condition = select_menu("Select condition:", CONDITIONS)
        prompt_id = input("\n  Enter Prompt ID from prompt_generator.py (or press Enter to skip): ").strip()

        processed = process_batch(files, generator, condition, prompt_id)

        print()
        divider()
        print(f"  [✓] Done.  {processed}/{len(files)} image(s) organized and logged.")
        divider()

    # ── One-by-one mode ──────────────────────────────────────────────────────
    else:
        total = 0
        for i, filename in enumerate(files, start=1):
            print()
            divider()
            print(f"  File {i}/{len(files)}: {filename}")
            divider()

            generator = select_menu("Select generator:", GENERATORS)
            condition = select_menu("Select condition:", CONDITIONS)
            prompt_id = input("\n  Enter Prompt ID (or Enter to skip): ").strip()

            total += process_batch([filename], generator, condition, prompt_id)

        print()
        divider()
        print(f"  [✓] Done.  {total}/{len(files)} image(s) organized and logged.")
        divider()

    print()
    print(f"  Metadata saved → {METADATA_PATH}")
    print()
    input("  Press Enter to exit...")

if __name__ == "__main__":
    main()