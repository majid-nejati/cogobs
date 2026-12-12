BEGIN;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE seed_vec (
  id     bigserial PRIMARY KEY,
  lang   text NOT NULL CHECK (lang IN ('fa','ar','en')),
  vector text NOT NULL,
  vec    vector(1024) NOT NULL
);
CREATE INDEX seed_vec_lang ON seed_vec (lang);
CREATE INDEX seed_vec_ann ON seed_vec USING hnsw (vec vector_cosine_ops);
COMMIT;
