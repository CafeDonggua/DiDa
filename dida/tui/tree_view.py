"""專案樹狀圖 Textual 視圖。"""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.widgets import Footer, Header, Tree

from dida.tui.widgets import ProjectNode


class TreeApp(App):
    """以 Tree widget 呈現專案→日期→提交結構。"""

    def __init__(self, nodes: list[ProjectNode]):
        super().__init__()
        self._project_nodes = nodes

    def compose(self) -> ComposeResult:
        yield Header()
        tree = Tree("專案概覽")
        for project in self._project_nodes:
            project_label = f"{project.name}（{project.total_duration} 分）"
            project_node = tree.root.add(project_label)
            for day in project.children:
                day_label = f"{day.name}（{day.total_duration} 分）"
                day_node = project_node.add(day_label)
                for commit in day.children:
                    tags = ", ".join(commit.metadata.get("tags", [])) if commit.metadata else ""
                    tag_text = f" | 標籤：{tags}" if tags else ""
                    commit_label = f"{commit.name}（{commit.total_duration} 分）{tag_text}"
                    day_node.add_leaf(commit_label)
        tree.root.expand()
        yield tree
        yield Footer()
