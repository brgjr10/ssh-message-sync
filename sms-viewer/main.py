import sys
import os
import re
import glob
from datetime import datetime
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QLineEdit, QPushButton,
    QScrollArea, QFrame, QSplitter
)

LOG_DIR = os.path.expanduser("~/.local/share/sms-notify/logs")

LINE_RE = re.compile(r"\[(.*?)\]\s*From:\s*([^|]+?)\s*\|\s*(.*)")


def parse_log_line(line):
    line = line.strip()
    if not line:
        return None
    m = LINE_RE.match(line)
    if not m:
        return None
    timestamp_str, from_part, message = m.groups()
    from_part = from_part.strip()
    fm = re.match(r"^(.*?)\s*\((.*?)\)\s*$", from_part)
    if fm:
        number, contact = fm.group(1).strip(), fm.group(2).strip()
    else:
        number, contact = from_part, from_part
    try:
        ts = datetime.strptime(timestamp_str.strip(), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        ts = datetime.now()
    return {
        "timestamp": ts,
        "time_str": ts.strftime("%-I:%M %p"),
        "date_str": ts.strftime("%b %d"),
        "number": number,
        "contact": contact or number,
        "message": message.strip(),
    }


def load_messages():
    conversations = {}
    if not os.path.isdir(LOG_DIR):
        return conversations
    for path in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                parsed = parse_log_line(line)
                if not parsed:
                    continue
                key = parsed["contact"]
                conversations.setdefault(key, []).append(parsed)
    for key in conversations:
        conversations[key].sort(key=lambda m: m["timestamp"])
    return conversations


class MessageBubble(QFrame):
    def __init__(self, text, time_str, is_me=False):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)

        container = QVBoxLayout()
        container.setSpacing(2)
        container.setContentsMargins(0, 0, 0, 0)

        bubble = QLabel(text)
        bubble.setWordWrap(True)
        bubble.setMaximumWidth(420)
        bubble.setFont(QFont("Inter", 11))
        bubble.setTextInteractionFlags(Qt.TextSelectableByMouse)

        time_lbl = QLabel(time_str)
        time_lbl.setFont(QFont("Inter", 8))
        time_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)

        container.addWidget(bubble)
        container.addWidget(time_lbl)

        if is_me:
            bubble.setStyleSheet("""
                QLabel {
                    background-color: #0A84FF;
                    color: #FFFFFF;
                    border-radius: 16px;
                    border-bottom-right-radius: 4px;
                    padding: 10px 14px;
                }
            """)
            time_lbl.setStyleSheet("color: #ADD7FF; padding-right: 6px;")
            layout.addStretch()
            layout.addLayout(container)
        else:
            bubble.setStyleSheet("""
                QLabel {
                    background-color: #262629;
                    color: #FFFFFF;
                    border-radius: 16px;
                    border-bottom-left-radius: 4px;
                    padding: 10px 14px;
                }
            """)
            time_lbl.setStyleSheet("color: #8E8E93; padding-left: 6px;")
            layout.addLayout(container)
            layout.addStretch()


class ConversationItem(QWidget):
    def __init__(self, name, preview, time_str, date_str):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)

        top_row = QHBoxLayout()
        name_lbl = QLabel(name)
        name_lbl.setStyleSheet("font-weight: 600; font-size: 14px; color: #FFFFFF;")
        time_lbl = QLabel(time_str)
        time_lbl.setStyleSheet("font-size: 12px; color: #8E8E93;")
        date_lbl = QLabel(date_str)
        date_lbl.setStyleSheet("font-size: 11px; color: #6E6E73;")
        top_row.addWidget(name_lbl)
        top_row.addStretch()
        top_row.addWidget(time_lbl)
        top_row.addWidget(date_lbl)

        preview_lbl = QLabel(preview)
        preview_lbl.setStyleSheet("font-size: 13px; color: #98989D;")
        preview_lbl.setWordWrap(False)

        layout.addLayout(top_row)
        layout.addWidget(preview_lbl)


class iMessageClone(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Messages")
        self.resize(900, 620)
        self.setStyleSheet("background-color: #1C1C1E; color: #FFFFFF;")

        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet("QSplitter::handle { background-color: #2C2C2E; }")

        sidebar = QWidget()
        sidebar.setMinimumWidth(260)
        sidebar.setMaximumWidth(380)
        sidebar.setStyleSheet("background-color: #161618;")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(10, 12, 10, 10)
        side_layout.setSpacing(10)

        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Search")
        search_bar.setStyleSheet("""
            QLineEdit {
                background-color: #262629;
                border: none;
                border-radius: 8px;
                padding: 7px 12px;
                color: #FFFFFF;
                font-size: 13px;
            }
        """)
        side_layout.addWidget(search_bar)

        self.contact_list = QListWidget()
        self.contact_list.setStyleSheet("""
            QListWidget {
                border: none;
                background-color: transparent;
                outline: none;
            }
            QListWidget::item {
                border-radius: 10px;
                margin-bottom: 4px;
            }
            QListWidget::item:selected {
                background-color: #0A84FF;
            }
            QListWidget::item:hover:!selected {
                background-color: #242426;
            }
        """)
        self.contact_list.currentItemChanged.connect(self.on_contact_changed)
        side_layout.addWidget(self.contact_list)

        chat_area = QWidget()
        chat_layout = QVBoxLayout(chat_area)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)

        self.header = QFrame()
        self.header.setFixedHeight(52)
        self.header.setStyleSheet("background-color: #1C1C1E; border-bottom: 1px solid #2C2C2E;")
        header_layout = QHBoxLayout(self.header)
        self.header_title = QLabel("Select a conversation")
        self.header_title.setStyleSheet("font-weight: 600; font-size: 14px; border: none;")
        header_layout.addWidget(self.header_title)
        chat_layout.addWidget(self.header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none; background-color: #1C1C1E;")
        self.msg_container = QWidget()
        self.msg_layout = QVBoxLayout(self.msg_container)
        self.msg_layout.setAlignment(Qt.AlignTop)
        self.msg_layout.setSpacing(6)
        self.msg_layout.setContentsMargins(12, 16, 12, 16)
        self.scroll.setWidget(self.msg_container)
        chat_layout.addWidget(self.scroll)

        input_bar = QFrame()
        input_bar.setStyleSheet("background-color: #1C1C1E; padding: 8px 12px;")
        input_layout = QHBoxLayout(input_bar)
        input_layout.setContentsMargins(8, 6, 8, 6)

        self.msg_input = QLineEdit()
        self.msg_input.setPlaceholderText("iMessage")
        self.msg_input.returnPressed.connect(self.send_message)
        self.msg_input.setStyleSheet("""
            QLineEdit {
                background-color: #1C1C1E;
                border: 1px solid #3A3A3C;
                border-radius: 18px;
                padding: 8px 16px;
                color: #FFFFFF;
                font-size: 13px;
            }
        """)

        send_btn = QPushButton("↑")
        send_btn.setFixedSize(32, 32)
        send_btn.clicked.connect(self.send_message)
        send_btn.setStyleSheet("""
            QPushButton {
                background-color: #0A84FF;
                color: #FFFFFF;
                border-radius: 16px;
                font-weight: bold;
                font-size: 16px;
            }
            QPushButton:hover { background-color: #0070E0; }
        """)

        input_layout.addWidget(self.msg_input)
        input_layout.addWidget(send_btn)
        chat_layout.addWidget(input_bar)

        splitter.addWidget(sidebar)
        splitter.addWidget(chat_area)
        splitter.setStretchFactor(1, 1)
        self.setCentralWidget(splitter)

        self.conversations = load_messages()
        self.current_contact = None
        self.populate_sidebar()

        if self.contact_list.count() > 0:
            self.contact_list.setCurrentRow(0)

    def populate_sidebar(self):
        self.contact_list.clear()
        for contact, messages in self.conversations.items():
            last = messages[-1]
            preview = last["message"][:60]
            item = QListWidgetItem(self.contact_list)
            widget = ConversationItem(contact, preview, last["time_str"], last["date_str"])
            item.setSizeHint(QSize(0, 72))
            item.setData(Qt.UserRole, contact)
            self.contact_list.addItem(item)
            self.contact_list.setItemWidget(item, widget)

    def on_contact_changed(self, current, previous):
        if current is None:
            return
        contact = current.data(Qt.UserRole)
        self.current_contact = contact
        self.header_title.setText(f"To: {contact}")
        self.clear_messages()
        for msg in self.conversations.get(contact, []):
            self.add_message(msg["message"], msg["time_str"], is_me=False)

    def clear_messages(self):
        while self.msg_layout.count():
            child = self.msg_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def add_message(self, text, time_str, is_me=False):
        bubble = MessageBubble(text, time_str, is_me)
        self.msg_layout.addWidget(bubble)
        QApplication.processEvents()
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def send_message(self):
        text = self.msg_input.text().strip()
        if not text:
            return
        now = datetime.now()
        self.add_message(text, now.strftime("%-I:%M %p"), is_me=True)
        self.msg_input.clear()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Inter", 11))
    window = iMessageClone()
    window.show()
    sys.exit(app.exec())
