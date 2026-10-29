-- =============================================================
-- r/PokemonTCG Reddit Archive — SQLite Schema
-- Master's Thesis: Online Discourse & Promo Card Prices
-- =============================================================
-- Run once to initialise the database:
--   sqlite3 pokemontcg.db < schema.sql

PRAGMA journal_mode = WAL;       -- safe concurrent writes
PRAGMA synchronous   = NORMAL;   -- faster than FULL, still crash-safe
PRAGMA foreign_keys  = ON;

-- ── Posts ─────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS posts (
    -- Identity
    id                  TEXT PRIMARY KEY,   -- Reddit base-36 ID (e.g. '1s7b6hj')
    name                TEXT,               -- fullname: 't3_<id>'
    author              TEXT,
    author_fullname     TEXT,               -- internal Reddit user ID

    -- Content
    title               TEXT NOT NULL,
    selftext            TEXT,               -- NULL for link/image posts
    url                 TEXT,
    permalink           TEXT,
    domain              TEXT,
    is_self             INTEGER,            -- 1 = text post, 0 = link/image

    -- Flair
    link_flair_text     TEXT,

    -- Engagement
    score               INTEGER,
    upvote_ratio        REAL,
    num_comments        INTEGER,

    -- Moderation
    stickied            INTEGER,            -- 1 = mod-pinned
    distinguished       TEXT,              -- 'moderator' | NULL
    locked              INTEGER,
    removed_by_category TEXT,

    -- Timestamps
    created_utc         INTEGER NOT NULL,   -- UNIX epoch (seconds)
    retrieved_on        INTEGER,            -- when Arctic Shift archived it

    -- Housekeeping
    source              TEXT DEFAULT 'arctic_shift',  -- data provenance
    imported_at         INTEGER DEFAULT (strftime('%s','now'))
);

-- Fast daily aggregation (the main query in your analysis)
CREATE INDEX IF NOT EXISTS idx_posts_created ON posts (created_utc);
-- Fast card-name text search (used in filtering step)
CREATE INDEX IF NOT EXISTS idx_posts_author  ON posts (author);


-- ── Comments ──────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS comments (
    -- Identity
    id              TEXT PRIMARY KEY,   -- base-36 comment ID
    name            TEXT,               -- fullname: 't1_<id>'
    author          TEXT,
    author_fullname TEXT,

    -- Content
    body            TEXT NOT NULL,      -- primary NLP field

    -- Threading
    link_id         TEXT NOT NULL,      -- parent post: 't3_<post_id>'
    parent_id       TEXT NOT NULL,      -- 't3_...' (top-level) or 't1_...' (reply)
    permalink       TEXT,
    is_submitter    INTEGER,            -- 1 if commenter = OP

    -- Engagement
    score           INTEGER,
    controversiality INTEGER,

    -- Moderation
    stickied        INTEGER,
    distinguished   TEXT,
    locked          INTEGER,

    -- Timestamps
    created_utc     INTEGER NOT NULL,
    retrieved_on    INTEGER,

    -- Housekeeping
    source          TEXT DEFAULT 'arctic_shift',
    imported_at     INTEGER DEFAULT (strftime('%s','now')),

    -- Set to 1 if the parent post was never ingested (cross-window orphan)
    orphaned        INTEGER DEFAULT 0
    -- FK removed: orphaned comments are kept and flagged instead of rejected
);

CREATE INDEX IF NOT EXISTS idx_comments_created ON comments (created_utc);
CREATE INDEX IF NOT EXISTS idx_comments_link_id ON comments (link_id);
CREATE INDEX IF NOT EXISTS idx_comments_author  ON comments (author);


-- ── Ingest log ────────────────────────────────────────────────
-- Tracks which month-windows have been fetched so the ingest
-- script can resume after an interruption without re-fetching.
CREATE TABLE IF NOT EXISTS ingest_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    content_type    TEXT NOT NULL,      -- 'posts' | 'comments'
    window_start    TEXT NOT NULL,      -- ISO date 'YYYY-MM-DD'
    window_end      TEXT NOT NULL,
    records_fetched INTEGER DEFAULT 0,
    completed       INTEGER DEFAULT 0,  -- 1 = window fully ingested
    started_at      INTEGER DEFAULT (strftime('%s','now')),
    completed_at    INTEGER,
    last_cursor     TEXT                -- ISO-8601 timestamp; resume point within window
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_ingest_log_window
    ON ingest_log (content_type, window_start, window_end);


-- ── BERTopic posts ────────────────────────────────────────────
-- Preprocessed posts ready for topic modelling + topic assignments.
-- Populated by: preprocess_bertopic.py
-- Topic IDs written by: run_bertopic.py
CREATE TABLE IF NOT EXISTS posts_bertopic (
    post_id         TEXT PRIMARY KEY,
    author_fullname TEXT,
    clean_text      TEXT NOT NULL,
    created_utc     INTEGER,
    link_flair_text TEXT,
    topic_id        INTEGER          -- NULL until run_bertopic.py is run; -1 = noise
);

CREATE INDEX IF NOT EXISTS idx_posts_bertopic_topic
    ON posts_bertopic (topic_id);
CREATE INDEX IF NOT EXISTS idx_posts_bertopic_created
    ON posts_bertopic (created_utc);


-- ── Comment sentiment ─────────────────────────────────────────
-- Preprocessed comments linked to their parent post's topic,
-- ready for transformer-based sentiment scoring.
-- Populated by: preprocess_comments.py
-- Sentiment columns written by: run_sentiment.py
CREATE TABLE IF NOT EXISTS comments_sentiment (
    comment_id      TEXT PRIMARY KEY,
    post_id         TEXT,
    topic_id        INTEGER,          -- from parent post in posts_bertopic
    is_noise_topic  INTEGER DEFAULT 0,-- 1 if parent post topic_id = -1
    author_fullname TEXT,
    clean_text      TEXT NOT NULL,
    created_utc     INTEGER,
    controversiality INTEGER,
    sentiment_label TEXT,             -- 'positive' | 'neutral' | 'negative'
    sentiment_score REAL              -- confidence of predicted label (0.0–1.0)
);

CREATE INDEX IF NOT EXISTS idx_comments_sentiment_topic
    ON comments_sentiment (topic_id);
CREATE INDEX IF NOT EXISTS idx_comments_sentiment_created
    ON comments_sentiment (created_utc);
CREATE INDEX IF NOT EXISTS idx_comments_sentiment_label
    ON comments_sentiment (sentiment_label);
