"""
MERSAD - AI-Assisted Exam Proctoring with Human Review
C-DE312 Team 22 - shared database helper (owner: Member 1, used by all modules)

Every GUI module talks to SQL Server ONLY through this file, so connection
settings, parameterized execution, commit/rollback and error messages are
handled the same way everywhere.

Configuration (no passwords are hardcoded - set environment variables):
    MERSAD_SERVER     SQL Server instance      default: localhost
    MERSAD_DATABASE   database name            default: MERSAD_DB
    MERSAD_DRIVER     ODBC driver name         default: newest installed SQL Server driver
    MERSAD_USER       SQL login (optional)     if empty -> Windows Authentication
    MERSAD_PASSWORD   SQL password (optional)

Examples (Windows, PowerShell):
    $env:MERSAD_SERVER = "localhost\\SQLEXPRESS"
    python main.py
"""

import os

import pyodbc

# ---------------------------------------------------------------------------
# Connection configuration
# ---------------------------------------------------------------------------
SERVER = os.getenv("MERSAD_SERVER", "localhost")
DATABASE = os.getenv("MERSAD_DATABASE", "MERSAD_DB")
USER = os.getenv("MERSAD_USER", "")
PASSWORD = os.getenv("MERSAD_PASSWORD", "")

_PREFERRED_DRIVERS = (
    "ODBC Driver 18 for SQL Server",
    "ODBC Driver 17 for SQL Server",
    "SQL Server Native Client 11.0",
    "SQL Server",
)


class DatabaseError(Exception):
    """Raised by this module with a message that is safe to show to the user."""


def _pick_driver():
    forced = os.getenv("MERSAD_DRIVER")
    if forced:
        return forced
    installed = set(pyodbc.drivers())
    for name in _PREFERRED_DRIVERS:
        if name in installed:
            return name
    raise DatabaseError(
        "No SQL Server ODBC driver found. Install 'ODBC Driver 18 for SQL Server' from Microsoft."
    )


def connection_string():
    parts = [
        f"DRIVER={{{_pick_driver()}}}",
        f"SERVER={SERVER}",
        f"DATABASE={DATABASE}",
        # Local development servers use self-signed certificates.
        "Encrypt=yes",
        "TrustServerCertificate=yes",
    ]
    if USER:
        parts += [f"UID={USER}", f"PWD={PASSWORD}"]
    else:
        parts.append("Trusted_Connection=yes")
    return ";".join(parts) + ";"


def get_connection():
    """Open a new connection with autocommit OFF (explicit transactions)."""
    try:
        return pyodbc.connect(connection_string(), autocommit=False, timeout=5)
    except pyodbc.Error as exc:
        raise DatabaseError(
            f"Could not connect to SQL Server '{SERVER}' / database '{DATABASE}'.\n\n"
            f"{friendly_error(exc)}"
        ) from exc


def test_connection():
    """Return (True, message) or (False, message). Used by main.py on start-up."""
    try:
        conn = get_connection()
        try:
            row = conn.cursor().execute("SELECT DB_NAME(), @@SERVERNAME").fetchone()
            return True, f"Connected to {row[0]} on {row[1]}"
        finally:
            conn.close()
    except DatabaseError as exc:
        return False, str(exc)


# ---------------------------------------------------------------------------
# Query helpers - ALWAYS pass user input through `params` (never f-strings)
# ---------------------------------------------------------------------------
def fetch_all(sql, params=()):
    """Run a SELECT. Returns (column_names, rows) where rows is a list of tuples."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        columns = [d[0] for d in cur.description] if cur.description else []
        rows = [tuple(r) for r in cur.fetchall()]
        return columns, rows
    except pyodbc.Error as exc:
        raise DatabaseError(friendly_error(exc)) from exc
    finally:
        conn.close()


def fetch_one(sql, params=()):
    """Run a SELECT and return the first row as a tuple (or None)."""
    _, rows = fetch_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run one INSERT / UPDATE / DELETE in its own transaction.

    Commits on success and returns the number of affected rows.
    Rolls back and raises DatabaseError on any failure.
    """
    return execute_many([(sql, params)])[0]


def execute_many(statements):
    """Run several (sql, params) statements as ONE transaction.

    Either every statement commits or all of them are rolled back.
    Returns a list with the affected-row count of each statement.
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        counts = []
        for sql, params in statements:
            cur.execute(sql, params)
            counts.append(cur.rowcount)
        conn.commit()
        return counts
    except pyodbc.Error as exc:
        conn.rollback()
        raise DatabaseError(friendly_error(exc)) from exc
    finally:
        conn.close()


class transaction:
    """Context manager for multi-step work that needs values from earlier steps.

        with db_connection.transaction() as cur:
            cur.execute("INSERT ... OUTPUT INSERTED.exam_id VALUES (?, ?)", a, b)
            new_id = cur.fetchone()[0]
            cur.execute("INSERT INTO ExamAllowedMaterial ...", new_id, m)

    Commits when the block finishes, rolls back on any exception and raises
    DatabaseError with a readable message.
    """

    def __enter__(self):
        self.conn = get_connection()
        return self.conn.cursor()

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.conn.commit()
                return False
            self.conn.rollback()
            if isinstance(exc, pyodbc.Error):
                raise DatabaseError(friendly_error(exc)) from exc
            return False
        finally:
            self.conn.close()


# ---------------------------------------------------------------------------
# Error translation
# ---------------------------------------------------------------------------
_SQLSERVER_ERRORS = {
    2627: "A record with this key already exists (PRIMARY KEY / UNIQUE violation).",
    2601: "A record with this unique value already exists (UNIQUE index violation).",
    547: "The change breaks a rule of the database: a FOREIGN KEY reference does not exist, "
         "the record is still referenced by other records, or a CHECK constraint failed.",
    515: "A required field is empty (NOT NULL violation).",
    8152: "A value is too long for its column.",
    2628: "A value is too long for its column.",
    241: "A date/time value is not in a valid format.",
    242: "A date/time value is out of range.",
    245: "A value has the wrong type (for example text where a number is expected).",
    8114: "A value has the wrong type (for example text where a number is expected).",
    18456: "Login failed. Check MERSAD_USER / MERSAD_PASSWORD or use Windows Authentication.",
    4060: "The database does not exist. Run the scripts in 02_SQL/Database_Setup first.",
}


def friendly_error(exc):
    """Turn a pyodbc error into a short readable message (with the raw detail)."""
    text = str(exc)
    for code, message in _SQLSERVER_ERRORS.items():
        if f"({code})" in text or f"Error {code}" in text:
            return f"{message}\n\nDetails: {_short(text)}"
    return _short(text)


def _short(text, limit=400):
    text = text.replace("[Microsoft]", "").replace("[ODBC Driver 18 for SQL Server]", "")
    text = text.replace("[ODBC Driver 17 for SQL Server]", "").replace("[SQL Server]", "")
    return text if len(text) <= limit else text[:limit] + "..."
