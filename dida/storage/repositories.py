"""儲存層操作：Slot 與 Commit 專用儲存庫。"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Iterable, Sequence

from sqlalchemy import update
from sqlmodel import select

from dida.models.commit import CommitEntry
from dida.models.project import Project
from dida.models.relations import CommitProjectLink, CommitTagLink
from dida.models.slot import Slot, SlotStatus
from dida.models.tag import Tag
from dida.storage.engine import session_scope
from dida.utils.time import get_timezone


class SlotRepository:
    """負責讀寫 Slot 資料。"""

    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)

    def list_for_day(self, day: date, timezone_name: str) -> list[Slot]:
        zone = get_timezone(timezone_name)
        start_local = datetime.combine(day, time.min, tzinfo=zone)
        end_local = start_local + timedelta(days=1)
        start_utc = start_local.astimezone(timezone.utc)
        end_utc = end_local.astimezone(timezone.utc)

        statement = (
            select(Slot)
            .where(Slot.start_utc >= start_utc)
            .where(Slot.start_utc < end_utc)
            .order_by(Slot.start_utc)
        )
        with session_scope(self.database_path) as session:
            return list(session.exec(statement))

    def create_many(self, slots: Sequence[Slot]) -> list[Slot]:
        with session_scope(self.database_path) as session:
            session.add_all(slots)
            session.flush()
            for slot in slots:
                session.refresh(slot)
            return list(slots)

    def get(self, slot_id: int) -> Slot | None:
        with session_scope(self.database_path) as session:
            return session.get(Slot, slot_id)

    def set_status(
        self,
        slot_id: int,
        status: SlotStatus,
        commit_id: int | None = None,
        filled_late: bool | None = None,
    ) -> None:
        values: dict[str, object] = {"status": status}
        if commit_id is not None:
            values["commit_id"] = commit_id
        if filled_late is not None:
            values["filled_late"] = filled_late

        with session_scope(self.database_path) as session:
            stmt = update(Slot).where(Slot.id == slot_id).values(**values)
            session.exec(stmt)

    def get_pending_before(self, now_utc: datetime, grace_minutes: int) -> Iterable[Slot]:
        threshold = now_utc - timedelta(minutes=grace_minutes)
        statement = (
            select(Slot)
            .where(Slot.end_utc <= threshold)
            .where(Slot.status == SlotStatus.EMPTY)
            .order_by(Slot.end_utc)
        )
        with session_scope(self.database_path) as session:
            return list(session.exec(statement))


class CommitRepository:
    """負責讀寫 Commit 資料。"""

    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)

    def create_with_relations(
        self,
        commit: CommitEntry,
        project_names: list[str],
        tag_names: list[str],
    ) -> CommitEntry:
        with session_scope(self.database_path) as session:
            project_ids: list[int] = []
            for name in project_names:
                stmt = select(Project).where(Project.display_name == name)
                project = session.exec(stmt).first()
                if project is None:
                    project = Project(display_name=name, archived=False)
                    session.add(project)
                    session.flush()
                if project.id is not None:
                    project_ids.append(project.id)

            tag_ids: list[int] = []
            for name in tag_names:
                stmt = select(Tag).where(Tag.name == name)
                tag = session.exec(stmt).first()
                if tag is None:
                    tag = Tag(name=name)
                    session.add(tag)
                    session.flush()
                if tag.id is not None:
                    tag_ids.append(tag.id)

            session.add(commit)
            session.flush()
            if commit.id is None:
                session.refresh(commit)

            for project_id in project_ids:
                session.add(CommitProjectLink(commit_id=commit.id, project_id=project_id))
            for tag_id in tag_ids:
                session.add(CommitTagLink(commit_id=commit.id, tag_id=tag_id))
            session.flush()
            session.refresh(commit)
            return commit

    def get(self, commit_id: int) -> CommitEntry | None:
        with session_scope(self.database_path) as session:
            return session.get(CommitEntry, commit_id)

    def list_project_commits(self, project_filter: str | None = None) -> list[tuple[str, CommitEntry]]:
        with session_scope(self.database_path) as session:
            statement = (
                select(Project.display_name, CommitEntry)
                .select_from(CommitProjectLink)
                .join(Project, Project.id == CommitProjectLink.project_id)
                .join(CommitEntry, CommitEntry.id == CommitProjectLink.commit_id)
                .order_by(Project.display_name, CommitEntry.created_utc)
            )
            if project_filter:
                statement = statement.where(Project.display_name == project_filter)
            return list(session.exec(statement))

    def list_projects_for_commits(self, commit_ids: set[int]) -> dict[int, list[str]]:
        """回傳指定 commits 對應的專案名稱清單。"""
        if not commit_ids:
            return {}
        with session_scope(self.database_path) as session:
            statement = (
                select(CommitProjectLink.commit_id, Project.display_name)
                .select_from(CommitProjectLink)
                .join(Project, Project.id == CommitProjectLink.project_id)
                .where(CommitProjectLink.commit_id.in_(commit_ids))
            )
            project_map: dict[int, list[str]] = {}
            for commit_id, project_name in session.exec(statement):
                project_map.setdefault(commit_id, []).append(project_name)
            return project_map

    def list_tags_for_commits(self, commit_ids: set[int]) -> dict[int, list[str]]:
        if not commit_ids:
            return {}
        with session_scope(self.database_path) as session:
            statement = (
                select(CommitTagLink.commit_id, Tag.name)
                .select_from(CommitTagLink)
                .join(Tag, Tag.id == CommitTagLink.tag_id)
                .where(CommitTagLink.commit_id.in_(commit_ids))
            )
            tag_map: dict[int, list[str]] = {}
            for commit_id, tag_name in session.exec(statement):
                tag_map.setdefault(commit_id, []).append(tag_name)
            return tag_map

    def get_many(self, commit_ids: set[int]) -> dict[int, CommitEntry]:
        if not commit_ids:
            return {}
        with session_scope(self.database_path) as session:
            statement = select(CommitEntry).where(CommitEntry.id.in_(commit_ids))
            return {commit.id: commit for commit in session.exec(statement)}
