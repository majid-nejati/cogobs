CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS seed_vec (
    lang text NOT NULL,
    vec vector NOT NULL,
    vector text NOT NULL,
    PRIMARY KEY (lang, vector)
);
