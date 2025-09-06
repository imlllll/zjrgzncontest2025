import sqlite3
import os
from typing import Optional, Dict, List, Tuple
from app.core.config import Config


class Database:
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = Config.RAG_DB_PATH or "app/data/rag.db"

        db_dir = os.path.dirname(db_path)
        os.makedirs(db_dir, exist_ok=True)

        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.init_db()

    def init_db(self) -> None:
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS chunks (
                local_chunk_id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id TEXT,
                chunk_index INTEGER,
                text TEXT,
                source TEXT,
                privacy_level TEXT,
                version INTEGER DEFAULT 1,
                last_modified DATETIME DEFAULT CURRENT_TIMESTAMP, 
                is_latest BOOLEAN DEFAULT TRUE
            );
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS chunk_sync_map (
                local_chunk_id INTEGER PRIMARY KEY,
                cloud_chunk_id INTEGER NOT NULL,
                synced_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(local_chunk_id) REFERENCES chunks(local_chunk_id)
            );
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS change_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                local_chunk_id INTEGER NOT NULL,
                doc_id TEXT,
                chunk_index INTEGER,
                action TEXT,
                sync_status TEXT DEFAULT 'PENDING',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        ''')

        self.conn.commit()

    def get_all_chunks(self) -> List[Dict]:
        self.cursor.execute(
            """
            SELECT local_chunk_id, chunk_index, text, source, privacy_level, version, last_modified, is_latest, doc_id
            FROM chunks ORDER BY doc_id, chunk_index
            """
        )
        rows = self.cursor.fetchall()
        return [
            {
                "local_chunk_id": row[0],
                "chunk_index": row[1],
                "text": row[2],
                "source": row[3],
                "privacy_level": row[4],
                "version": row[5],
                "last_modified": row[6],
                "is_latest": row[7],
                "doc_id": row[8]
            }
            for row in rows
        ]

    def insert_chunk(self, doc_id: int, chunk_index: int, text: str, source: str, privacy_level: str) -> int:
        self.cursor.execute(
            """
            INSERT INTO chunks (doc_id, chunk_index, text, source, privacy_level, version, last_modified)
            VALUES (?, ?, ?, ?, ?, 1, CURRENT_TIMESTAMP)
            """,
            (doc_id, chunk_index, text, source, privacy_level)
        )
        local_chunk_id = self.cursor.lastrowid
        self.cursor.execute(
            "INSERT INTO change_log (local_chunk_id, doc_id, chunk_index, action) VALUES (?, ?, ?, ?)",
            (local_chunk_id, doc_id, chunk_index, 'INSERT')
        )
        self.conn.commit()
        return local_chunk_id

    def update_chunk(self, doc_id: int, chunk_index: int, new_text: str) -> None:
        self.cursor.execute(
            """
            UPDATE chunks
            SET text = ?, version = version + 1, last_modified = CURRENT_TIMESTAMP
            WHERE doc_id = ? AND chunk_index = ?
            """,
            (new_text, doc_id, chunk_index)
        )
        self.cursor.execute(
            "INSERT INTO change_log (doc_id, chunk_index, action) VALUES (?, ?, ?)",
            (doc_id, chunk_index, 'UPDATE')
        )
        self.conn.commit()

    def delete_chunk(self, doc_id: int, chunk_index: int) -> None:
        self.cursor.execute(
            "DELETE FROM chunks WHERE doc_id = ? AND chunk_index = ?",
            (doc_id, chunk_index)
        )
        self.cursor.execute(
            "INSERT INTO change_log (doc_id, chunk_index, action) VALUES (?, ?, ?)",
            (doc_id, chunk_index, 'DELETE')
        )
        self.conn.commit()

    def delete_document(self, doc_id: int) -> None:
        self.cursor.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
        self.conn.commit()

    def get_document(self, doc_id: int) -> List[Dict]:
        self.cursor.execute(
            """
            SELECT local_chunk_id, chunk_index, text, source, privacy_level, version, last_modified, is_latest, doc_id
            FROM chunks
            WHERE doc_id = ? ORDER BY chunk_index
            """,
            (doc_id,)
        )
        rows = self.cursor.fetchall()
        return [
            {
                "local_chunk_id": row[0],
                "chunk_index": row[1],
                "text": row[2],
                "source": row[3],
                "privacy_level": row[4],
                "version": row[5],
                "last_modified": row[6],
                "is_latest": row[7],
                "doc_id": row[8]
            }
            for row in rows
        ]

    def retrieve_chunk(self, local_chunk_id: Optional[int] = None) -> Optional[Dict]:
        if local_chunk_id:
            self.cursor.execute(
                "SELECT local_chunk_id, chunk_index, text, source, privacy_level, is_latest, version, last_modified, doc_id FROM chunks WHERE local_chunk_id = ?",
                (local_chunk_id,)
            )
        else:
            raise ValueError("local_chunk_id must be provided.")

        row = self.cursor.fetchone()
        if row:
            return {
                "local_chunk_id": row[0],
                "chunk_index": row[1],
                "text": row[2],
                "source": row[3],
                "privacy_level": row[4],
                "is_latest": row[5],
                "version": row[6],
                "last_modified": row[7],
                "doc_id": row[8]
            }
        return None

    def get_pending_changes(self) -> List[Tuple[int, int, str]]:
        self.cursor.execute(
            "SELECT id, local_chunk_id, action FROM change_log WHERE sync_status = 'PENDING'"
        )
        return self.cursor.fetchall()

    def mark_synced(self, change_id: int) -> None:
        self.cursor.execute(
            "UPDATE change_log SET sync_status = 'SYNCED' WHERE id = ?",
            (change_id,)
        )
        self.conn.commit()

    def delete_all_chunks(self) -> None:
        self.cursor.execute("DELETE FROM chunks")
        self.conn.commit()

    def delete_change_log(self) -> None:
        self.cursor.execute("DELETE FROM change_log")
        self.conn.commit()

    def get_cloud_chunk_id(self, local_chunk_id):
        self.cursor.execute(
            "SELECT cloud_chunk_id FROM chunk_sync_map WHERE local_chunk_id = ?",
            (local_chunk_id,)
        )
        return self.cursor.fetchone()
    
    def insert_chunk_id_mapping(self, local_chunk_id: int, cloud_chunk_id: int) -> None:
        self.cursor.execute(
            "INSERT OR REPLACE INTO chunk_sync_map (local_chunk_id, cloud_chunk_id, synced_time) VALUES (?, ?, CURRENT_TIMESTAMP)",
            (local_chunk_id, cloud_chunk_id)
        )
        self.conn.commit()
    

