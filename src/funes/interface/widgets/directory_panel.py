"""Directory navigation widgets."""
from __future__ import annotations

from typing import Iterable, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..service import DirectorySummary
from .base import ElideLabel, FunesWidget

IMAGE_COUNT_ROLE = Qt.ItemDataRole.UserRole.value + 1


class DirectoryTreePanel(FunesWidget):
    """Sidebar list of indexed directories."""

    directory_selected = pyqtSignal(str)
    import_requested = pyqtSignal()
    remove_requested = pyqtSignal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(
            parent,
            layout_type=QVBoxLayout,
            margins=(14, 14, 14, 14),
            spacing=10,
        )
        self._selected_directory: Optional[str] = None
        self._items_by_path: dict[str, QListWidgetItem] = {}
        self._rows_by_path: dict[str, DirectoryRowWidget] = {}
        self._importing_directories: set[str] = set()
        self._removing_directories: set[str] = set()
        self.setObjectName("directoryPanel")
        self.setMinimumWidth(260)
        self.setMaximumWidth(360)

        layout = self.layout()
        title = QLabel("Library")
        title.setObjectName("panelTitle")
        layout.addWidget(title)
        self.directory_list = QListWidget()
        self.directory_list.setObjectName("directoryList")
        self.directory_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.directory_list.itemSelectionChanged.connect(self._emit_selected_directory)
        layout.addWidget(self.directory_list, 1)
        self.import_button = QPushButton("Import folder")
        self.import_button.setObjectName("importFolderButton")
        self.import_button.clicked.connect(self.import_requested.emit)
        layout.addWidget(self.import_button)

    @property
    def selected_directory(self) -> Optional[str]:
        return self._selected_directory

    @property
    def current_directory(self) -> Optional[str]:
        return self._selected_directory

    def set_directories(self, directories: Iterable[DirectorySummary]) -> None:
        current_selection = self._selected_directory
        importing_directories = set(self._importing_directories)
        self.directory_list.blockSignals(True)
        self.directory_list.clear()
        self._items_by_path.clear()
        self._rows_by_path.clear()
        for directory in directories:
            self._add_directory_item(
                directory.path,
                directory.image_count,
                directory.path in importing_directories,
                current_selection,
            )
        for directory in sorted(importing_directories - set(self._items_by_path)):
            self._add_directory_item(directory, 0, True, current_selection)
        self.directory_list.blockSignals(False)
        if current_selection not in self._items_by_path:
            self._selected_directory = None

    def mark_importing(self, directory: str, importing: bool) -> None:
        if importing:
            self._importing_directories.add(directory)
        else:
            self._importing_directories.discard(directory)
        item = self._items_by_path.get(directory)
        if item is None:
            if importing:
                self._add_directory_item(directory, 0, True, self._selected_directory)
            return
        image_count = item.data(IMAGE_COUNT_ROLE) or 0
        self._update_directory_item(item, directory, image_count, importing)

    def mark_removing(self, directory: str, removing: bool) -> None:
        if removing:
            self._removing_directories.add(directory)
        else:
            self._removing_directories.discard(directory)
        row = self._rows_by_path.get(directory)
        if row is not None:
            row.set_remove_enabled(not removing)

    def _build_directory_item(
        self, directory: str, image_count: int, importing: bool
    ) -> QListWidgetItem:
        item = QListWidgetItem()
        item.setData(IMAGE_COUNT_ROLE, image_count)
        self._update_directory_item(item, directory, image_count, importing)
        return item

    def _update_directory_item(
        self, item: QListWidgetItem, directory: str, image_count: int, importing: bool
    ) -> None:
        row = self._rows_by_path.get(directory)
        if row is not None:
            row.update(directory, image_count, importing)
            row.set_remove_enabled(directory not in self._removing_directories)

    def _add_directory_item(
        self,
        directory: str,
        image_count: int,
        importing: bool,
        current_selection: Optional[str],
    ) -> None:
        item = self._build_directory_item(directory, image_count, importing)
        item.setData(Qt.ItemDataRole.UserRole, directory)
        row = DirectoryRowWidget(directory, image_count, importing)
        row.selected_requested.connect(lambda path=directory: self._select_row(path))
        row.remove_requested.connect(self.remove_requested.emit)
        row.set_remove_enabled(directory not in self._removing_directories)
        item.setSizeHint(row.sizeHint())
        self.directory_list.addItem(item)
        self.directory_list.setItemWidget(item, row)
        self._items_by_path[directory] = item
        self._rows_by_path[directory] = row
        if directory == current_selection:
            item.setSelected(True)

    def _select_row(self, directory: str) -> None:
        item = self._items_by_path.get(directory)
        if item is not None:
            self.directory_list.setCurrentItem(item)

    def _emit_selected_directory(self) -> None:
        items = self.directory_list.selectedItems()
        if not items:
            self._selected_directory = None
            return
        self._selected_directory = items[0].data(Qt.ItemDataRole.UserRole)
        print(self._selected_directory)
        self.directory_selected.emit(self._selected_directory)


class DirectoryRowWidget(FunesWidget):
    """Directory list row with an optional remove action."""

    selected_requested = pyqtSignal()
    remove_requested = pyqtSignal(str)

    def __init__(
        self,
        directory: str,
        image_count: int,
        importing: bool,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(
            parent,
            layout_type=QHBoxLayout,
            margins=(8, 6, 4, 6),
            spacing=8,
        )
        self._directory = directory
        self.setObjectName("directoryRow")
        layout = self.layout()
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)
        self.path_label = ElideLabel()
        self.path_label.setObjectName("directoryPathLabel")
        self.path_label.setContentsMargins(0, 0, 0, 3)
        self.path_label.setMinimumHeight(35)
        text_layout.addWidget(self.path_label)
        self.count_label = QLabel()
        self.count_label.setObjectName("directoryCountLabel")
        text_layout.addWidget(self.count_label)
        layout.addLayout(text_layout, 1)
        self.remove_button = QToolButton()
        self.remove_button.setObjectName("directoryRemoveButton")
        remove_icon = self.style().standardIcon(
            QStyle.StandardPixmap.SP_DialogDiscardButton
        )
        self.remove_button.setIcon(remove_icon)
        self.remove_button.clicked.connect(self._emit_remove_requested)
        layout.addWidget(self.remove_button)
        self.update(directory, image_count, importing)

    def update(self, directory: str, image_count: int, importing: bool) -> None:
        self._directory = directory
        suffix = "Importing..." if importing else f"{image_count} images"
        self._update_path_label()
        self.count_label.setText(suffix)
        self.setToolTip(directory)
        self.remove_button.setVisible(not importing)
        self.remove_button.setToolTip(f"Remove {directory} from the index")
        self.remove_button.setAccessibleName(f"Remove {directory} from the index")

    def set_remove_enabled(self, enabled: bool) -> None:
        self.remove_button.setEnabled(enabled)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.selected_requested.emit()
        super().mousePressEvent(event)

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._update_path_label()
        super().resizeEvent(event)

    def _update_path_label(self) -> None:
        self.path_label.setText(self._directory)

    def _emit_remove_requested(self) -> None:
        self.remove_requested.emit(self._directory)
