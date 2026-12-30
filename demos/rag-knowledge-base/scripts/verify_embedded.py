"""Disposable PostgreSQL integration check using pgserver's bundled binaries.

Install pgserver==0.1.4 in a test environment first. This uses TCP loopback,
not the package's Unix socket helper. No remote server, API keys or production data.
"""
from pathlib import Path
import importlib.util
import os
import socket
import subprocess
import sys
import tempfile
import time

import psycopg

ROOT = Path(__file__).resolve().parents[1]


def main():
    spec = importlib.util.find_spec("pgserver")
    if spec is None:
        raise SystemExit("Install optional test dependency: pip install pgserver==0.1.4")
    binary = Path(spec.origin).parent / "pginstall" / "bin"
    with tempfile.TemporaryDirectory(prefix="aron-pg-") as directory:
        work = Path(directory)
        data, log = work / "db", work / "postgres.log"
        subprocess.run([str(binary / "initdb"), "-D", str(data), "-U", "ragdemo",
                        "-A", "trust", "--no-locale", "--encoding=UTF8"],
                       stdout=subprocess.DEVNULL, check=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        dsn = f"postgresql://ragdemo@127.0.0.1:{port}/postgres"
        with log.open("w") as output:
            process = subprocess.Popen([str(binary / "postgres"), "-D", str(data),
                                        "-h", "127.0.0.1", "-k", "", "-p", str(port)],
                                       stdout=output, stderr=output)
            try:
                for _ in range(40):
                    if process.poll() is not None:
                        raise RuntimeError(log.read_text())
                    try:
                        with psycopg.connect(dsn, connect_timeout=1) as conn:
                            print("PostgreSQL version:", conn.execute("SHOW server_version").fetchone()[0], flush=True)
                            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
                            print("pgvector version:", conn.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()[0], flush=True)
                        break
                    except psycopg.OperationalError:
                        time.sleep(0.25)
                else:
                    raise RuntimeError("Postgres did not start: " + log.read_text())
                env = dict(os.environ, TEST_DATABASE_URL=dsn, DATABASE_URL=dsn,
                           RAG_BACKEND="postgres", RAG_MODE="extractive", RAG_EMBEDDINGS="hash",
                           RAG_THRESHOLD="0.16", RAG_CORPUS="embedded-test",
                           LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false")
                for command in [
                    ["-m", "unittest", "discover", "-s", "tests", "-v"],
                    ["-m", "rag_demo", "seed"],
                    ["-m", "rag_demo", "eval"],
                    ["-m", "rag_demo", "ask", "백업 보관 기간은?"],
                ]:
                    subprocess.run([sys.executable, *command], cwd=ROOT, env=env, check=True)
            finally:
                process.terminate()
                process.wait(timeout=10)


if __name__ == "__main__":
    main()
