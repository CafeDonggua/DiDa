"""TUI 共用資料結構與轉換工具。"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, Iterable, List

from dida.models.commit import CommitEntry
from dida.models.slot import Slot, SlotStatus
from dida.utils.time import to_local


@dataclass
class TimelineSegment:
    """時間軸上單一時間槽的顯示資料。"""

    slot_id: int
    status: SlotStatus
    start_local: datetime
    end_local: datetime
    label: str
    filled_late: bool = False


@dataclass
class ProjectCommitRecord:
    """專案樹狀圖所需的原始紀錄。"""

    project: str
    commit_date: date
    commit_title: str
    duration_min: int
    tags: List[str] = field(default_factory=list)


@dataclass
class ProjectNode:
    """專案樹狀圖的節點。"""

    name: str
    total_duration: int = 0
    children: List["ProjectNode"] = field(default_factory=list)
    metadata: Dict[str, object] | None = None


def build_timeline_segments(
    slots: Iterable[Slot],
    commits: Dict[int, CommitEntry],
    timezone_name: str,
) -> List[TimelineSegment]:
    """將槽與提交資料轉換為時間軸段落。"""
    segments: List[TimelineSegment] = []
    for slot in sorted(slots, key=lambda s: s.start_utc):
        start_local = to_local(slot.start_utc, timezone_name)
        end_local = to_local(slot.end_utc, timezone_name)
        label = ""

        if slot.status is SlotStatus.COMMITTED and slot.commit_id and slot.commit_id in commits:
            commit = commits[slot.commit_id]
            label = commit.title
            if slot.filled_late:
                label += "（補登）"
        elif slot.status is SlotStatus.MISSED:
            label = "逾時未提交"
        else:
            label = "休息/未使用"

        segments.append(
            TimelineSegment(
                slot_id=slot.id,
                status=slot.status,
                start_local=start_local,
                end_local=end_local,
                label=label,
                filled_late=slot.filled_late,
            )
        )
    return segments


def build_project_tree(records: Iterable[ProjectCommitRecord]) -> List[ProjectNode]:
    """依專案→日期→提交構建樹狀結構。"""
    project_map: dict[str, ProjectNode] = {}

    for record in sorted(records, key=lambda r: (r.project, r.commit_date, r.commit_title)):
        project_node = project_map.setdefault(
            record.project,
            ProjectNode(name=record.project, total_duration=0),
        )
        project_node.total_duration += record.duration_min

        day_label = record.commit_date.isoformat()
        day_node = next((child for child in project_node.children if child.name == day_label), None)
        if day_node is None:
            day_node = ProjectNode(name=day_label, total_duration=0)
            project_node.children.append(day_node)
        day_node.total_duration += record.duration_min

        commit_node = ProjectNode(
            name=record.commit_title,
            total_duration=record.duration_min,
            metadata={"tags": record.tags},
        )
        day_node.children.append(commit_node)

    return sorted(project_map.values(), key=lambda node: node.name)


def render_timeline_plain(segments: Iterable[TimelineSegment]) -> str:
    """以純文字呈現時間軸。"""
    lines = []
    for segment in segments:
        duration = f"{segment.start_local.strftime('%H:%M')}–{segment.end_local.strftime('%H:%M')}"
        status_text = {
            SlotStatus.COMMITTED: "已提交",
            SlotStatus.MISSED: "逾時",
            SlotStatus.EMPTY: "空槽",
        }[segment.status]
        lines.append(f"[{duration}] {status_text}：{segment.label}")
    return "\n".join(lines)


def render_project_tree_plain(nodes: Iterable[ProjectNode]) -> str:
    """以純文字呈現樹狀資料。"""
    lines: List[str] = []
    for project in nodes:
        lines.append(f"專案：{project.name}（{project.total_duration} 分）")
        for day in project.children:
            lines.append(f"  日期：{day.name}（{day.total_duration} 分）")
            for commit in day.children:
                tags = ", ".join(commit.metadata.get("tags", [])) if commit.metadata else ""
                tags_text = f" | 標籤：{tags}" if tags else ""
                lines.append(f"    - {commit.name}（{commit.total_duration} 分）{tags_text}")
    return "\n".join(lines)
