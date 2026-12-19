from __future__ import annotations

from pathlib import Path
from unittest import mock

import pytest
from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QMessageBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

import funes.interface.widgets as public_widgets
from funes.interface.constants import (
    LIST_MODE_DIRECTORY,
    LIST_MODE_SIMILAR_IMAGES,
    LIST_MODE_TEXT_SEARCH,
    MODEL_WARMUP_FAILED,
    MODEL_WARMUP_FINISHED,
    MODEL_WARMUP_RUNNING,
)
from funes.interface.main_window import MainWindow
from funes.interface.service import DirectorySummary, ImageRecord, InterfaceService, LibraryStats
from funes.interface.styles import DARK_STYLESHEET, LIGHT_STYLESHEET
from funes.interface.widgets import (
    ElideLabel,
    FunesWidget,
    DirectoryContentsView,
    DirectoryRowWidget,
    DirectoryTreePanel,
    ImageDetailsView,
    SearchBar,
    WelcomeView
)


def _service_with_library(
    image_count: int = 0,
    directory_count: int = 0,
    directories: list[DirectorySummary] | None = None,
) -> InterfaceService:
    service = mock.create_autospec(InterfaceService, instance=True)
    service.library_stats.return_value = LibraryStats(
        image_count=image_count,
        directory_count=directory_count,
    )
    service.directory_listing.return_value = directories or []
    return service


def test_widgets_package_reexports_public_api() -> None:
    expected_exports = {
        "DirectoryContentsView",
        "DirectoryRowWidget",
        "DirectoryTreePanel",
        "ElideLabel",
        "FunesWidget",
        "IMAGE_COUNT_ROLE",
        "ImageDetailsView",
        "SearchBar",
        "Separator",
        "WelcomeView",
    }

    assert set(public_widgets.__all__) == expected_exports
    assert public_widgets.DirectoryContentsView is DirectoryContentsView
    assert public_widgets.DirectoryRowWidget is DirectoryRowWidget
    assert public_widgets.DirectoryTreePanel is DirectoryTreePanel
    assert public_widgets.ElideLabel is ElideLabel
    assert public_widgets.ImageDetailsView is ImageDetailsView


def test_funes_widget_preserves_parent(qtbot) -> None:
    parent = QWidget()
    qtbot.addWidget(parent)

    widget = FunesWidget(parent)

    assert widget.parentWidget() is parent


@pytest.mark.parametrize("layout_type", [QVBoxLayout, QHBoxLayout])
def test_funes_widget_creates_requested_layout(qtbot, layout_type) -> None:
    widget = FunesWidget(layout_type=layout_type)
    qtbot.addWidget(widget)

    assert isinstance(widget.layout(), layout_type)


def test_funes_widget_applies_layout_settings(qtbot) -> None:
    widget = FunesWidget(
        layout_type=QVBoxLayout,
        margins=(1, 2, 3, 4),
        spacing=5,
        alignment=Qt.AlignmentFlag.AlignCenter,
    )
    qtbot.addWidget(widget)
    layout = widget.layout()
    margins = layout.contentsMargins()

    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (
        1,
        2,
        3,
        4,
    )
    assert layout.spacing() == 5
    assert layout.alignment() == Qt.AlignmentFlag.AlignCenter


def test_funes_widget_preserves_layout_defaults(qtbot) -> None:
    expected_widget = QWidget()
    expected_layout = QVBoxLayout(expected_widget)
    qtbot.addWidget(expected_widget)
    widget = FunesWidget(layout_type=QVBoxLayout)
    qtbot.addWidget(widget)
    layout = widget.layout()

    assert layout.contentsMargins() == expected_layout.contentsMargins()
    assert layout.spacing() == expected_layout.spacing()
    assert layout.alignment() == expected_layout.alignment()


@pytest.mark.parametrize(
    (
        "widget_type",
        "args",
        "layout_type",
        "expected_margins",
        "expected_spacing",
        "expected_alignment",
        "expected_stretches",
    ),
    [
        pytest.param(
            DirectoryTreePanel,
            (),
            QVBoxLayout,
            (14, 14, 14, 14),
            10,
            None,
            ((1, 1),),
            id="directory-tree-panel",
        ),
        pytest.param(
            DirectoryRowWidget,
            ("/photos", 3, False),
            QHBoxLayout,
            (8, 6, 4, 6),
            8,
            None,
            ((0, 1),),
            id="directory-row",
        ),
        pytest.param(
            SearchBar,
            (),
            QHBoxLayout,
            (0, 0, 0, 0),
            8,
            None,
            ((0, 1),),
            id="search-bar",
        ),
        pytest.param(
            DirectoryContentsView,
            (),
            QVBoxLayout,
            (0, 0, 0, 0),
            12,
            None,
            ((1, 1),),
            id="directory-contents",
        ),
        pytest.param(
            ImageDetailsView,
            (),
            QVBoxLayout,
            (0, 0, 0, 0),
            12,
            None,
            ((1, 1),),
            id="image-details",
        ),
        pytest.param(
            WelcomeView,
            (),
            QVBoxLayout,
            None,
            10,
            Qt.AlignmentFlag.AlignCenter,
            (),
            id="welcome-view",
        ),
    ],
)
def test_migrated_widget_layout_configuration(
    qtbot,
    widget_type,
    args,
    layout_type,
    expected_margins,
    expected_spacing,
    expected_alignment,
    expected_stretches,
) -> None:
    widget = widget_type(*args)
    qtbot.addWidget(widget)
    layout = widget.layout()
    margins = layout.contentsMargins()

    if expected_margins is None:
        default_widget = QWidget()
        default_layout = layout_type(default_widget)
        qtbot.addWidget(default_widget)
        expected_margins = default_layout.contentsMargins()
    else:
        expected_margins = type(margins)(*expected_margins)

    assert isinstance(layout, layout_type)
    assert margins == expected_margins
    assert layout.spacing() == expected_spacing
    if expected_alignment is None:
        assert not layout.alignment()
    else:
        assert layout.alignment() == expected_alignment
    for index, stretch in expected_stretches:
        assert layout.stretch(index) == stretch


def test_image_details_preserves_nested_layout_stretches(qtbot) -> None:
    widget = ImageDetailsView()
    qtbot.addWidget(widget)
    layout = widget.layout()
    actions = layout.itemAt(0).layout()
    content = layout.itemAt(1).layout()

    assert actions.stretch(2) == 1
    assert content.stretch(0) == 3
    assert content.stretch(1) == 2


def test_main_window_constructs_shell(qtbot, tmp_path) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )

    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    assert window.windowTitle() == "Funes"
    assert window.directory_panel.directory_list.count() == 1
    assert window.welcome_view.stats.text() == (
        "3 indexed images\n1 imported directories"
    )


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_starts_model_warmup_worker_after_show(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library()
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.show()
    qtbot.waitUntil(lambda: run_worker.called)

    call = run_worker.call_args.args[1]
    service.warmup_models.return_value = object()
    assert call() is service.warmup_models.return_value
    service.warmup_models.assert_called_once_with()
    assert window.model_warmup_state == MODEL_WARMUP_RUNNING


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_shows_model_warmup_loading_indication(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library()
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.show()
    qtbot.waitUntil(lambda: run_worker.called)

    assert window.warmup_status.isVisible()
    assert window.warmup_status.text() == "Preparing search models..."
    assert window.warmup_progress.isVisible()
    assert not window.search_bar.input.isEnabled()
    assert not window.directory_panel.import_button.isEnabled()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_successful_model_warmup_clears_loading_indication(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library()

    def run_now(_window, _call, on_finished, _on_failed) -> None:
        on_finished(object())

    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.show()
    qtbot.waitUntil(lambda: window.model_warmup_state == MODEL_WARMUP_FINISHED)

    assert not window.warmup_status.isVisible()
    assert not window.warmup_progress.isVisible()
    assert window.search_bar.input.isEnabled()
    assert window.directory_panel.import_button.isEnabled()
    assert "Search models are ready." in window.statusBar().currentMessage()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_model_warmup_failure_reports_error_and_stays_responsive(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library(directories=[DirectorySummary("/photos", 1)])
    service.directory_contents.return_value = []

    def fail_warmup(_window, _call, _on_finished, on_failed) -> None:
        on_failed("network unavailable")

    run_worker.side_effect = fail_warmup
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.show()
    qtbot.waitUntil(lambda: window.model_warmup_state == MODEL_WARMUP_FAILED)

    assert window.warmup_status.isVisible()
    assert window.warmup_status.text() == "Search models unavailable."
    assert not window.warmup_progress.isVisible()
    assert window.search_bar.input.isEnabled()
    assert window.directory_panel.import_button.isEnabled()
    assert "Model preparation failed: network unavailable" in (
        window.statusBar().currentMessage()
    )


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_search_while_model_warmup_running_reports_wait(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library()
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.show()
    qtbot.waitUntil(lambda: run_worker.called)
    window._search_text("blue chair", None)

    service.search_text.assert_not_called()
    assert "Search models are still being prepared" in (
        window.statusBar().currentMessage()
    )


def test_directory_tree_panel_emits_selected_directory(qtbot) -> None:
    panel = DirectoryTreePanel()
    qtbot.addWidget(panel)
    panel.set_directories([DirectorySummary("/photos", 3)])

    with qtbot.waitSignal(panel.directory_selected) as blocker:
        panel.directory_list.setCurrentRow(0)

    assert blocker.args == ["/photos"]
    assert panel.selected_directory == "/photos"


def test_directory_tree_panel_import_button_emits_request(qtbot) -> None:
    panel = DirectoryTreePanel()
    qtbot.addWidget(panel)

    with qtbot.waitSignal(panel.import_requested):
        qtbot.mouseClick(panel.import_button, Qt.MouseButton.LeftButton)


def test_directory_tree_panel_renders_remove_button_per_indexed_directory(qtbot) -> None:
    panel = DirectoryTreePanel()
    qtbot.addWidget(panel)

    panel.set_directories([
        DirectorySummary("/photos", 3),
        DirectorySummary("/screens", 2),
    ])

    buttons = panel.directory_list.findChildren(QToolButton, "directoryRemoveButton")
    assert len(buttons) == 2
    assert {button.toolTip() for button in buttons} == {
        "Remove /photos from the index",
        "Remove /screens from the index",
    }


def test_directory_tree_panel_hides_remove_button_for_importing_rows(qtbot) -> None:
    panel = DirectoryTreePanel()
    qtbot.addWidget(panel)

    panel.mark_importing("/importing", True)

    row = panel.directory_list.itemWidget(panel.directory_list.item(0))
    button = row.findChild(QToolButton, "directoryRemoveButton")
    assert button is not None
    assert not button.isVisible()


def test_directory_tree_panel_remove_button_emits_directory_without_selecting(qtbot) -> None:
    panel = DirectoryTreePanel()
    qtbot.addWidget(panel)
    panel.set_directories([DirectorySummary("/photos", 3)])
    row = panel.directory_list.itemWidget(panel.directory_list.item(0))
    button = row.findChild(QToolButton, "directoryRemoveButton")

    with qtbot.waitSignal(panel.remove_requested) as blocker:
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)

    assert blocker.args == ["/photos"]
    assert panel.selected_directory is None


def test_directory_tree_panel_row_click_preserves_selection_behavior(qtbot) -> None:
    panel = DirectoryTreePanel()
    qtbot.addWidget(panel)
    panel.set_directories([DirectorySummary("/photos", 3)])
    row = panel.directory_list.itemWidget(panel.directory_list.item(0))

    with qtbot.waitSignal(panel.directory_selected) as blocker:
        qtbot.mouseClick(row, Qt.MouseButton.LeftButton)

    assert blocker.args == ["/photos"]
    assert panel.selected_directory == "/photos"

def test_main_window_selection_updates_search_scope(qtbot, tmp_path) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )
    service.search_text.return_value = []
    service.directory_contents.return_value = []

    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.directory_panel.directory_list.setCurrentRow(0)

    assert window.selected_directory == "/photos"
    assert window.search_bar.scope_button.isEnabled()
    assert window.search_bar.current_directory == "/photos"


@mock.patch("funes.interface.main_window.QMessageBox.question")
def test_main_window_remove_cancellation_does_not_call_service(
    question, qtbot, tmp_path
) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )
    question.return_value = QMessageBox.StandardButton.No
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window._request_remove_directory("/photos")

    service.remove_directory.assert_not_called()
    assert window.directory_panel.directory_list.count() == 1


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
@mock.patch("funes.interface.main_window.QMessageBox.question")
def test_main_window_accepted_removal_calls_service_through_worker(
    question, run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )
    question.return_value = QMessageBox.StandardButton.Yes
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window._request_remove_directory("/photos")

    run_worker.assert_called_once()
    call = run_worker.call_args.args[1]
    service.remove_directory.return_value = 3
    assert call() == 3
    service.remove_directory.assert_called_once_with("/photos")


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
@mock.patch("funes.interface.main_window.QMessageBox.question")
def test_main_window_successful_removal_refreshes_library(
    question, run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )
    service.library_stats.side_effect = [
        LibraryStats(3, 1),
        LibraryStats(0, 0),
    ]
    service.directory_listing.side_effect = [
        [DirectorySummary("/photos", 3)],
        [],
    ]
    question.return_value = QMessageBox.StandardButton.Yes

    def run_now(_window, _call, on_finished, _on_failed) -> None:
        on_finished(3)

    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window._request_remove_directory("/photos")

    assert window.directory_panel.directory_list.count() == 0
    assert window.welcome_view.stats.text() == (
        "0 indexed images\n0 imported directories"
    )


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
@mock.patch("funes.interface.main_window.QMessageBox.question")
def test_main_window_removing_selected_directory_clears_scope_and_welcomes(
    question, run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )
    service.directory_contents.return_value = []
    service.library_stats.side_effect = [
        LibraryStats(3, 1),
        LibraryStats(0, 0),
    ]
    service.directory_listing.side_effect = [
        [DirectorySummary("/photos", 3)],
        [],
    ]

    def run_now(_window, call, on_finished, _on_failed) -> None:
        if service.directory_contents.call_count == 0:
            on_finished(call())
            return
        on_finished(3)

    run_worker.side_effect = run_now
    question.return_value = QMessageBox.StandardButton.Yes
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)
    window.directory_panel.directory_list.setCurrentRow(0)

    window._request_remove_directory("/photos")

    assert window.selected_directory is None
    assert window.search_bar.current_directory is None
    assert not window.search_bar.scope_button.isChecked()
    assert window.stack.currentWidget() == window.welcome_view


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
@mock.patch("funes.interface.main_window.QMessageBox.question")
def test_main_window_removal_failure_preserves_directory_row(
    question, run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )

    def run_now(_window, _call, _on_finished, on_failed) -> None:
        on_failed("database busy")

    run_worker.side_effect = run_now
    question.return_value = QMessageBox.StandardButton.Yes
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window._request_remove_directory("/photos")

    assert window.directory_panel.directory_list.count() == 1
    assert "Remove failed: database busy" in window.statusBar().currentMessage()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
@mock.patch("funes.interface.main_window.QMessageBox.question")
def test_main_window_not_found_removal_keeps_directory_row(
    question, run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )

    def run_now(_window, _call, on_finished, _on_failed) -> None:
        on_finished(0)

    run_worker.side_effect = run_now
    question.return_value = QMessageBox.StandardButton.Yes
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window._request_remove_directory("/photos")

    assert window.directory_panel.directory_list.count() == 1
    assert window.directory_view.message.text() == "This directory is not indexed."


@mock.patch("funes.interface.main_window.QMessageBox.question")
def test_main_window_repeated_remove_click_while_active_is_ignored(
    question, qtbot, tmp_path
) -> None:
    service = _service_with_library(
        image_count=3,
        directory_count=1,
        directories=[DirectorySummary("/photos", 3)],
    )
    question.return_value = QMessageBox.StandardButton.Yes
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)
    window._removing_directories.add("/photos")

    window._request_remove_directory("/photos")

    question.assert_not_called()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
@mock.patch("funes.interface.main_window.QFileDialog.getExistingDirectory")
def test_main_window_import_action_starts_worker_and_marks_busy(
    folder_picker, run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library()
    folder_picker.return_value = str(tmp_path)

    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window._request_import_folder()
    directory_list = window.directory_panel.directory_list
    list_widget = directory_list.item(0).listWidget()
    row_widget = list_widget.itemWidget(list_widget.item(0))

    run_worker.assert_called_once()
    assert directory_list.count() == 1
    assert "Importing..." in row_widget.count_label.text()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_search_results_render(run_worker, qtbot, tmp_path) -> None:
    service = _service_with_library(
        image_count=1,
        directory_count=1,
        directories=[DirectorySummary("/photos", 1)],
    )
    record = ImageRecord("/photos/one.jpg", "one.jpg", "/photos")

    def run_now(_window, _call, on_finished, _on_failed) -> None:
        on_finished([record])

    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window._search_text("blue chair", None)

    assert window.directory_view.image_list.count() == 1
    assert "one.jpg" in window.directory_view.image_list.item(0).text()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_directory_contents_render(run_worker, qtbot, tmp_path) -> None:
    service = _service_with_library(
        image_count=1,
        directory_count=1,
        directories=[DirectorySummary("/photos", 1)],
    )
    record = ImageRecord("/photos/one.jpg", "one.jpg", "/photos")

    def run_now(_window, call, on_finished, _on_failed) -> None:
        service.directory_contents.assert_not_called()
        assert call() == [record]
        on_finished([record])

    service.directory_contents.return_value = [record]
    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.directory_panel.directory_list.setCurrentRow(0)

    service.directory_contents.assert_called_once_with("/photos", limit=10, offset=0)
    assert window.directory_view.image_list.count() == 1
    assert "one.jpg" in window.directory_view.image_list.item(0).text()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_initial_directory_load_failure_shows_error(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library(
        image_count=1,
        directory_count=1,
        directories=[DirectorySummary("/photos", 1)],
    )

    def fail_now(_window, _call, _on_finished, on_failed) -> None:
        on_failed("database busy")

    run_worker.side_effect = fail_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.directory_panel.directory_list.setCurrentRow(0)

    assert window.directory_view.message.text() == "database busy"


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_appends_next_directory_batch(run_worker, qtbot, tmp_path) -> None:
    service = _service_with_library(
        image_count=20,
        directory_count=1,
        directories=[DirectorySummary("/photos", 20)],
    )
    first_batch = [
        ImageRecord(f"/photos/{index}.jpg", f"{index}.jpg", "/photos")
        for index in range(10)
    ]
    second_batch = [ImageRecord("/photos/10.jpg", "10.jpg", "/photos")]
    def run_now(_window, call, on_finished, _on_failed) -> None:
        on_finished(call())

    service.directory_contents.side_effect = [first_batch, second_batch]
    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.directory_panel.directory_list.setCurrentRow(0)
    window._request_next_list_batch()

    assert service.directory_contents.call_args_list == [
        mock.call("/photos", limit=10, offset=0),
        mock.call("/photos", limit=10, offset=10),
    ]
    assert window.directory_view.image_list.count() == 11
    assert "10.jpg" in window.directory_view.image_list.item(10).text()


def test_image_list_view_emits_selected_record(qtbot, tmp_path) -> None:
    image_path = tmp_path / "one.png"
    pixmap = QPixmap(10, 10)
    pixmap.fill(Qt.GlobalColor.red)
    pixmap.save(str(image_path))
    record = ImageRecord(str(image_path), "one.png", str(tmp_path))
    view = DirectoryContentsView()
    qtbot.addWidget(view)
    view.set_images("Results", [record])

    with qtbot.waitSignal(view.image_selected) as blocker:
        view.image_list.itemClicked.emit(view.image_list.item(0))

    assert blocker.args == [record]


def test_image_list_view_appends_records_without_clearing(qtbot, tmp_path) -> None:
    first = ImageRecord("/photos/one.jpg", "one.jpg", "/photos")
    second = ImageRecord("/photos/two.jpg", "two.jpg", "/photos")
    view = DirectoryContentsView()
    qtbot.addWidget(view)

    view.set_images("Results", [first])
    view.append_images("Results", [second])

    assert view.image_list.count() == 2
    assert "one.jpg" in view.image_list.item(0).text()
    assert "two.jpg" in view.image_list.item(1).text()


def test_image_list_view_replacement_resets_scroll_without_requesting_page(
    qtbot,
) -> None:
    view = DirectoryContentsView()
    qtbot.addWidget(view)
    view.resize(240, 180)
    view.show()
    qtbot.waitExposed(view)
    records = [
        ImageRecord(f"/photos/{index}.jpg", f"{index}.jpg", "/photos")
        for index in range(40)
    ]
    view.set_images("First results", records)
    scrollbar = view.image_list.verticalScrollBar()
    qtbot.waitUntil(lambda: scrollbar.maximum() > scrollbar.minimum())
    qtbot.waitUntil(lambda: not view._resetting_scroll)
    scrollbar.setValue(scrollbar.maximum())
    next_batch_requested = mock.Mock()
    view.next_batch_requested.connect(next_batch_requested)

    view.set_images("Replacement results", reversed(records))

    qtbot.waitUntil(lambda: not view._resetting_scroll)
    assert scrollbar.value() == scrollbar.minimum()
    next_batch_requested.assert_not_called()


def test_image_list_view_append_preserves_scroll_position(qtbot) -> None:
    view = DirectoryContentsView()
    qtbot.addWidget(view)
    view.resize(240, 180)
    view.show()
    qtbot.waitExposed(view)
    initial_records = [
        ImageRecord(f"/photos/{index}.jpg", f"{index}.jpg", "/photos")
        for index in range(40)
    ]
    view.set_images("Results", initial_records)
    scrollbar = view.image_list.verticalScrollBar()
    qtbot.waitUntil(lambda: scrollbar.maximum() > scrollbar.minimum())
    qtbot.waitUntil(lambda: not view._resetting_scroll)
    scrollbar.setValue(scrollbar.maximum() // 2)
    previous_position = scrollbar.value()
    next_records = [
        ImageRecord(f"/photos/{index}.jpg", f"{index}.jpg", "/photos")
        for index in range(40, 50)
    ]

    view.append_images("Results", next_records)

    assert scrollbar.value() == previous_position


def test_image_list_view_back_action_is_accessible_and_mode_controlled(qtbot) -> None:
    view = DirectoryContentsView()
    qtbot.addWidget(view)
    back_requested = mock.Mock()
    view.back_requested.connect(back_requested)

    assert view.back_button.isHidden()
    assert view.back_button.objectName() == "similarResultsBackButton"
    assert view.back_button.accessibleName() == "Back from similar images"
    assert view.back_button.toolTip() == "Back to image details"

    view.set_back_visible(True)

    assert not view.back_button.isHidden()
    with qtbot.waitSignal(view.back_requested):
        view.back_button.click()
    back_requested.assert_called_once_with()

    view.set_back_visible(False)

    assert view.back_button.isHidden()


@mock.patch.object(MainWindow, "_start_model_warmup", autospec=True)
@pytest.mark.parametrize(
    ("mode", "state"),
    [
        pytest.param(
            LIST_MODE_DIRECTORY,
            {"directory_scope": "/photos"},
            id="directory",
        ),
        pytest.param(
            LIST_MODE_TEXT_SEARCH,
            {"query": "blue chair"},
            id="text-search",
        ),
        pytest.param(
            LIST_MODE_SIMILAR_IMAGES,
            {"source_image": "/photos/source.jpg"},
            id="similar-images",
        ),
    ],
)
def test_main_window_initial_list_paths_reset_scroll_to_first_result(
    start_model_warmup, qtbot, tmp_path, mode, state
) -> None:
    window = MainWindow(tmp_path / "funes.db", service=_service_with_library())
    qtbot.addWidget(window)
    window.resize(700, 360)
    window.show()
    qtbot.waitExposed(window)
    previous_records = [
        ImageRecord(f"/photos/old-{index}.jpg", f"old-{index}.jpg", "/photos")
        for index in range(40)
    ]
    new_records = [
        ImageRecord(f"/photos/new-{index}.jpg", f"new-{index}.jpg", "/photos")
        for index in range(40)
    ]
    window.directory_view.set_images("Previous results", previous_records)
    window.stack.setCurrentWidget(window.directory_view)
    scrollbar = window.directory_view.image_list.verticalScrollBar()
    qtbot.waitUntil(lambda: scrollbar.maximum() > scrollbar.minimum())
    qtbot.waitUntil(lambda: not window.directory_view._resetting_scroll)
    scrollbar.setValue(scrollbar.maximum() // 2)
    assert scrollbar.value() > scrollbar.minimum()
    window._reset_list_state(mode, "New results", **state)
    request_id = window._list_request_id

    window._finish_list_page(request_id, "New results", True, new_records)

    qtbot.waitUntil(lambda: not window.directory_view._resetting_scroll)
    assert scrollbar.value() == scrollbar.minimum()
    assert window.directory_view.image_records()[0] == new_records[0]
    assert window.directory_view.back_button.isHidden() == (
        mode != LIST_MODE_SIMILAR_IMAGES
    )


def test_image_list_view_requests_next_batch_at_bottom(qtbot) -> None:
    view = DirectoryContentsView()
    qtbot.addWidget(view)
    records = [
        ImageRecord(f"/photos/{index}.jpg", f"{index}.jpg", "/photos")
        for index in range(40)
    ]
    view.set_images("Results", records)
    view.resize(220, 180)
    view.show()
    qtbot.waitExposed(view)
    qtbot.waitUntil(lambda: not view._resetting_scroll)

    with qtbot.waitSignal(view.next_batch_requested):
        scrollbar = view.image_list.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())


def test_main_window_clicking_image_opens_details(qtbot, tmp_path) -> None:
    image_path = tmp_path / "one.png"
    pixmap = QPixmap(10, 10)
    pixmap.fill(Qt.GlobalColor.green)
    pixmap.save(str(image_path))
    record = ImageRecord(str(image_path), "one.png", str(tmp_path))
    service = _service_with_library()
    service.image_metadata.return_value = {"Filename": "one.png"}
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)
    window.directory_view.set_images("Results", [record])
    window.stack.setCurrentWidget(window.directory_view)

    window.directory_view.image_list.itemClicked.emit(window.directory_view.image_list.item(0))

    service.image_metadata.assert_called_once_with(str(image_path))
    assert window.stack.currentWidget() == window.details_view
    assert window.details_view.metadata.item(0, 1).text() == "one.png"


def test_image_details_view_shows_metadata_and_similar_action(qtbot, tmp_path) -> None:
    image_path = tmp_path / "one.png"
    pixmap = QPixmap(10, 10)
    pixmap.fill(Qt.GlobalColor.blue)
    pixmap.save(str(image_path))
    record = ImageRecord(str(image_path), "one.png", str(tmp_path))
    view = ImageDetailsView()
    qtbot.addWidget(view)
    view.set_image(record, {"Filename": "one.png", "Format": "PNG"})

    assert view.metadata.rowCount() == 2
    with qtbot.waitSignal(view.similar_requested) as blocker:
        qtbot.mouseClick(view.similar_button, Qt.MouseButton.LeftButton)

    assert blocker.args == [record]


def test_image_details_view_resets_metadata_scroll_for_new_image(qtbot) -> None:
    view = ImageDetailsView()
    qtbot.addWidget(view)
    view.resize(700, 320)
    view.show()
    qtbot.waitExposed(view)
    first = ImageRecord("/photos/one.jpg", "one.jpg", "/photos")
    second = ImageRecord("/photos/two.jpg", "two.jpg", "/photos")
    metadata = {f"Field {index}": f"Value {index}" for index in range(50)}
    view.set_image(first, metadata)
    scrollbar = view.metadata.verticalScrollBar()
    qtbot.waitUntil(lambda: scrollbar.maximum() > scrollbar.minimum())
    scrollbar.setValue(scrollbar.maximum())

    view.set_image(second, metadata)

    qtbot.waitUntil(lambda: scrollbar.value() == scrollbar.minimum())


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_similar_action_requests_service_call(run_worker, qtbot, tmp_path) -> None:
    service = _service_with_library()
    source = ImageRecord("/photos/one.jpg", "one.jpg", "/photos")
    match = ImageRecord("/photos/two.jpg", "two.jpg", "/photos")

    def run_now(_window, call, on_finished, _on_failed) -> None:
        assert call() == [match]
        on_finished([match])

    service.similar_images.return_value = [match]
    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window._request_similar_images(source)

    service.similar_images.assert_called_once_with("/photos/one.jpg", limit=10, offset=0)
    assert window._list_mode == LIST_MODE_SIMILAR_IMAGES
    assert window._active_source_image == source.path
    assert window._navigation_stack == []
    assert not window.directory_view.back_button.isHidden()
    assert window.directory_view.image_list.count() == 1
    assert "two.jpg" in window.directory_view.image_list.item(0).text()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_back_from_similar_results_restores_cached_source_details(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library()
    source = ImageRecord("/photos/one.jpg", "one.jpg", "/photos")
    match = ImageRecord("/photos/two.jpg", "two.jpg", "/photos")
    source_metadata = {"Filename": "one.jpg", "Format": "JPEG"}
    match_metadata = {"Filename": "two.jpg", "Format": "JPEG"}
    service.image_metadata.side_effect = [source_metadata, match_metadata]
    service.similar_images.return_value = [match]

    def run_now(_window, call, on_finished, _on_failed) -> None:
        on_finished(call())

    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)
    window.directory_view.set_images("Photos", [source])
    window.stack.setCurrentWidget(window.directory_view)
    window._show_image_details(source)
    window._request_similar_images(source)

    assert not window.directory_view.back_button.isHidden()
    assert window._navigation_stack
    assert window._navigation_stack[-1].record is source

    window._show_image_details(match)
    window.details_view.back_button.click()

    assert window.stack.currentWidget() == window.directory_view

    window.directory_view.back_button.click()

    assert window.stack.currentWidget() == window.details_view
    assert window._current_details_record is source
    assert window.details_view.metadata.item(0, 1).text() == "one.jpg"
    assert service.image_metadata.call_args_list == [
        mock.call(source.path),
        mock.call(match.path),
    ]


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_nested_similar_navigation_restores_b_then_a_results_then_a_details(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library()
    image_a = ImageRecord("/photos/a.jpg", "a.jpg", "/photos")
    image_b = ImageRecord("/photos/b.jpg", "b.jpg", "/photos")
    image_c = ImageRecord("/photos/c.jpg", "c.jpg", "/photos")
    extra_matches = [
        ImageRecord(f"/photos/extra-{index}.jpg", f"extra-{index}.jpg", "/photos")
        for index in range(9)
    ]
    matches_by_source = {
        image_a.path: [image_b, *extra_matches],
        image_b.path: [image_c],
    }
    service.image_metadata.side_effect = lambda path: {
        "Filename": Path(path).name,
    }
    service.similar_images.side_effect = (
        lambda path, limit, offset: matches_by_source[path]
    )

    def run_now(_window, call, on_finished, _on_failed) -> None:
        on_finished(call())

    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)
    window._reset_list_state(
        LIST_MODE_DIRECTORY,
        "Photos",
        directory_scope="/photos",
    )
    window.directory_view.set_images("Photos", [image_a])
    window.stack.setCurrentWidget(window.directory_view)

    window._show_image_details(image_a)
    window._request_similar_images(image_a)
    window._show_image_details(image_b)
    window._request_similar_images(image_b)
    stale_request_id = window._list_request_id

    window.directory_view.back_button.click()

    assert window.stack.currentWidget() == window.details_view
    assert window._current_details_record is image_b

    window._finish_list_page(stale_request_id, "Stale results", True, [image_c])

    assert window.stack.currentWidget() == window.details_view
    assert window._current_details_record is image_b

    window.details_view.back_button.click()

    assert window.stack.currentWidget() == window.directory_view
    assert window._active_source_image == image_a.path
    assert window.directory_view.image_records() == [image_b, *extra_matches]
    assert window._list_offset == 10
    assert window._list_has_more

    window.directory_view.back_button.click()

    assert window.stack.currentWidget() == window.details_view
    assert window._current_details_record is image_a
    assert window.details_view.metadata.item(0, 1).text() == "a.jpg"
    assert service.image_metadata.call_args_list == [
        mock.call(image_a.path),
        mock.call(image_b.path),
    ]


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_similar_navigation_supports_more_than_two_nested_images(
    run_worker, qtbot, tmp_path
) -> None:
    service = _service_with_library()
    images = [
        ImageRecord(f"/photos/{name}.jpg", f"{name}.jpg", "/photos")
        for name in ("a", "b", "c", "d")
    ]
    matches_by_source = {
        images[index].path: [images[index + 1]]
        for index in range(len(images) - 1)
    }
    service.image_metadata.side_effect = lambda path: {"Filename": Path(path).name}
    service.similar_images.side_effect = (
        lambda path, limit, offset: matches_by_source[path]
    )

    def run_now(_window, call, on_finished, _on_failed) -> None:
        on_finished(call())

    run_worker.side_effect = run_now
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)
    window._reset_list_state(
        LIST_MODE_DIRECTORY,
        "Photos",
        directory_scope="/photos",
    )
    window.directory_view.set_images("Photos", [images[0]])
    window.stack.setCurrentWidget(window.directory_view)
    window._show_image_details(images[0])

    for source, match in zip(images, images[1:]):
        window._request_similar_images(source)
        window._show_image_details(match)

    for expected_source, expected_details in (
        (images[2], images[2]),
        (images[1], images[1]),
        (images[0], images[0]),
    ):
        window.details_view.back_button.click()
        assert window.stack.currentWidget() == window.directory_view
        assert window._active_source_image == expected_source.path
        window.directory_view.back_button.click()
        assert window.stack.currentWidget() == window.details_view
        assert window._current_details_record is expected_details


def test_main_window_stale_similar_back_falls_back_to_welcome(qtbot, tmp_path) -> None:
    window = MainWindow(tmp_path / "funes.db", service=_service_with_library())
    qtbot.addWidget(window)
    window._reset_list_state(
        LIST_MODE_SIMILAR_IMAGES,
        "Similar images",
        source_image="/photos/one.jpg",
    )
    window.stack.setCurrentWidget(window.directory_view)

    window.directory_view.back_button.click()

    assert window.stack.currentWidget() == window.welcome_view
    assert window._list_mode is None
    assert window.directory_view.back_button.isHidden()


@pytest.mark.parametrize(
    ("mode", "title", "state"),
    [
        pytest.param(
            LIST_MODE_DIRECTORY,
            "/photos",
            {"directory_scope": "/photos"},
            id="directory",
        ),
        pytest.param(
            LIST_MODE_TEXT_SEARCH,
            'Search: "blue chair" in all images',
            {"query": "blue chair"},
            id="text-search",
        ),
    ],
)
def test_main_window_new_top_level_list_clears_navigation_history(
    qtbot, tmp_path, mode, title, state
) -> None:
    source = ImageRecord("/photos/one.jpg", "one.jpg", "/photos")
    service = _service_with_library()
    service.image_metadata.return_value = {"Filename": source.filename}
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)
    window._show_image_details(source)
    window._push_current_navigation_frame()

    assert window._navigation_stack

    window._reset_list_state(mode, title, **state)

    assert window._list_mode == mode
    assert window._navigation_stack == []
    assert window.directory_view.back_button.isHidden()


@mock.patch.object(MainWindow, "_run_worker", autospec=True)
def test_main_window_later_page_failure_preserves_records(run_worker, qtbot, tmp_path) -> None:
    service = _service_with_library(
        image_count=20,
        directory_count=1,
        directories=[DirectorySummary("/photos", 20)],
    )
    first_batch = [
        ImageRecord(f"/photos/{index}.jpg", f"{index}.jpg", "/photos")
        for index in range(10)
    ]

    def run_page(_window, call, on_finished, on_failed) -> None:
        if service.directory_contents.call_count == 0:
            assert call() == first_batch
            on_finished(first_batch)
            return
        on_failed("database busy")

    service.directory_contents.return_value = first_batch
    run_worker.side_effect = run_page
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    window.directory_panel.directory_list.setCurrentRow(0)
    window._request_next_list_batch()

    assert window.directory_view.image_list.count() == 10
    assert "Could not load more images" in window.statusBar().currentMessage()


def test_main_window_theme_switch_persists(qtbot, tmp_path) -> None:
    QSettings("Funes", "Funes").clear()
    service = _service_with_library()
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    qtbot.mouseClick(window.theme_button, Qt.MouseButton.LeftButton)

    assert window.theme_button.isChecked()
    assert window.styleSheet() == DARK_STYLESHEET
    assert QSettings("Funes", "Funes").value("theme") == "dark"


def test_main_window_applies_extracted_light_style(qtbot, tmp_path) -> None:
    QSettings("Funes", "Funes").clear()
    service = _service_with_library()
    window = MainWindow(tmp_path / "funes.db", service=service)
    qtbot.addWidget(window)

    assert not window.theme_button.isChecked()
    assert window.styleSheet() == LIGHT_STYLESHEET
