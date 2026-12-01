"""
llm_activity.py
===============
Classify Reddit posts from r/PokemonTCG into one of four activity types
based on Hektor (2003): exchange / publish / doesnt_fit / other.

Default input: the 550-post hand-coded sample (for validation against
ground-truth activity labels). Change INPUT_CSV / OUTPUT_CSV as needed
for full-corpus runs.
"""

import csv
import json
import time
import openpyxl
import anthropic

def get_client():
    with open('/Users/mary-annealejandro/.config/anthropic/credentials/default.json') as f:
        token = json.load(f)['access_token']
    return anthropic.Anthropic(auth_token=token)

INPUT_XLSX = "/Users/mary-annealejandro/Downloads/validation_sample_A.xlsx"
OUTPUT_CSV = "/Users/mary-annealejandro/Downloads/llm_activity_validation_results.csv"

CODEBOOK = """
You are classifying Reddit posts from r/PokemonTCG into one of four activity types.

ACTIVITY TYPES:

EXCHANGE — the poster is seeking something from the community: an answer, a recommendation,
a valuation, an opinion, or any kind of help. The post has an implicit or explicit question
or request. The poster expects a response that is useful to them personally.
Examples: asking what a card is worth, asking for deck advice, asking if a card is fake,
asking where to buy, asking how the game works, asking for storage recommendations.

PUBLISH — the poster is sharing something without primarily seeking a response.
These are "look at this" posts: showing off a pull, sharing a collection photo, posting
a meme, announcing news, sharing a video link, or expressing an opinion for others to see.
The post is complete in itself — the poster is not waiting for help.
Note: instructional posts (guides, tutorials, tips) are also coded as PUBLISH.
Examples: "Look at my haul!", "Here are my pulls from today", "This is my collection",
sharing a YouTube video, posting a meme.

DOESNT_FIT — the post does not fit the Pokemon TCG hobby context at all, or is a
moderator/admin post, a subreddit announcement, a rules reminder, or clearly off-topic spam.

OTHER — edge cases that do not clearly fit any of the above.

IMPORTANT BOUNDARY:
- A post showing a card and saying "look at this!" = PUBLISH
- A post showing a card and asking "what do you think?" or "is this worth anything?" = EXCHANGE
- When in doubt, ask: is the poster waiting for something useful back? If yes → EXCHANGE.

TRICKY CASES — read carefully:
- A question in the title does NOT automatically mean EXCHANGE. If the main purpose is sharing
  (a pull, a giveaway, a collection, an opinion), it is PUBLISH even if the title is phrased
  as a question. Example: "Does anyone want my code cards?" = PUBLISH (giving something away).
  Example: "Is this average for a booster box?" after showing pulls = PUBLISH (sharing result).
- A post with no question mark can still be EXCHANGE. If the title implies a request or the
  body asks for help, it is EXCHANGE. Example: "Storing cards" with a body asking how to
  store them = EXCHANGE. Example: "Deck for a beginner" asking what deck to buy = EXCHANGE.
- Giveaway and code-sharing posts = PUBLISH, even if phrased as "who wants X?".

OUTPUT FORMAT (JSON only, no other text):
{
  "activity": "exchange",
  "confidence": 0.95,
  "reason": "one sentence"
}

activity must be one of: exchange, publish, doesnt_fit, other
confidence is a float between 0.0 and 1.0
"""

def classify_post(client, title, body):
    text = f"TITLE: {title}"
    if body and body.strip():
        text += f"\n\nBODY: {body[:500]}"  # cap body to keep tokens low

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=128,
        temperature=0,
        system=CODEBOOK,
        messages=[{"role": "user", "content": text}]
    )

    raw = msg.content[0].text.strip()
    start = raw.find('{')
    end   = raw.rfind('}') + 1
    data  = json.loads(raw[start:end])
    return data

def cohen_kappa(y_true, y_pred):
    """Calculate Cohen's kappa manually."""
    labels = sorted(set(y_true) | set(y_pred))
    n = len(y_true)
    # observed agreement
    po = sum(1 for a, b in zip(y_true, y_pred) if a == b) / n
    # expected agreement
    pe = sum(
        (y_true.count(l) / n) * (y_pred.count(l) / n)
        for l in labels
    )
    if pe == 1.0:
        return 1.0
    return (po - pe) / (1 - pe)

def load_validation_xlsx(path):
    wb = openpyxl.load_workbook(path)
    ws = wb['Validation Coding']
    headers = [cell.value for cell in ws[1]]
    posts = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        r = dict(zip(headers, row))
        if r.get('post_id'):
            posts.append(r)
    return posts

def main():
    client = get_client()

    all_posts = load_validation_xlsx(INPUT_XLSX)
    posts = all_posts
    print(f"Classifying {len(posts)} posts from validation sample...")

    results = []
    errors  = []

    for i, post in enumerate(posts):
        pid          = post.get('post_id', '')
        year         = post.get('year', '')
        title        = post.get('title', '')
        body         = post.get('body', '')
        hand_activity = post.get('hand_activity', '')  # ground truth — filled in after you hand-code

        try:
            data       = classify_post(client, title, body)
            llm_act    = data.get('activity', 'other')
            confidence = data.get('confidence', 0.0)
            reason     = data.get('reason', '')

            match = ''
            if hand_activity:
                match = 'yes' if llm_act == hand_activity else 'no'

            results.append({
                'post_id':       pid,
                'year':          year,
                'title':         title[:80],
                'hand_activity': hand_activity,
                'llm_activity':  llm_act,
                'match':         match,
                'confidence':    round(confidence, 2),
                'reason':        reason,
            })
            match_str = f"  match={match}" if match else ''
            print(f"[{i+1:03d}/{len(posts)}] {year} | hand={hand_activity:10s} llm={llm_act:12s}{match_str} | {title[:50]}")

        except Exception as e:
            errors.append((pid, str(e)))
            print(f"[{i+1:03d}/{len(posts)}] ERROR {pid}: {e}")

        time.sleep(0.3)

    # save
    if results:
        fieldnames = ['post_id','year','title','hand_activity','llm_activity','match','confidence','reason']
        with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(results)
        print(f"\nSaved: {OUTPUT_CSV}")

    # accuracy + kappa
    coded = [r for r in results if r['hand_activity']]
    if coded:
        y_true = [r['hand_activity'].strip().lower() for r in coded]
        y_pred = [r['llm_activity'].strip().lower() for r in coded]
        matched = sum(1 for a, b in zip(y_true, y_pred) if a == b)
        acc = matched / len(coded)
        kappa = cohen_kappa(y_true, y_pred)
        print(f"\nResults on {len(coded)} hand-coded posts:")
        print(f"  Accuracy: {matched}/{len(coded)} = {acc:.1%}")
        print(f"  Cohen's kappa: {kappa:.3f}")
        print(f"  Interpretation: ", end="")
        if kappa >= 0.8:
            print("almost perfect (Landis & Koch 1977)")
        elif kappa >= 0.6:
            print("substantial (Landis & Koch 1977)")
        elif kappa >= 0.4:
            print("moderate (Landis & Koch 1977)")
        else:
            print("fair or below (Landis & Koch 1977)")

        # per-label breakdown
        print(f"\nPer-label breakdown:")
        labels = sorted(set(y_true))
        for lbl in labels:
            n_true = y_true.count(lbl)
            correct = sum(1 for a, b in zip(y_true, y_pred) if a == lbl and b == lbl)
            print(f"  {lbl:15s}: n={n_true:3d}, correct={correct:3d} ({correct/n_true:.0%})" if n_true > 0 else f"  {lbl}: n=0")

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for pid, e in errors:
            print(f"  {pid}: {e}")

if __name__ == "__main__":
    main()
