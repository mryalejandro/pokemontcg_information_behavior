"""
activity_classifier_svm_extended.py
=====================================
SVM classifier following Zhao & Mei (2013) four-feature approach.
Fixes applied: WordNet caching, convergence, full corpus mode, correct field names.

Feature types (following Zhao & Mei 2013):
  1. Lexical n-grams     (TF-IDF unigrams + bigrams)
  2. WordNet features    (synonym/hypernym expansion, cached)
  3. POS features        (part-of-speech tag n-grams)
  4. Metadata features   (length, question mark, capitalisation, URL, has body)

Modes:
  python3 activity_classifier_svm_extended.py validate
  python3 activity_classifier_svm_extended.py full_corpus

Outputs:
  validate:    data/results/classifier_activity_validation_svm_extended.csv
  full_corpus: data/results/classifier_activity_fullcorpus_svm_extended.csv
"""

import sys
import csv
import re
import sqlite3
import time
import numpy as np
from nltk.corpus import wordnet
from nltk import pos_tag, word_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.metrics import cohen_kappa_score, classification_report
from scipy.sparse import hstack, csr_matrix

TRAINING_CSV   = "/Volumes/Mary's Passport/thesis_pokemontcg/data/hand_coding/Coding_1113 - coding (4).csv"
VALIDATION_CSV = "/Volumes/Mary's Passport/thesis_pokemontcg/data/hand_coding/Coding_1113 - Validation Coding.csv"
VALIDATION_OUT = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/classifier_activity_validation_svm_extended.csv"
FULLCORPUS_OUT = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/classifier_activity_fullcorpus_svm_extended.csv"
DB_PATH        = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"

LABELS = ['exchange', 'publish', 'doesnt_fit', 'other']


# ── Text helpers ──────────────────────────────────────────────────────────────

def make_text(title, body):
    title = str(title or '').strip()
    body  = str(body  or '').strip()[:500]
    return f"{title} {title} {title} {body}".strip()


# ── Feature extractors ────────────────────────────────────────────────────────

_wn_cache = {}

def get_wordnet_text(text):
    """Expand words with synonyms/hypernyms from WordNet. Cached per token."""
    tokens = word_tokenize(text.lower())
    expanded = list(tokens)
    for token in tokens:
        if token not in _wn_cache:
            extra = []
            for syn in wordnet.synsets(token)[:2]:
                for lemma in syn.lemmas()[:2]:
                    extra.append(lemma.name().replace('_', ' '))
                for hyper in syn.hypernyms()[:1]:
                    for lemma in hyper.lemmas()[:1]:
                        extra.append(lemma.name().replace('_', ' '))
            _wn_cache[token] = extra
        expanded.extend(_wn_cache[token])
    return ' '.join(expanded)


def get_pos_text(text):
    """Return POS tag sequence as string for n-gram extraction."""
    tokens = word_tokenize(text.lower())
    tags = pos_tag(tokens)
    return ' '.join(tag for _, tag in tags)


def get_metadata(title, body):
    """6 metadata features following Zhao & Mei (2013)."""
    text  = f"{title} {body}"
    words = text.split()
    return [
        len(words),
        len(title.split()),
        1 if '?' in title else 0,
        sum(1 for w in words if w and w[0].isupper()),
        1 if re.search(r'https?://', text) else 0,
        1 if str(body).strip() else 0,
    ]


# ── Data loading ──────────────────────────────────────────────────────────────

def load_training_csv():
    rows = []
    with open(TRAINING_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            label = r.get('activity', '').strip().lower()
            if label in LABELS:
                title = str(r.get('title', '') or '')
                body  = str(r.get('body', '') or '')
                rows.append({'title': title, 'body': body,
                             'text': make_text(title, body), 'label': label})
    return rows


def load_validation_csv():
    rows = []
    with open(VALIDATION_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if not r.get('post_id'):
                continue
            title = str(r.get('title', '') or '')
            body  = str(r.get('body', '') or '')
            rows.append({
                'post_id':       r['post_id'],
                'year':          r.get('year', ''),
                'title':         title,
                'body':          body,
                'text':          make_text(title, body),
                'hand_activity': str(r.get('hand_activity', '') or '').strip().lower(),
            })
    return rows


def load_full_corpus():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    rows = con.execute("""
        SELECT id, title, selftext,
               strftime('%Y', datetime(created_utc, 'unixepoch')) AS year
        FROM posts
        WHERE is_clean=1 AND is_megathread=0
        UNION ALL
        SELECT id, title, selftext,
               strftime('%Y', datetime(created_utc, 'unixepoch')) AS year
        FROM posts_extended
        WHERE is_clean=1 AND is_megathread=0
    """).fetchall()
    con.close()
    out = []
    for r in rows:
        title = str(r['title'] or '')
        body  = str(r['selftext'] or '')
        out.append({'post_id': r['id'], 'year': r['year'],
                    'title': title, 'body': body,
                    'text': make_text(title, body)})
    print(f"Loaded {len(out):,} posts from database")
    return out


# ── Feature matrix builder ────────────────────────────────────────────────────

class MultiFeatureBuilder:
    def __init__(self):
        self.lex_vec = TfidfVectorizer(ngram_range=(1,2), max_features=10000,
                                        sublinear_tf=True, min_df=2)
        self.wn_vec  = TfidfVectorizer(ngram_range=(1,2), max_features=5000,
                                        sublinear_tf=True, min_df=2)
        self.pos_vec = TfidfVectorizer(ngram_range=(1,3), max_features=3000,
                                        sublinear_tf=True, min_df=2)

    def _extract(self, rows):
        texts     = [r['text'] for r in rows]
        wn_texts  = [get_wordnet_text(r['text']) for r in rows]
        pos_texts = [get_pos_text(r['text']) for r in rows]
        meta      = csr_matrix([get_metadata(r['title'], r['body'])
                                 for r in rows], dtype=float)
        return texts, wn_texts, pos_texts, meta

    def fit_transform(self, rows):
        texts, wn_texts, pos_texts, meta = self._extract(rows)
        lex = self.lex_vec.fit_transform(texts)
        wn  = self.wn_vec.fit_transform(wn_texts)
        pos = self.pos_vec.fit_transform(pos_texts)
        return hstack([lex, wn, pos, meta])

    def transform(self, rows, batch_size=5000):
        """Transform in batches to avoid memory issues on large corpora."""
        results = []
        for i in range(0, len(rows), batch_size):
            batch = rows[i:i+batch_size]
            texts, wn_texts, pos_texts, meta = self._extract(batch)
            lex = self.lex_vec.transform(texts)
            wn  = self.wn_vec.transform(wn_texts)
            pos = self.pos_vec.transform(pos_texts)
            results.append(hstack([lex, wn, pos, meta]))
            if (i // batch_size) % 10 == 0:
                print(f"  features: {i+len(batch):,} / {len(rows):,}")
        from scipy.sparse import vstack
        return vstack(results)


def interpret_kappa(k):
    if k >= 0.80: return "almost perfect"
    if k >= 0.60: return "substantial"
    if k >= 0.40: return "moderate"
    return "below moderate"


# ── Modes ─────────────────────────────────────────────────────────────────────

def mode_validate():
    print("Loading training data...")
    train_rows = load_training_csv()
    print(f"Training: {len(train_rows)} posts")
    print(f"Labels: { {l: sum(1 for r in train_rows if r['label']==l) for l in LABELS} }")

    print("Building training features (WordNet + POS)...")
    t0 = time.time()
    builder = MultiFeatureBuilder()
    X_train = builder.fit_transform(train_rows)
    y_train = [r['label'] for r in train_rows]
    print(f"  done in {time.time()-t0:.1f}s")

    clf = LinearSVC(C=1.0, class_weight='balanced', random_state=42,
                    max_iter=5000, dual=False)
    clf.fit(X_train, y_train)

    print("Loading and transforming validation data...")
    val_rows = load_validation_csv()
    X_val = builder.transform(val_rows)
    preds = clf.predict(X_val)

    results = []
    for r, pred in zip(val_rows, preds):
        results.append({
            'post_id':             r['post_id'],
            'year':                r['year'],
            'title':               r['title'][:80],
            'hand_activity':       r['hand_activity'],
            'classifier_activity': pred,
            'match': 'yes' if pred == r['hand_activity'] else 'no' if r['hand_activity'] else '',
        })

    with open(VALIDATION_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    print(f"Saved: {VALIDATION_OUT}")

    coded = [r for r in results if r['hand_activity'] in LABELS]
    y_true = [r['hand_activity']        for r in coded]
    y_pred = [r['classifier_activity']  for r in coded]
    acc    = sum(a == b for a, b in zip(y_true, y_pred)) / len(coded)
    kappa  = cohen_kappa_score(y_true, y_pred)

    print(f"\n── SVM extended validation (n={len(coded)}) ──")
    print(f"  Accuracy:      {acc:.1%}")
    print(f"  Cohen's kappa: {kappa:.3f} ({interpret_kappa(kappa)})")
    print()
    print(classification_report(y_true, y_pred, labels=LABELS, zero_division=0))

    print("\n── Comparison ──")
    print(f"  Logistic Regression (TF-IDF only):              κ = 0.718, acc = 77.0%")
    print(f"  SVM (TF-IDF only):                              κ = 0.649, acc = 83.2%")
    print(f"  SVM (TF-IDF + WordNet + POS + metadata) fixed:  κ = {kappa:.3f}, acc = {acc:.1%}")

    return builder, clf


def mode_full_corpus(builder, clf):
    print("\nLoading full corpus from database...")
    corpus = load_full_corpus()

    print("Extracting features (this will take ~45-60 min)...")
    t0 = time.time()
    X_corpus = builder.transform(corpus, batch_size=5000)
    print(f"Feature extraction done in {(time.time()-t0)/60:.1f} min")

    print("Classifying...")
    preds = clf.predict(X_corpus)

    results = []
    for r, pred in zip(corpus, preds):
        results.append({
            'post_id':             r['post_id'],
            'year':                r['year'],
            'title':               r['title'][:80],
            'classifier_activity': pred,
        })

    with open(FULLCORPUS_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    from collections import Counter
    counts = Counter(r['classifier_activity'] for r in results)
    total  = len(results)
    print(f"\nSaved: {FULLCORPUS_OUT}")
    print(f"\nFull corpus activity breakdown ({total:,} posts):")
    for lbl in LABELS:
        n = counts.get(lbl, 0)
        print(f"  {lbl:15s}: {n:7,}  ({n/total:.1%})")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else 'validate'

    if mode == 'validate':
        mode_validate()
    elif mode == 'full_corpus':
        builder, clf = mode_validate()
        mode_full_corpus(builder, clf)
    else:
        print(f"Unknown mode: {mode}. Use validate / full_corpus.")
        sys.exit(1)
