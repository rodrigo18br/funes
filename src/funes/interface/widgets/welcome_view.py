"""Library welcome view."""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..service import LibraryStats
from .base import FunesWidget


class WelcomeView(FunesWidget):
    """Default central panel with library stats."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(
            parent,
            layout_type=QVBoxLayout,
            spacing=10,
            alignment=Qt.AlignmentFlag.AlignCenter,
        )
        self.setObjectName("welcomeView")
        layout = self.layout()

        self.title = QLabel("Funes")
        self.title.setObjectName("welcomeTitle")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title)

        self.stats = QLabel()
        self.stats.setObjectName("welcomeStats")
        self.stats.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.stats)

    def set_stats(self, stats: LibraryStats) -> None:
        self.stats.setText(
            f"{stats.image_count} indexed images\n"
            f"{stats.directory_count} imported directories"
        )
