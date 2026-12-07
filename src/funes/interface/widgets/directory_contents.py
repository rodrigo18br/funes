"""Directory contents and search results view."""
from __future__ import annotations

from typing import Iterable, Optional

from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..service import ImageRecord
from .base import FunesWidget


class DirectoryContentsView(FunesWidget):
    """Reusable central view for directory contents and search results."""

    image_selected = pyqtSignal(object)
    next_batch_requested = pyqtSignal()
    back_requested = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(
            parent,
            layout_type=QVBoxLayout,
            margins=(0, 0, 0, 0),
            spacing=12,
        )
        layout = self.layout()
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        self.back_button = QPushButton("Back")
        self.back_button.setObjectName("similarResultsBackButton")
        self.back_button.setAccessibleName("Back from similar images")
        self.back_button.setToolTip("Back to image details")
        self.back_button.clicked.connect(self.back_requested.emit)
        self.back_button.setVisible(False)
        header.addWidget(self.back_button)
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.title.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        header.addWidget(self.title, 1)
        layout.addLayout(header)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)
        self.message = QLabel()
        self.message.setObjectName("contentMessage")
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message.setWordWrap(True)
        self.stack.addWidget(self.message)
        self.image_list = QListWidget()
        self.image_list.setObjectName("imageList")
        self.image_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.image_list.setIconSize(QSize(92, 72))
        self.image_list.itemActivated.connect(self._emit_image_selected)
        self.image_list.itemClicked.connect(self._emit_image_selected)
        self.image_list.verticalScrollBar().valueChanged.connect(
            self._request_next_batch_if_at_bottom
        )
        self.stack.addWidget(self.image_list)
        self._loading_more = False
        self._resetting_scroll = False

    def set_directory(self, directory: str, image_count: int) -> None:
        self.title.setText(f"{directory}\n{image_count} indexed images")

    def set_loading(self, title: str, message: str = "Loading...") -> None:
        self.title.setText(title)
        self.message.setText(message)
        self.stack.setCurrentWidget(self.message)
        self._loading_more = False

    def set_error(self, title: str, message: str) -> None:
        self.title.setText(title)
        self.message.setText(message)
        self.stack.setCurrentWidget(self.message)
        self._loading_more = False

    def set_images(self, title: str, images: Iterable[ImageRecord]) -> None:
        records = list(images)
        self._resetting_scroll = True
        self.title.setText(f"{title}\n{len(records)} image{'s' if len(records) != 1 else ''}")
        self.image_list.clear()
        if not records:
            self.message.setText("No images found.")
            self.stack.setCurrentWidget(self.message)
            self._schedule_scroll_reset()
            return
        self.append_images(title, records)
        self.stack.setCurrentWidget(self.image_list)
        self._loading_more = False
        self._schedule_scroll_reset()

    def append_images(self, title: str, images: Iterable[ImageRecord]) -> None:
        records = list(images)
        for record in records:
            self._add_image_item(record)
        total = self.image_list.count()
        self.title.setText(f"{title}\n{total} image{'s' if total != 1 else ''}")
        if total > 0:
            self.stack.setCurrentWidget(self.image_list)
        self._loading_more = False

    def set_loading_more(self, loading: bool) -> None:
        self._loading_more = loading

    def set_back_visible(self, visible: bool) -> None:
        self.back_button.setVisible(visible)

    def image_records(self) -> list[ImageRecord]:
        records = []
        for index in range(self.image_list.count()):
            record = self.image_list.item(index).data(Qt.ItemDataRole.UserRole)
            if isinstance(record, ImageRecord):
                records.append(record)
        return records

    def _add_image_item(self, record: ImageRecord) -> None:
        item = QListWidgetItem()
        item.setText(f"{record.filename}\n{record.directory}")
        item.setToolTip(record.path)
        item.setData(Qt.ItemDataRole.UserRole, record)
        item.setIcon(QIcon(_thumbnail_for_path(record.path)))
        self.image_list.addItem(item)

    def _request_next_batch_if_at_bottom(self, value: int) -> None:
        if (
            self._resetting_scroll
            or self._loading_more
            or self.stack.currentWidget() != self.image_list
        ):
            return
        scrollbar = self.image_list.verticalScrollBar()
        if value == scrollbar.maximum() and scrollbar.maximum() > 0:
            self._loading_more = True
            self.next_batch_requested.emit()

    def _schedule_scroll_reset(self) -> None:
        QTimer.singleShot(0, self._reset_image_list_scroll)

    def _reset_image_list_scroll(self) -> None:
        scrollbar = self.image_list.verticalScrollBar()
        scrollbar.setValue(scrollbar.minimum())
        self._resetting_scroll = False

    def _emit_image_selected(self, item: QListWidgetItem) -> None:
        record = item.data(Qt.ItemDataRole.UserRole)
        if record is not None:
            self.image_selected.emit(record)


def _thumbnail_for_path(image_path: str) -> QPixmap:
    pixmap = QPixmap(image_path)
    if pixmap.isNull():
        placeholder = QPixmap(92, 72)
        placeholder.fill(Qt.GlobalColor.transparent)
        return placeholder
    return pixmap.scaled(
        92,
        72,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
