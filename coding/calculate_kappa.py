"""
calculate_kappa.py
==================
Calculates all intercoder reliability comparisons:

  1. Researcher vs Second Coder  — human-human kappa (activity + theme, n=30)
  2. Researcher vs LLM           — human-LLM kappa (activity n=220, topic n=~77)
  3. Second Coder vs LLM         — independent human-LLM kappa (activity + theme, n=30)

Run AFTER:
  - You have hand-coded validation_sample_A.csv (hand_activity, hand_topic, hand_orientation)
  - Second coder has filled in second_coder_sheet.xlsx (ACTIVITY, THEME)
  - llm_activity.py has been run on validation_sample_A.csv
  - llm_topic_test.py has been run on exchange posts from validation_sample_A.csv

Inputs:
  RESEARCHER_CSV  — your hand-coded validation sample
  LLM_ACTIVITY_CSV — LLM activity results on the validation sample
  LLM_TOPIC_CSV   — LLM topic results on exchange posts
  SECOND_CODER_XLS — second coder's completed Excel sheet
"""

import csv
import openpyxl

RESEARCHER_CSV   = "/Users/mary-annealejandro/Downloads/Coding_1113 - Validation Coding.csv"
LLM_ACTIVITY_CSV = "/Users/mary-annealejandro/Downloads/classifier_activity_validation.csv"
LLM_TOPIC_CSV    = "/Users/mary-annealejandro/Downloads/llm_topic_results.csv"
SECOND_CODER_CSV       = "/Users/mary-annealejandro/Downloads/second_coder_sheet.xlsx - Coding Sheet.csv"
SECOND_CODER_EXTRA_CSV = "/Users/mary-annealejandro/Downloads/second_coder_sheet.xlsx - Coding Sheet Extra.csv"

# topic number → theme mapping
TOPIC_TO_THEME = {
    '1': 'gameplay', '2': 'gameplay',
    '3': 'collecting', '6': 'collecting', '11': 'collecting',
    '12': 'collecting', '13': 'collecting',
    '4': 'market', '5': 'market', '7': 'market',
    '8': 'market', '9': 'market', '10': 'market',
}

def cohen_kappa(y1, y2):
    """Cohen's kappa between two label lists."""
    assert len(y1) == len(y2), "Lists must be same length"
    n = len(y1)
    if n == 0:
        return None
    labels = sorted(set(y1) | set(y2))
    po = sum(a == b for a, b in zip(y1, y2)) / n
    pe = sum((y1.count(l) / n) * (y2.count(l) / n) for l in labels)
    if pe >= 1.0:
        return 1.0
    return round((po - pe) / (1 - pe), 3)

def interpret(k):
    if k is None: return "N/A"
    if k >= 0.80: return "almost perfect"
    if k >= 0.60: return "substantial"
    if k >= 0.40: return "moderate"
    if k >= 0.20: return "fair"
    return "slight"

def load_csv(path):
    with open(path, encoding='utf-8') as f:
        return {r['post_id']: r for r in csv.DictReader(f)}

def load_second_coder(path):
    data = {}
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            pid = r.get('post_id', '').strip()
            if pid:
                data[pid] = {
                    'activity': str(r.get('ACTIVITY', '') or '').strip().lower(),
                    'theme':    str(r.get('THEME', '') or '').strip().lower(),
                }
    return data

def normalize(label):
    return str(label or '').strip().lower()

def topic_to_theme(topic_key):
    """Extract theme from LLM top topic key like '4_card_value'."""
    num = str(topic_key).split('_')[0]
    return TOPIC_TO_THEME.get(num, 'unclear')

def print_comparison(title, pairs, label_name='activity'):
    filtered = [(a, b) for a, b in pairs if a and b]
    if not filtered:
        print(f"  {title}: no data")
        return
    y1, y2 = zip(*filtered)
    k = cohen_kappa(list(y1), list(y2))
    po = sum(a == b for a, b in filtered) / len(filtered)
    print(f"  {title}")
    print(f"    n={len(filtered)}, agreement={po:.1%}, kappa={k} ({interpret(k)})")
    # per-label
    labels = sorted(set(y1) | set(y2))
    for lbl in labels:
        n_ref = y1.count(lbl)
        n_cmp = y2.count(lbl)
        agree = sum(1 for a, b in filtered if a == lbl and b == lbl)
        print(f"    {lbl:15s}: ref={n_ref}, cmp={n_cmp}, agree={agree}")
    print()

def main():
    print("Loading data...")

    try:
        researcher = load_csv(RESEARCHER_CSV)
    except FileNotFoundError:
        print(f"ERROR: {RESEARCHER_CSV} not found. Hand-code it first.")
        return

    try:
        llm_activity = load_csv(LLM_ACTIVITY_CSV)
    except FileNotFoundError:
        print(f"ERROR: {LLM_ACTIVITY_CSV} not found. Run llm_activity.py first.")
        return

    try:
        llm_topic = load_csv(LLM_TOPIC_CSV)
    except FileNotFoundError:
        print(f"WARNING: {LLM_TOPIC_CSV} not found. Topic kappa will be skipped.")
        llm_topic = {}

    try:
        second_coder = load_second_coder(SECOND_CODER_CSV)
        try:
            second_coder.update(load_second_coder(SECOND_CODER_EXTRA_CSV))
        except FileNotFoundError:
            pass
    except FileNotFoundError:
        print(f"WARNING: {SECOND_CODER_CSV} not found. Second coder kappas will be skipped.")
        second_coder = {}

    print(f"  Researcher codes: {len(researcher)} posts")
    print(f"  LLM activity results: {len(llm_activity)} posts")
    print(f"  LLM topic results: {len(llm_topic)} posts")
    print(f"  Second coder codes: {len(second_coder)} posts")
    print()

    # ── 1. Researcher vs LLM — activity ──────────────────────────────────
    print("=" * 60)
    print("1. RESEARCHER vs LLM")
    print("=" * 60)

    act_pairs = []
    for pid, r in researcher.items():
        hand = normalize(r.get('hand_activity'))
        llm  = normalize(llm_activity.get(pid, {}).get('classifier_activity'))
        if hand and llm:
            act_pairs.append((hand, llm))

    print_comparison("Activity (exchange/publish/doesnt_fit/other)", act_pairs)

    # topic kappa — exchange posts only
    topic_pairs = []
    orient_pairs = []
    for pid, r in researcher.items():
        if normalize(r.get('hand_activity')) != 'exchange':
            continue
        hand_topic = normalize(r.get('hand_topic', ''))
        llm_top    = normalize(llm_topic.get(pid, {}).get('llm_top_topic', ''))
        # extract topic number from hand_topic (e.g. "4" or "4_card_value")
        hand_num = hand_topic.split('_')[0].strip()
        llm_num  = llm_top.split('_')[0].strip()
        if hand_num and llm_num:
            topic_pairs.append((hand_num, llm_num))

        hand_orient = normalize(r.get('hand_orientation', ''))
        llm_orient  = normalize(llm_topic.get(pid, {}).get('llm_orient', ''))
        if hand_orient and llm_orient:
            orient_pairs.append((hand_orient, llm_orient))

    print_comparison("Topic — top topic number (exchange posts only)", topic_pairs, 'topic')

    print_comparison("Orientation/Theme (gameplay/collecting/market)", orient_pairs, 'orientation')

    # ── 2. Researcher vs Second Coder ─────────────────────────────────────
    print("=" * 60)
    print("2. RESEARCHER vs SECOND CODER")
    print("=" * 60)

    sc_act_pairs   = []
    sc_theme_pairs = []

    for pid, sc in second_coder.items():
        r = researcher.get(pid, {})
        hand_act = normalize(r.get('hand_activity'))
        sc_act   = normalize(sc.get('activity'))
        if hand_act and sc_act:
            sc_act_pairs.append((hand_act, sc_act))

        if hand_act == 'exchange':
            hand_orient = normalize(r.get('hand_orientation'))
            sc_theme    = normalize(sc.get('theme'))
            if hand_orient and sc_theme:
                sc_theme_pairs.append((hand_orient, sc_theme))

    print_comparison("Activity", sc_act_pairs)
    print_comparison("Orientation (exchange posts only)", sc_theme_pairs, 'theme')

    # ── 3. Second Coder vs LLM ────────────────────────────────────────────
    print("=" * 60)
    print("3. SECOND CODER vs LLM")
    print("=" * 60)

    sc_llm_act_pairs   = []
    sc_llm_theme_pairs = []

    for pid, sc in second_coder.items():
        sc_act  = normalize(sc.get('activity'))
        llm_act = normalize(llm_activity.get(pid, {}).get('classifier_activity'))
        if sc_act and llm_act:
            sc_llm_act_pairs.append((sc_act, llm_act))

        if sc_act == 'exchange':
            sc_theme   = normalize(sc.get('theme'))
            llm_orient = normalize(llm_topic.get(pid, {}).get('llm_orient', ''))
            if not llm_orient:
                # derive from top topic
                llm_top = normalize(llm_topic.get(pid, {}).get('llm_top_topic', ''))
                llm_orient = topic_to_theme(llm_top)
            if sc_theme and llm_orient:
                sc_llm_theme_pairs.append((sc_theme, llm_orient))

    print_comparison("Activity", sc_llm_act_pairs)
    print_comparison("Orientation (exchange posts only)", sc_llm_theme_pairs, 'theme')

    print("=" * 60)
    print("Benchmarks (Landis & Koch 1977):")
    print("  0.81-1.00 = almost perfect")
    print("  0.61-0.80 = substantial")
    print("  0.41-0.60 = moderate")
    print("  0.21-0.40 = fair")
    print("  0.00-0.20 = slight")

if __name__ == "__main__":
    main()
