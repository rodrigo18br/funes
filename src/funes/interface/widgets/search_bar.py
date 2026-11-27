"""Image search controls."""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLineEdit, QToolButton, QWidget

from .base import FunesWidget


class SearchBar(FunesWidget):
    """Search row with query input and scope affordance."""

    search_requested = pyqtSignal(str, object)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(
            parent,
            layout_type=QHBoxLayout,
            margins=(0, 0, 0, 0),
            spacing=8,
        )
        self._current_directory: Optional[str] = None
        layout = self.layout()

        self.input = QLineEdit()
        self.input.setObjectName("searchInput")
        self.input.setPlaceholderText("Search images")
        self.input.returnPressed.connect(self._request_search)
        layout.addWidget(self.input, 1)

        self.scope_button = QToolButton()
        self.scope_button.setObjectName("searchScopeButton")
        self.scope_button.setCheckable(True)
        self.scope_button.setEnabled(False)
        self.scope_button.clicked.connect(self._update_scope_text)
        layout.addWidget(self.scope_button)
        self._update_scope_text()

    @property
    def current_directory(self) -> Optional[str]:
        return self._current_directory

    def set_current_directory(self, directory: Optional[str]) -> None:
        self._current_directory = directory
        self.scope_button.setEnabled(directory is not None)
        if directory is None:
            self.scope_button.setChecked(False)
        self._update_scope_text()

    def set_embedding_actions_enabled(self, enabled: bool) -> None:
        self.input.setEnabled(enabled)
        self.scope_button.setEnabled(enabled and self._current_directory is not None)

    def _request_search(self) -> None:
        query = self.input.text().strip()
        if not query:
            return
        directory = self._current_directory if self.scope_button.isChecked() else None
        self.search_requested.emit(query, directory)

    def _update_scope_text(self) -> None:
        if self.scope_button.isChecked() and self._current_directory:
            self.scope_button.setText("Current directory")
            self.scope_button.setToolTip(self._current_directory)
        else:
            self.scope_button.setText("All images")
            self.scope_button.setToolTip("Search the full library")
