"""Selected image details view."""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..service import ImageRecord
from .base import FunesWidget


class ImageDetailsView(FunesWidget):
    """Details view for a selected image."""

    back_requested = pyqtSignal()
    similar_requested = pyqtSignal(object)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(
            parent,
            layout_type=QVBoxLayout,
            margins=(0, 0, 0, 0),
            spacing=12,
        )
        layout = self.layout()
        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        self.back_button = QPushButton("Back")
        self.back_button.setObjectName("detailsBackButton")
        self.back_button.clicked.connect(self.back_requested.emit)
        actions.addWidget(self.back_button)
        self.similar_button = QPushButton("Similar images")
        self.similar_button.setObjectName("similarImagesButton")
        self.similar_button.clicked.connect(self._request_similar)
        actions.addWidget(self.similar_button)
        actions.addStretch(1)
        layout.addLayout(actions)
        content = QHBoxLayout()
        content.setSpacing(16)
        layout.addLayout(content, 1)
        self.image = QLabel()
        self.image.setObjectName("detailsImage")
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setMinimumSize(360, 280)
        self.image.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        content.addWidget(self.image, 3)
        self.metadata = QTableWidget(0, 2)
        self.metadata.setObjectName("metadataTable")
        self.metadata.setHorizontalHeaderLabels(["Field", "Value"])
        self.metadata.verticalHeader().setVisible(False)
        self.metadata.horizontalHeader().setStretchLastSection(True)
        self.metadata.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.metadata.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        content.addWidget(self.metadata, 2)
        self._record: Optional[ImageRecord] = None
        self._pixmap = QPixmap()

    def set_image(self, record: ImageRecord, metadata: dict[str, str]) -> None:
        self._record = record
        self._pixmap = QPixmap(record.path)
        self._render_pixmap()
        if self._pixmap.isNull():
            self.image.setText("Image file is missing or unreadable.")
        self.metadata.setRowCount(len(metadata))
        for row, (key, value) in enumerate(metadata.items()):
            self.metadata.setItem(row, 0, QTableWidgetItem(key))
            self.metadata.setItem(row, 1, QTableWidgetItem(value))
        self.metadata.resizeColumnsToContents()
        QTimer.singleShot(0, self._reset_metadata_scroll)

    def set_embedding_actions_enabled(self, enabled: bool) -> None:
        self.similar_button.setEnabled(enabled)

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._render_pixmap()
        super().resizeEvent(event)

    def _render_pixmap(self) -> None:
        if self._pixmap.isNull():
            self.image.clear()
            return
        scaled = self._pixmap.scaled(
            self.image.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.image.setPixmap(scaled)

    def _reset_metadata_scroll(self) -> None:
        vertical_scrollbar = self.metadata.verticalScrollBar()
        vertical_scrollbar.setValue(vertical_scrollbar.minimum())
        horizontal_scrollbar = self.metadata.horizontalScrollBar()
        horizontal_scrollbar.setValue(horizontal_scrollbar.minimum())

    def _request_similar(self) -> None:
        if self._record is not None:
            self.similar_requested.emit(self._record)
