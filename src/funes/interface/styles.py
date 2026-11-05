"""Stylesheets for the Funes interface."""

LIGHT_STYLESHEET = """
QMainWindow, QWidget {
    background: #f7f7f4;
    color: #1f2528;
}
QWidget#directoryPanel {
    background: #eceee8;
}
QLabel#panelTitle, QLabel#welcomeTitle {
    font-size: 22px;
    font-weight: 700;
}
QLabel#welcomeStats {
    color: #51605f;
    font-size: 15px;
}
QLabel#contentMessage {
    color: #51605f;
    font-size: 16px;
}
QLabel#warmupStatus {
    color: #51605f;
}
QProgressBar#warmupProgress {
    border: 1px solid #c8d0cc;
    border-radius: 4px;
    max-height: 8px;
    text-align: center;
}
QProgressBar#warmupProgress::chunk {
    background: #3c8d79;
}
QLineEdit {
    background: #ffffff;
    border: 1px solid #c8d0cc;
    border-radius: 6px;
    padding: 9px 12px;
}
QListWidget {
    background: transparent;
    border: 0;
}
QListWidget::item {
    border-radius: 6px;
    padding: 8px;
}
QListWidget::item:selected {
    background: #d7e7e2;
    color: #182320;
}
QPushButton, QToolButton {
    background: #ffffff;
    border: 1px solid #c8d0cc;
    border-radius: 6px;
    padding: 8px 10px;
}
QPushButton:hover, QToolButton:hover {
    background: #edf4f1;
}
QTableWidget {
    background: #ffffff;
    border: 1px solid #d8ded9;
    border-radius: 6px;
    gridline-color: #d8ded9;
}
"""

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background: #171a1c;
    color: #eef2ef;
}
QWidget#directoryPanel {
    background: #202629;
}
QLabel#panelTitle, QLabel#welcomeTitle {
    font-size: 22px;
    font-weight: 700;
}
QLabel#welcomeStats {
    color: #aab8b2;
    font-size: 15px;
}
QLabel#contentMessage {
    color: #aab8b2;
    font-size: 16px;
}
QLabel#warmupStatus {
    color: #aab8b2;
}
QProgressBar#warmupProgress {
    border: 1px solid #3c474b;
    border-radius: 4px;
    max-height: 8px;
    text-align: center;
}
QProgressBar#warmupProgress::chunk {
    background: #74b7a6;
}
QLineEdit {
    background: #252b2e;
    border: 1px solid #3c474b;
    border-radius: 6px;
    color: #eef2ef;
    padding: 9px 12px;
}
QListWidget {
    background: transparent;
    border: 0;
}
QListWidget::item {
    border-radius: 6px;
    padding: 8px;
}
QListWidget::item:selected {
    background: #38504b;
    color: #f7fbf8;
}
QPushButton, QToolButton {
    background: #252b2e;
    border: 1px solid #3c474b;
    border-radius: 6px;
    color: #eef2ef;
    padding: 8px 10px;
}
QPushButton:hover, QToolButton:hover {
    background: #30393c;
}
QTableWidget {
    background: #202629;
    border: 1px solid #3c474b;
    border-radius: 6px;
    color: #eef2ef;
    gridline-color: #3c474b;
}
"""
