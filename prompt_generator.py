"""
ECG Prompt Generator
====================
Generates structured prompts for ECG image generation.
Use: python prompt_generator.py
"""

import csv
import os
from datetime import datetime

# ─── CONDITIONS ───────────────────────────────────────────────────────────────

CONDITIONS = {
    "NSR": {
        "name": "Normal Sinus Rhythm",
        "prompts": [
            (
                "A realistic 12-lead ECG showing normal sinus rhythm. "
                "Regular upright P waves before every QRS complex in lead II, PR interval 0.16 seconds, "
                "narrow QRS duration under 0.12 seconds, heart rate 72 bpm, regular RR intervals. "
                "Standard clinical format: black waveforms on light pink ECG grid paper with 1mm small squares "
                "and 5mm large squares, 25mm/s paper speed, 10mm/mV gain. "
                "All 12 leads labeled: I, II, III, aVR, aVL, aVF, V1-V6. "
                "Hospital cardiology department header, professional diagnostic quality."
            ),
            (
                "Medical-grade 12-lead electrocardiogram displaying healthy normal sinus rhythm. "
                "Clear distinct P waves, normal QRS morphology with upright T waves, no ST deviation, "
                "heart rate 65 bpm. Black ink waveforms on white graph paper with orange ECG grid. "
                "Rhythm strip at the bottom showing lead II. Patient info placeholder at top. "
                "Clinical cardiology report aesthetic, high resolution."
            ),
            (
                "Realistic ECG printout showing normal sinus rhythm at 80 bpm. "
                "Well-defined P-QRS-T complexes visible in all leads, normal cardiac axis, "
                "no ectopic beats, no conduction abnormalities. "
                "Standard 12-lead layout on cream-colored ECG paper with red grid lines. "
                "Lead labels printed clearly, professional hospital format."
            ),
        ],
    },
    "AFIB": {
        "name": "Atrial Fibrillation",
        "prompts": [
            (
                "A realistic 12-lead ECG showing atrial fibrillation. "
                "Completely absent P waves replaced by irregular fibrillatory baseline (f waves) at 350-500 bpm atrial activity. "
                "Irregularly irregular RR intervals, ventricular rate approximately 90 bpm, narrow QRS complexes. "
                "Standard clinical format: black waveforms on light pink ECG grid, 25mm/s, all 12 leads labeled. "
                "Professional cardiology diagnostic quality."
            ),
            (
                "Medical ECG strip displaying atrial fibrillation with controlled ventricular response. "
                "Chaotic undulating baseline between QRS complexes, no identifiable P waves, "
                "completely irregular rhythm at 85 bpm, normal QRS width. "
                "Black ink on standard ECG graph paper, all 12 leads visible, hospital cardiology format."
            ),
            (
                "High resolution 12-lead electrocardiogram showing atrial fibrillation with rapid ventricular response. "
                "Fine fibrillatory baseline, no distinct P waves, irregularly irregular ventricular rhythm at 120 bpm. "
                "Narrow QRS complexes throughout. ECG grid paper standard format, "
                "all leads I II III aVR aVL aVF V1-V6 clearly labeled, clinical diagnostic quality."
            ),
        ],
    },
    "MI": {
        "name": "Myocardial Infarction",
        "prompts": [
            (
                "A realistic 12-lead ECG showing acute anterior ST-elevation myocardial infarction (STEMI). "
                "Marked ST elevation in leads V1, V2, V3, V4 indicating anterior wall ischemia. "
                "Reciprocal ST depression in inferior leads II, III, aVF. "
                "Hyperacute T waves, early pathological Q waves forming in V1-V3. "
                "Black waveforms on standard ECG grid paper, all 12 leads labeled, emergency cardiology format."
            ),
            (
                "Medical ECG displaying inferior myocardial infarction. "
                "ST elevation in leads II, III, and aVF greater than 2mm. "
                "Reciprocal ST depression in leads I and aVL. "
                "Developing Q waves in inferior leads, upright T waves in affected leads indicating acute phase. "
                "Standard 12-lead clinical format, black ink on ECG grid, professional cardiology diagnostic quality."
            ),
            (
                "Realistic 12-lead ECG showing evolving myocardial infarction. "
                "Pathological Q waves (wider than 0.04 seconds, deeper than 25% of R wave) in leads V1-V4. "
                "T wave inversions in anterior leads. ST segment abnormalities. "
                "Classic ischemic ECG pattern visible across precordial leads. "
                "All 12 leads labeled, standard paper speed and gain, high resolution clinical quality."
            ),
        ],
    },
    "TACHY": {
        "name": "Ventricular Tachycardia",
        "prompts": [
            (
                "A realistic 12-lead ECG showing ventricular tachycardia. "
                "Wide bizarre QRS complexes greater than 0.14 seconds, regular rhythm at 180 bpm. "
                "AV dissociation visible with independent P waves marching through at slower rate. "
                "Left bundle branch morphology pattern, extreme axis deviation. "
                "Black waveforms on standard ECG grid paper, all 12 leads labeled, emergency cardiology format."
            ),
            (
                "Medical ECG displaying sustained monomorphic ventricular tachycardia at 160 bpm. "
                "Broad abnormal QRS complexes, regular RR intervals, no preceding P waves visible. "
                "Concordance pattern in precordial leads V1-V6. "
                "Standard 12-lead clinical format, black ink on light pink ECG grid, professional diagnostic quality."
            ),
            (
                "High resolution 12-lead ECG showing ventricular tachycardia. "
                "Rapidly repeating wide complex tachycardia at 200 bpm, dissociated P waves visible between QRS in some leads. "
                "Fusion beats and capture beats present. "
                "Standard ECG paper format, all leads I II III aVR aVL aVF V1-V6 clearly labeled, clinical quality."
            ),
        ],
    },
    "BRADY": {
        "name": "Sinus Bradycardia",
        "prompts": [
            (
                "A realistic 12-lead ECG showing sinus bradycardia. "
                "Regular upright P waves before every QRS complex, normal PR interval 0.18 seconds, "
                "narrow normal QRS complexes, heart rate 42 bpm with widely spaced RR intervals. "
                "No other abnormalities. Black waveforms on standard ECG grid paper, all 12 leads labeled, "
                "clinical cardiology professional format."
            ),
            (
                "Medical ECG strip displaying marked sinus bradycardia at 38 bpm. "
                "Normal P wave morphology, normal 1:1 AV conduction, prolonged RR intervals, "
                "normal QRS morphology and T waves. "
                "Standard 12-lead clinical format, black ink on ECG grid paper, hospital cardiology aesthetic."
            ),
            (
                "High resolution 12-lead electrocardiogram showing sinus bradycardia at 50 bpm. "
                "Slow regular rhythm with clearly identifiable normal sinus P waves before each QRS. "
                "Normal conduction intervals, no ST changes, no ectopic activity. "
                "All 12 leads visible and labeled, clinical diagnostic quality, standard paper speed and gain."
            ),
        ],
    },
}

GENERATORS = ["Gemini", "ChatGPT", "Claude", "NanoBanana"]

# ─── HELPERS ──────────────────────────────────────────────────────────────────

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def divider(char="=", width=62):
    print(char * width)

def get_base_dir():
    return os.path.dirname(os.path.abspath(__file__))

# ─── EXPORT ───────────────────────────────────────────────────────────────────

def export_prompts_csv():
    base_dir = get_base_dir()
    prompts_dir = os.path.join(base_dir, "prompts")
    os.makedirs(prompts_dir, exist_ok=True)
    output_path = os.path.join(prompts_dir, "prompts.csv")

    rows = []
    global_idx = 1
    for code, data in CONDITIONS.items():
        for variant_num, prompt_text in enumerate(data["prompts"], start=1):
            rows.append({
                "prompt_id":      f"PROMPT_{code}_{str(global_idx).zfill(3)}",
                "condition_code": code,
                "condition_name": data["name"],
                "variant":        variant_num,
                "prompt_text":    prompt_text,
                "created":        datetime.now().strftime("%Y-%m-%d"),
            })
            global_idx += 1

    fieldnames = ["prompt_id", "condition_code", "condition_name", "variant", "prompt_text", "created"]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n[✓] Exported {len(rows)} prompts → {output_path}")

# ─── INTERACTIVE COPY-PASTE MODE ─────────────────────────────────────────────

def copy_paste_mode():
    divider()
    print("  ECG PROMPT GENERATOR — COPY-PASTE MODE")
    divider()

    # Select condition
    condition_keys = list(CONDITIONS.keys())
    print("\n  Select condition:\n")
    for i, (code, data) in enumerate(CONDITIONS.items(), start=1):
        print(f"    {i}. {data['name']}  [{code}]")

    while True:
        try:
            choice = int(input("\n  Enter number: ").strip()) - 1
            if 0 <= choice < len(condition_keys):
                break
            print("  [!] Invalid. Try again.")
        except ValueError:
            print("  [!] Enter a number.")

    selected_code = condition_keys[choice]
    selected = CONDITIONS[selected_code]

    # Select variant
    print(f"\n  Variants for {selected['name']}:\n")
    for i, prompt in enumerate(selected["prompts"], start=1):
        preview = prompt[:90].replace("\n", " ") + "..."
        print(f"    {i}. {preview}")

    while True:
        try:
            variant = int(input("\n  Enter variant number: ").strip()) - 1
            if 0 <= variant < len(selected["prompts"]):
                break
            print("  [!] Invalid.")
        except ValueError:
            print("  [!] Enter a number.")

    prompt_id = f"PROMPT_{selected_code}_{str(variant + 1).zfill(3)}"
    prompt_text = selected["prompts"][variant]

    # ─────────────────────────────────────────────────────────────
    # Write to file
    # ─────────────────────────────────────────────────────────────
    base_dir = get_base_dir()
    prompts_dir = os.path.join(base_dir, "prompts")
    os.makedirs(prompts_dir, exist_ok=True)

    output_path = os.path.join(prompts_dir, f"{prompt_id}.txt")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(prompt_text)

    # ─────────────────────────────────────────────────────────────
    # Open automatically
    # ─────────────────────────────────────────────────────────────
    import subprocess
    import sys

    try:
        if sys.platform == "win32":
            os.startfile(output_path)

        elif sys.platform == "darwin":
            subprocess.run(["open", output_path], check=False)

        else:
            subprocess.run(["xdg-open", output_path], check=False)

    except Exception as e:
        print(f"[!] Could not auto-open file: {e}")

    # ─────────────────────────────────────────────────────────────
    # Output summary
    # ─────────────────────────────────────────────────────────────
    divider()
    print(f"  ▼  PROMPT SAVED & OPENED: {prompt_id}.txt  ▼")
    divider()
    print(f"  File location: {output_path}")
    print(f"  Copy the full text from the opened file.")
    divider()
    print(f"  Prompt ID  : {prompt_id}")
    print(f"  Condition  : {selected['name']} ({selected_code})")
    print(f"  Variant    : {variant + 1}")
    divider()
    print()
    print("  [TIP] Note the Prompt ID — you will need it in organizer.py")
    print()

    return prompt_id, selected_code

# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    clear()
    divider()
    print("  ECG SYNTHETIC DATA — PROMPT GENERATOR")
    divider()
    print()
    print("  1. Get a prompt to copy-paste (for generation sessions)")
    print("  2. Export ALL prompts to prompts.csv")
    print("  3. Both")
    print()

    while True:
        try:
            opt = int(input("  Select option [1/2/3]: ").strip())
            if opt in [1, 2, 3]:
                break
            print("  [!] Enter 1, 2, or 3.")
        except ValueError:
            print("  [!] Enter a number.")

    if opt in [2, 3]:
        export_prompts_csv()

    if opt in [1, 3]:
        copy_paste_mode()

    input("\n  Press Enter to exit...")

if __name__ == "__main__":
    main()