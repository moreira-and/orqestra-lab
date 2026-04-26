import io
import time

import pandas as pd

from . import logger


class PostgresWriter:
    def __init__(self, engine):
        self.engine = engine
        self.conn = None
        self.cur = None

    def __enter__(self):
        self.conn = self.engine.raw_connection()
        self.cur = self.conn.cursor()

        self.cur.execute("SELECT 1")  # força BEGIN implícito
        self.cur.execute("SET LOCAL lock_timeout = 5000")
        self.cur.execute("SET LOCAL idle_in_transaction_session_timeout = 60000")
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc:
            self.conn.rollback()
        else:
            self.conn.commit()

        self.cur.close()
        self.conn.close()

    def _reset_timeout(self):
        self.cur.execute("SET LOCAL statement_timeout = DEFAULT")

    def _set_timeout(self, ms: int):
        if self.conn.autocommit:
            raise RuntimeError("SET LOCAL requires an active transaction")

        self.cur.execute(f"SET LOCAL statement_timeout = {ms}")

    def _copy_chunk(self, df_chunk: pd.DataFrame, table: str, subset: list[str]):
        buffer = io.StringIO()

        df_chunk.to_csv(
            buffer,
            index=False,
            header=False,
            sep="\t",
            na_rep="\\N",
        )

        buffer.seek(0)

        cols = ", ".join(f'"{c}"' for c in subset)

        self._set_timeout(60000)  # 60s por chunk

        self.cur.copy_expert(
            f"""
            COPY {table} ({cols})
            FROM STDIN WITH (FORMAT CSV, DELIMITER E'\t', NULL '\\N')
            """,
            buffer,
        )

    def copy_dataframe(
        self,
        df: pd.DataFrame,
        table: str,
        subset: list[str] | None = None,
        chunk_size: int = 100_000,
    ):
        if df.empty:
            logger.warning("DataFrame vazio - nada a copiar")
            return

        if df.columns.duplicated().any():
            raise ValueError("Duplicate column names in DataFrame")

        if subset is None:
            subset = df.columns.tolist()

        missing = sorted(set(subset) - set(df.columns))
        if missing:
            raise ValueError(f"Missing columns in dataframe: {missing}")

        total = len(df)

        for start in range(0, total, chunk_size):
            end = start + chunk_size
            chunk = df.iloc[start:end]

            try:
                start_time = time.time()
                self._copy_chunk(chunk, table, subset)
                elapsed_time = time.time() - start_time
                logger.info(
                    f"Chunk {start}:{end} | {len(chunk)} rows | {elapsed_time:.2f}s"
                )
            except Exception:
                logger.exception(f"Erro no chunk {start}:{end}")
                raise

    def execute(self, sql: str, timeout_ms: int | None = None):
        if timeout_ms:
            self._set_timeout(timeout_ms)
        else:
            self._reset_timeout()

        self.cur.execute(sql)

    def create_temp_like(self, staging: str, target: str):

        self.execute(
            f"DROP TABLE IF EXISTS {staging}",
            timeout_ms=5000,
        )

        self.execute(
            f"""
            CREATE TEMP TABLE {staging}
            (LIKE {target} INCLUDING DEFAULTS)
            """,
            timeout_ms=5000,
        )

    def create_index(self, table: str, index_name: str, columns: list[str]):

        cols = ", ".join(f'"{c}"' for c in columns)

        self.execute(
            f"""
            CREATE INDEX {index_name}
            ON {table} ({cols})
        """,
            timeout_ms=60000,
        )
