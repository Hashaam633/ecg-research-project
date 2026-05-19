import streamlit as st
import pandas as pd
import shutil
import csv
from datetime import datetime
from pathlib import Path

# ─── CONFIG ───────────────────────────────────────────────────────────────────

# ─── CONFIG ───────────────────────────────────────────────────────────────────

# If app.py is in the root folder, .parent is your project root!
BASE_DIR      = Path(__file__).parent.resolve()

SYNTHETIC_DIR = BASE_DIR / "dataset" / "synthetic"
BAD_DIR       = BASE_DIR / "dataset" / "bad_samples"
METADATA_PATH = BASE_DIR / "metadata" / "metadata.csv"
PROMPTS_PATH  = BASE_DIR / "prompts" / "prompts.csv"

WIN_DOWNLOADS = Path.home() / "Downloads"
PROJ_DOWNLOADS= BASE_DIR / "downloads"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}

# Aligned completely with organizer.py ('NAN')
GENERATORS = {
    "Gemini":     {"code": "GEM",  "folder": "gemini"},
    "ChatGPT":    {"code": "GPT",  "folder": "gpt"},
    "Claude":     {"code": "CLU",  "folder": "claude"},
    "NanoBanana": {"code": "NAN",  "folder": "nanobanana"},
}

# Aligned completely with organizer.py codes
CONDITIONS = {
    "Normal Sinus Rhythm":     {"code": "NSR"},
    "Atrial Fibrillation":     {"code": "AFIB"},
    "Myocardial Infarction":   {"code": "MI"},
    "Ventricular Tachycardia": {"code": "TACHY"},
    "Sinus Bradycardia":       {"code": "BRADY"},
}

METADATA_FIELDS = [
    "image_id", "prompt_id", "generator", "generator_code",
    "condition", "condition_code", "filename", "folder_path",
    "date_collected", "status",
]

# ─── HELPERS ──────────────────────────────────────────────────────────────────

def ensure_dirs():
    for d in [PROJ_DOWNLOADS, BAD_DIR, BASE_DIR / "metadata", BASE_DIR / "prompts"]:
        d.mkdir(parents=True, exist_ok=True)
    for gen in GENERATORS.values():
        (SYNTHETIC_DIR / gen["folder"]).mkdir(parents=True, exist_ok=True)

def init_metadata():
    if not METADATA_PATH.exists():
        with open(METADATA_PATH, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=METADATA_FIELDS).writeheader()

def load_metadata():
    if not METADATA_PATH.exists():
        return pd.DataFrame(columns=METADATA_FIELDS)
    try:
        return pd.read_csv(METADATA_PATH)
    except Exception:
        return pd.DataFrame(columns=METADATA_FIELDS)

def load_prompts():
    if not PROMPTS_PATH.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(PROMPTS_PATH)
    except Exception:
        return pd.DataFrame()

def get_images(folder: Path):
    if not folder.exists():
        return []
    return [f.name for f in sorted(folder.iterdir())
            if f.suffix.lower() in IMAGE_EXTS]

def get_next_counter(gen_code, cond_code, folder: Path):
    prefix = f"{gen_code}_{cond_code}_"
    counters = []
    if folder.exists():
        for f in folder.iterdir():
            if f.name.startswith(prefix):
                try:
                    # Extracts numeric counter out of format GEM_NSR_0001.png
                    stem_val = f.stem
                    num_str = stem_val.replace(prefix, "", 1)
                    counters.append(int(num_str))
                except ValueError:
                    pass
    return max(counters) + 1 if counters else 1

def process_files(filenames, source_dir, generator, condition, prompt_id):
    gen_code   = GENERATORS[generator]["code"]
    gen_folder = GENERATORS[generator]["folder"]
    cond_code  = CONDITIONS[condition]["code"]
    target_dir = SYNTHETIC_DIR / gen_folder
    counter    = get_next_counter(gen_code, cond_code, target_dir)
    results    = []

    for name in filenames:
        src = source_dir / name
        ext = src.suffix.lower()
        new_name = f"{gen_code}_{cond_code}_{str(counter).zfill(4)}{ext}"
        dst      = target_dir / new_name
        image_id = f"IMG_{gen_code}_{cond_code}_{str(counter).zfill(4)}"
        try:
            # Atomic operation sequence: Move/Copy first, log, then clean source
            shutil.copy2(src, dst)
            with open(METADATA_PATH, "a", newline="", encoding="utf-8") as mf:
                csv.DictWriter(mf, fieldnames=METADATA_FIELDS).writerow({
                    "image_id":       image_id,
                    "prompt_id":      prompt_id or "UNKNOWN",
                    "generator":      generator,
                    "generator_code": gen_code,
                    "condition":      condition,
                    "condition_code": cond_code,
                    "filename":       new_name,
                    "folder_path":    str(Path("dataset") / "synthetic" / gen_folder),
                    "date_collected": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "status":         "collected",
                })
            src.unlink()
            results.append(("✅", name, new_name))
            counter += 1
        except Exception as e:
            results.append(("❌", name, str(e)))

    return results

def move_to_bad(filename, source_dir):
    src = source_dir / filename
    dst = BAD_DIR / filename
    try:
        shutil.move(str(src), str(dst))
        return True
    except Exception:
        return False

# ─── INIT ─────────────────────────────────────────────────────────────────────

ensure_dirs()
init_metadata()

st.set_page_config(
    page_title="ECG Dataset Pipeline",
    page_icon="🫀",
    layout="wide"
)

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🫀 ECG Pipeline")
    st.divider()

    source_choice = st.radio(
        "Downloads Source",
        ["Project /downloads", "Windows Downloads folder"],
        help="Where do you drop generated images?"
    )
    DOWNLOADS_DIR = PROJ_DOWNLOADS if source_choice == "Project /downloads" else WIN_DOWNLOADS

    st.divider()
    st.caption(f"Project root: `{BASE_DIR}`")
    st.caption(f"Downloads: `{DOWNLOADS_DIR}`")

    meta = load_metadata()
    st.divider()
    st.metric("Total Collected", len(meta))
    if not meta.empty and "generator" in meta.columns:
        st.metric("Generators Used", meta["generator"].nunique())
        st.metric("Conditions Covered", meta["condition"].nunique())

# ─── TABS ─────────────────────────────────────────────────────────────────────

tab1, tab2, tab3 = st.tabs(["📋 Prompts", "📂 Organizer", "📊 Dataset"])

# ══════════════════════════════════════════════════════
# TAB 1 — PROMPTS
# ══════════════════════════════════════════════════════

with tab1:
    st.header("Prompt Browser")

    prompts_df = load_prompts()

    if prompts_df.empty:
        st.error("prompts.csv not found or empty. Run prompt_generator.py option 2 first to generate it.")
    else:
        # Corrected columns to match prompt_generator.py output schema
        condition_filter = st.selectbox(
            "Filter by Condition",
            ["All"] + sorted(prompts_df["condition_name"].unique().tolist())
        )

        filtered = prompts_df.copy()
        if condition_filter != "All":
            filtered = filtered[filtered["condition_name"] == condition_filter]

        st.caption(f"Showing {len(filtered)} of {len(prompts_df)} prompts")
        st.divider()

        for _, row in filtered.iterrows():
            with st.expander(f"**{row['prompt_id']}** — {row['condition_name']} | Variant: {row['variant']}"):
                st.text_area(
                    "Full Prompt (select all → copy)",
                    value=row["prompt_text"],
                    height=140,
                    key=f"prompt_{row['prompt_id']}",
                    help="Click inside, Ctrl+A, Ctrl+C"
                )
                st.code(row["prompt_id"], language=None)
                st.caption("↑ Copy this Prompt ID before going to Organizer tab")

# ══════════════════════════════════════════════════════
# TAB 2 — ORGANIZER
# ══════════════════════════════════════════════════════

with tab2:
    st.header("File Organizer")

    images = get_images(DOWNLOADS_DIR)

    if not images:
        st.warning(f"No images found in: `{DOWNLOADS_DIR}`")
        st.info("Drop your downloaded ECG images there, then refresh.")
    else:
        st.success(f"Found **{len(images)}** image(s) in downloads")

        with st.expander("View detected files"):
            for img in images:
                st.text(f"• {img}")

        st.divider()
        col1, col2 = st.columns(2)

        with col1:
            generator = st.selectbox("Generator", list(GENERATORS.keys()))
        with col2:
            condition = st.selectbox("Condition", list(CONDITIONS.keys()))

        prompt_id = st.text_input(
            "Prompt ID",
            placeholder="e.g. PROMPT_NSR_001",
            help="Copy this from the Prompts tab"
        )

        st.divider()

        selected = st.multiselect(
            "Select files to process (leave empty = process ALL)",
            options=images,
            default=[]
        )
        to_process = selected if selected else images

        col_a, col_b = st.columns(2)

        with col_a:
            if st.button("▶ Process Selected", type="primary", use_container_width=True):
                results = process_files(to_process, DOWNLOADS_DIR, generator, condition, prompt_id)

                for status, original, new_name in results:
                    if status == "✅":
                        st.success(f"{status} `{original}` → `{new_name}`")
                    else:
                        st.error(f"{status} `{original}` — {new_name}")

                st.balloons()
                st.date_input # quick interaction anchor
                st.rerun()

        with col_b:
            bad_file = st.selectbox("Move to bad_samples", ["— select —"] + images)
            if st.button("🗑 Mark as Bad Sample", use_container_width=True):
                if bad_file != "— select —":
                    if move_to_bad(bad_file, DOWNLOADS_DIR):
                        st.success(f"Moved `{bad_file}` → /dataset/bad_samples/")
                        st.rerun()
                    else:
                        st.error("Move failed.")

# ══════════════════════════════════════════════════════
# TAB 3 — DATASET
# ══════════════════════════════════════════════════════

with tab3:
    st.header("Dataset Overview")

    meta = load_metadata()

    if meta.empty:
        st.info("No data collected yet. Use the Organizer tab to process files.")
    else:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Images", len(meta))
        col2.metric("Generators", meta["generator"].nunique() if "generator" in meta.columns else 0)
        col3.metric("Conditions", meta["condition"].nunique() if "condition" in meta.columns else 0)
        col4.metric("Bad Samples", len(get_images(BAD_DIR)))

        st.divider()

        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("By Generator")
            gen_counts = meta["generator"].value_counts().reset_index()
            gen_counts.columns = ["Generator", "Count"]
            st.dataframe(gen_counts, use_container_width=True, hide_index=True)

        with col_right:
            st.subheader("By Condition")
            cond_counts = meta["condition"].value_counts().reset_index()
            cond_counts.columns = ["Condition", "Count"]
            st.dataframe(cond_counts, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Breakdown — Generator × Condition")
        if "generator" in meta.columns and "condition" in meta.columns:
            pivot = meta.groupby(["generator", "condition"]).size().unstack(fill_value=0)
            st.dataframe(pivot, use_container_width=True)

        st.divider()
        st.subheader("Full Metadata Log")

        search = st.text_input("Search metadata", placeholder="Type to filter any column...")
        display_meta = meta.copy()
        if search:
            mask = display_meta.apply(
                lambda col: col.astype(str).str.contains(search, case=False)
            ).any(axis=1)
            display_meta = display_meta[mask]

        st.dataframe(display_meta, use_container_width=True, hide_index=True)
        st.caption(f"Showing {len(display_meta)} of {len(meta)} rows")