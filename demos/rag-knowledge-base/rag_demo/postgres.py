"""PostgreSQL/pgvector adapter using parameterized native cosine search."""
from .core import Chunk, Hit, checked_vector, embed_chunks


class PostgresStore:
    def __init__(self, dsn, embedding, dim, collection):
        import psycopg
        self.connect = psycopg.connect
        self.dsn, self.embedding, self.dim, self.collection = dsn, embedding, dim, collection

    @staticmethod
    def _literal(values):
        return "[" + ",".join(format(v, ".9g") for v in values) + "]"

    def replace(self, chunks: list[Chunk]) -> int:
        rows = embed_chunks(self.embedding, chunks, self.dim)
        # All validation/embedding occurs before the transaction; delete and insert are atomic.
        with self.connect(self.dsn, connect_timeout=5) as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS aron_rag_chunks (
                    collection text NOT NULL,
                    id text NOT NULL,
                    title text NOT NULL,
                    content text NOT NULL,
                    dim integer NOT NULL,
                    embedding vector NOT NULL,
                    PRIMARY KEY(collection, id),
                    CHECK (vector_dims(embedding) = dim)
                )
            """)
            # Serialize concurrent replacements of the same collection.
            conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (self.collection,))
            conn.execute("DELETE FROM aron_rag_chunks WHERE collection = %s", (self.collection,))
            with conn.cursor() as cursor:
                cursor.executemany("""
                    INSERT INTO aron_rag_chunks(collection,id,title,content,dim,embedding)
                    VALUES (%s,%s,%s,%s,%s,%s::vector)
                """, [(self.collection, c.id, c.title, c.text, self.dim, self._literal(v))
                      for c, v in rows])
        return len(rows)

    def search(self, question: str, k: int) -> list[Hit]:
        raw = self.embedding.embed_query(question)
        if not any(raw):
            return []
        query = self._literal(checked_vector(raw, self.dim))
        with self.connect(self.dsn, connect_timeout=5) as conn:
            rows = conn.execute("""
                SELECT id, title, content, 1 - (embedding <=> %s::vector) AS score
                FROM aron_rag_chunks
                WHERE collection = %s AND dim = %s
                ORDER BY score DESC, id ASC LIMIT %s
            """, (query, self.collection, self.dim, k)).fetchall()
        return [Hit(Chunk(ident, title, text), float(score)) for ident, title, text, score in rows]
