"""Shared primitives for interface widgets."""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (
    QFrame,
    QLabel,
    QLayout,
    QStyle,
    QStyleOptionFrame,
    QWidget,
)


class ElideLabel(QLabel):
    _elideMode = Qt.TextElideMode.ElideMiddle

    def elideMode(self):
        return self._elideMode

    def setElideMode(self, mode):
        if self._elideMode != mode and mode != Qt.ElideNone:
            self._elideMode = mode
            self.updateGeometry()

    def minimumSizeHint(self):
        return self.sizeHint()

    def sizeHint(self):
        hint = self.fontMetrics().boundingRect(self.text()).size()
        left, top, right, bottom = self.getContentMargins()
        margin = self.margin() * 2
        return QSize(
            min(100, hint.width()) + left + right + margin,
            min(self.fontMetrics().height(), hint.height()) + top + bottom + margin,
        )

    def paintEvent(self, event):
        painter = QPainter(self)
        option = QStyleOptionFrame()
        self.initStyleOption(option)
        self.style().drawControl(
            QStyle.ControlElement.CE_ShapedFrame, option, painter, self
        )
        margin = self.margin()
        adjustment = self.fontMetrics().horizontalAdvance("x") // 2 - margin
        rect = self.contentsRect().adjusted(
            margin + adjustment, margin, -(margin + adjustment), -margin
        )
        painter.drawText(
            rect,
            self.alignment(),
            self.fontMetrics().elidedText(
                self.text(), self._elideMode, rect.width()
            ),
        )

    def getContentMargins(self):
        margins = self.contentsMargins()
        return margins.left(), margins.top(), margins.right(), margins.bottom()


class FunesWidget(QWidget):
    """Base widget for shared interface components."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        *,
        layout_type: Optional[type[QLayout]] = None,
        margins: Optional[tuple[int, int, int, int]] = None,
        spacing: Optional[int] = None,
        alignment: Optional[Qt.AlignmentFlag] = None,
    ) -> None:
        super().__init__(parent)
        if layout_type is None:
            if margins is not None or spacing is not None or alignment is not None:
                raise ValueError("layout settings require a layout type")
            return

        layout = layout_type(self)
        if margins is not None:
            layout.setContentsMargins(*margins)
        if spacing is not None:
            layout.setSpacing(spacing)
        if alignment is not None:
            layout.setAlignment(alignment)


class Separator(QFrame):
    """Thin vertical separator used between sidebar and content."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.VLine)
        self.setFrameShadow(QFrame.Shadow.Plain)
