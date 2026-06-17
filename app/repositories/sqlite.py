from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import RLock

from app.domain.enums import FormStatus, FormType
from app.domain.models import FormDefinition, FormSubmission


class SQLiteFormRepository:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(db_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._lock = RLock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._connection:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS forms (
                    form_id TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    form_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    targeting_key TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY (form_id, version)
                )
                """
            )
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS active_forms (
                    active_key TEXT PRIMARY KEY,
                    form_id TEXT NOT NULL,
                    version INTEGER NOT NULL
                )
                """
            )

    def create(self, form: FormDefinition) -> FormDefinition:
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO forms (form_id, version, form_type, status, targeting_key, payload)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    form.form_id,
                    form.version,
                    _enum_or_value(form.form_type),
                    _enum_or_value(form.status),
                    _make_active_key(form.form_type, form.targeting),
                    form.model_dump_json(),
                ),
            )
        return form

    def get(self, form_id: str, version: int) -> FormDefinition | None:
        row = self._connection.execute(
            "SELECT payload FROM forms WHERE form_id = ? AND version = ?",
            (form_id, version),
        ).fetchone()
        if row is None:
            return None
        return FormDefinition.model_validate_json(row["payload"])

    def list(self, form_type: FormType | None = None, status: FormStatus | None = None) -> list[FormDefinition]:
        query = "SELECT payload FROM forms WHERE 1=1"
        params: list = []

        if form_type is not None:
            query += " AND form_type = ?"
            params.append(_enum_or_value(form_type))
        if status is not None:
            query += " AND status = ?"
            params.append(_enum_or_value(status))

        query += " ORDER BY form_id, version"
        rows = self._connection.execute(query, params).fetchall()
        return [FormDefinition.model_validate_json(row["payload"]) for row in rows]

    def update(self, form: FormDefinition) -> FormDefinition:
        with self._lock, self._connection:
            self._connection.execute(
                """
                UPDATE forms
                SET form_type = ?, status = ?, targeting_key = ?, payload = ?
                WHERE form_id = ? AND version = ?
                """,
                (
                    _enum_or_value(form.form_type),
                    _enum_or_value(form.status),
                    _make_active_key(form.form_type, form.targeting),
                    form.model_dump_json(),
                    form.form_id,
                    form.version,
                ),
            )
        return form

    def soft_delete(self, form_id: str, version: int) -> None:
        form = self.get(form_id, version)
        if form is None:
            return

        deleted = form.model_copy(update={"status": FormStatus.DELETED})
        self.update(deleted)

        active_key = _make_active_key(form.form_type, form.targeting)
        with self._lock, self._connection:
            current = self._connection.execute(
                "SELECT form_id, version FROM active_forms WHERE active_key = ?",
                (active_key,),
            ).fetchone()
            if current and current["form_id"] == form_id and int(current["version"]) == version:
                self._connection.execute("DELETE FROM active_forms WHERE active_key = ?", (active_key,))

    def next_version(self, form_id: str) -> int:
        row = self._connection.execute(
            "SELECT COALESCE(MAX(version), 0) AS max_version FROM forms WHERE form_id = ?",
            (form_id,),
        ).fetchone()
        return int(row["max_version"]) + 1

    def set_active(self, form_id: str, version: int) -> None:
        form = self.get(form_id, version)
        if form is None:
            raise ValueError("form does not exist")

        active_key = _make_active_key(form.form_type, form.targeting)

        with self._lock, self._connection:
            previous = self._connection.execute(
                "SELECT form_id, version FROM active_forms WHERE active_key = ?",
                (active_key,),
            ).fetchone()

            if previous is not None and not (
                previous["form_id"] == form_id and int(previous["version"]) == version
            ):
                previous_form = self.get(previous["form_id"], int(previous["version"]))
                if previous_form is not None and previous_form.status != FormStatus.DELETED:
                    archived = previous_form.model_copy(update={"status": FormStatus.ARCHIVED})
                    self.update(archived)

            active = form.model_copy(update={"status": FormStatus.ACTIVE})
            self.update(active)

            self._connection.execute(
                """
                INSERT INTO active_forms (active_key, form_id, version)
                VALUES (?, ?, ?)
                ON CONFLICT(active_key) DO UPDATE SET form_id = excluded.form_id, version = excluded.version
                """,
                (active_key, form_id, version),
            )

    def get_active(
        self,
        form_type: FormType,
        product: str | None,
        country: str | None,
        channel: str | None,
    ) -> FormDefinition | None:
        exact_key = _make_active_key(form_type, _TargetingProxy(product, country, channel))
        exact = self._connection.execute(
            "SELECT form_id, version FROM active_forms WHERE active_key = ?",
            (exact_key,),
        ).fetchone()
        if exact is not None:
            form = self.get(exact["form_id"], int(exact["version"]))
            if form is not None and form.status == FormStatus.ACTIVE:
                return form

        wildcard_key = _make_active_key(form_type, _TargetingProxy(None, None, None))
        wildcard = self._connection.execute(
            "SELECT form_id, version FROM active_forms WHERE active_key = ?",
            (wildcard_key,),
        ).fetchone()
        if wildcard is not None:
            form = self.get(wildcard["form_id"], int(wildcard["version"]))
            if form is not None and form.status == FormStatus.ACTIVE:
                return form
        return None


class SQLiteSubmissionRepository:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(db_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._lock = RLock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._connection:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS submissions (
                    submission_id TEXT PRIMARY KEY,
                    form_id TEXT NOT NULL,
                    form_version INTEGER NOT NULL,
                    responded_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )
            self._connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_submissions_form ON submissions(form_id, form_version)"
            )

    def create(self, submission: FormSubmission) -> FormSubmission:
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO submissions (submission_id, form_id, form_version, responded_at, payload)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    submission.submission_id,
                    submission.form_id,
                    submission.form_version,
                    submission.responded_at.isoformat(),
                    submission.model_dump_json(),
                ),
            )
        return submission

    def list_by_form(self, form_id: str, version: int | None = None) -> list[FormSubmission]:
        query = "SELECT payload FROM submissions WHERE form_id = ?"
        params: list = [form_id]
        if version is not None:
            query += " AND form_version = ?"
            params.append(version)
        query += " ORDER BY responded_at"
        rows = self._connection.execute(query, params).fetchall()
        return [FormSubmission.model_validate_json(row["payload"]) for row in rows]


class _TargetingProxy:
    def __init__(self, product: str | None, country: str | None, channel: str | None) -> None:
        self.product = product
        self.country = country
        self.channel = channel


def _enum_or_value(value) -> str:
    return value.value if hasattr(value, "value") else str(value)


def _make_active_key(form_type: FormType | str, targeting) -> str:
    form_type_value = _enum_or_value(form_type)
    product = targeting.product if targeting and targeting.product else "*"
    country = targeting.country if targeting and targeting.country else "*"
    channel = targeting.channel if targeting and targeting.channel else "*"
    channel_value = _enum_or_value(channel)
    return f"{form_type_value}|{product}|{country}|{channel_value}"
