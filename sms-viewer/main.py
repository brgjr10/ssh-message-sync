import sys
import os
import re
import glob
from datetime import datetime
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QFontMetrics, QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QLineEdit,
    QScrollArea, QFrame, QSplitter, QSizePolicy
)

LOG_DIR = os.path.expanduser("~/.local/share/sms-notify/logs")
LAST_CONTACT_FILE = os.path.expanduser("~/.local/share/sms-notify/last-contact")

LINE_RE = re.compile(r"\[(.*?)\]\s*From:\s*([^|]+?)\s*\|\s*Participants:\s*([^|]+?)\s*\|\s*(.*)")
OLD_LINE_RE = re.compile(r"\[(.*?)\]\s*From:\s*([^|]+?)\s*\|\s*(.*)")


def parse_log_line(line):
    line = line.strip()
    if not line:
        return None
    m = LINE_RE.match(line)
    if m:
        timestamp_str, sender, participants_str, message = m.groups()
        sender = sender.strip()
        participants = participants_str.strip()
        participant_list = [p.strip() for p in participants.split(",") if p.strip()]
    else:
        # Backward compat: old format "[ts] From: <name> | <message>"
        m = OLD_LINE_RE.match(line)
        if not m:
            return None
        timestamp_str, sender, message = m.groups()
        sender = sender.strip()
        if " To: " in sender:
            sender, recipients = sender.split(" To: ", 1)
            sender = sender.strip()
            participants = recipients.strip()
        else:
            participants = sender
        participant_list = [p.strip() for p in participants.split(",") if p.strip()]
    fm = re.match(r"^(.*?)\s*\((.*?)\)\s*$", sender)
    if fm:
        sender = fm.group(2).strip() or fm.group(1).strip()

    try:
        ts = datetime.strptime(timestamp_str.strip(), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        ts = datetime.now()
    return {
        "timestamp": ts,
        "time_str": ts.strftime("%-I:%M %p"),
        "date_str": ts.strftime("%b %d"),
        "sender": sender,
        "participants": participants,
        "participant_list": participant_list,
        "message": message.strip(),
    }


def conversation_info(parsed):
    sender = parsed["sender"]
    participant_list = parsed["participant_list"]
    members = participant_list if sender in participant_list else participant_list + [sender]
    if len(members) > 2:
        key = ", ".join(sorted(members, key=str.lower))
        return key, ", ".join(members), True
    return sender, sender, False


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
                key, label, is_group = conversation_info(parsed)
                conv = conversations.get(key)
                if conv is None:
                    conv = {"label": label, "is_group": is_group, "messages": []}
                    conversations[key] = conv
                elif is_group and not conv["is_group"]:
                    conv["is_group"] = True
                    conv["label"] = label
                conv["messages"].append(parsed)
    for conv in conversations.values():
        conv["messages"].sort(key=lambda m: m["timestamp"])
    return conversations


def get_last_contact():
    if os.path.isfile(LAST_CONTACT_FILE):
        with open(LAST_CONTACT_FILE, "r", encoding="utf-8") as f:
            return f.read().strip() or None
    return None


class MessageBubble(QFrame):
    def __init__(self, text, time_str, is_me=False, sender=None):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)

        container = QVBoxLayout()
        container.setSpacing(2)
        container.setContentsMargins(0, 0, 0, 0)

        if sender:
            sender_lbl = QLabel(sender)
            sender_lbl.setFont(QFont("Inter", 8))
            sender_lbl.setStyleSheet("color: #8E8E93; padding-left: 2px;")
            container.addWidget(sender_lbl)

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


class ElidedLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._full_text = text
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

    def setText(self, text):
        self._full_text = text
        self._update_elided()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided()

    def _update_elided(self):
        metrics = QFontMetrics(self.font())
        elided = metrics.elidedText(self._full_text, Qt.ElideRight, self.width())
        super().setText(elided)


class ConversationItem(QWidget):
    def __init__(self, name, preview, time_str, date_str):
        super().__init__()
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 14, 8)
        layout.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        name_lbl = ElidedLabel(name)
        name_lbl.setStyleSheet("font-weight: 600; font-size: 14px; color: #FFFFFF; background: transparent;")

        time_lbl = QLabel(time_str)
        time_lbl.setStyleSheet("font-size: 12px; color: #D1D1D6; background: transparent;")
        time_lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)

        date_lbl = QLabel(date_str)
        date_lbl.setStyleSheet("font-size: 11px; color: #AEAEB2; background: transparent;")
        date_lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)

        top_row.addWidget(name_lbl, 1)
        top_row.addWidget(time_lbl)
        top_row.addWidget(date_lbl)

        preview_lbl = ElidedLabel(preview)
        preview_lbl.setStyleSheet("font-size: 13px; color: #D1D1D6; background: transparent;")

        layout.addLayout(top_row)
        layout.addWidget(preview_lbl)


class iMessageClone(QMainWindow):
    def __init__(self, initial_contact=None):
        super().__init__()
        self.setWindowTitle("SMS Viewer")
        self.resize(900, 620)
        self.setWindowIcon(QIcon.fromTheme("sms-viewer"))
        self.setStyleSheet("background-color: #1C1C1E; color: #FFFFFF;")
        self.initial_contact = initial_contact

        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet("QSplitter::handle { background-color: #2C2C2E; }")

        sidebar = QWidget()
        sidebar.setMinimumWidth(260)
        sidebar.setMaximumWidth(380)
        sidebar.setStyleSheet("background-color: #161618;")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(10, 8, 10, 10)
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
        self.contact_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.contact_list.setStyleSheet("""
            QListWidget {
                border: none;
                background-color: transparent;
                outline: none;
            }
            QListWidget::item {
                border-radius: 10px;
                margin-bottom: 4px;
                margin-right: 4px;
            }
            QListWidget::item:selected {
                background-color: #0A84FF;
            }
            QListWidget::item:hover:!selected {
                background-color: #242426;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 2px 0px 2px 0px;
            }
            QScrollBar::handle:vertical {
                background: #3A3A3C;
                border-radius: 3px;
                min-height: 24px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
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

        self.participants_label = QLabel()
        self.participants_label.setStyleSheet("font-size: 11px; color: #8E8E93; border: none; padding-left: 14px; padding-bottom: 4px;")
        self.participants_label.setWordWrap(True)
        self.participants_label.hide()
        chat_layout.addWidget(self.participants_label)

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

        splitter.addWidget(sidebar)
        splitter.addWidget(chat_area)
        splitter.setStretchFactor(1, 1)
        self.setCentralWidget(splitter)

        self.conversations = load_messages()
        self.current_contact = None
        self.populate_sidebar()

        if self.contact_list.count() > 0:
            self.contact_list.setCurrentRow(0)

        if self.initial_contact:
            self.select_contact(self.initial_contact)

    def resolve_contact_key(self, contact):
        if not contact:
            return None
        best_key = None
        best_ts = None
        for key, conv in self.conversations.items():
            sender_times = [m["timestamp"] for m in conv["messages"] if m["sender"] == contact]
            if not sender_times:
                continue
            latest = max(sender_times)
            if best_ts is None or latest > best_ts:
                best_ts = latest
                best_key = key
        if best_key is not None:
            return best_key
        for key, conv in self.conversations.items():
            if key == contact or conv["label"] == contact:
                return key
        return None

    def select_contact(self, contact):
        key = self.resolve_contact_key(contact)
        if key is None:
            return
        for i in range(self.contact_list.count()):
            item = self.contact_list.item(i)
            if item.data(Qt.UserRole) == key:
                self.contact_list.setCurrentItem(item)
                return

    def populate_sidebar(self):
        self.contact_list.clear()
        for key, conv in self.conversations.items():
            messages = conv["messages"]
            last = messages[-1]
            preview = " ".join(last["message"].splitlines())
            item = QListWidgetItem(self.contact_list)
            widget = ConversationItem(conv["label"], preview, last["time_str"], last["date_str"])
            item.setSizeHint(QSize(0, 68))
            item.setData(Qt.UserRole, key)
            self.contact_list.addItem(item)
            self.contact_list.setItemWidget(item, widget)

    def on_contact_changed(self, current, previous):
        if current is None:
            return
        key = current.data(Qt.UserRole)
        conv = self.conversations.get(key)
        if conv is None:
            return
        self.current_contact = key
        self.participants = key
        label = conv["label"]
        if conv["is_group"]:
            self.header_title.setText(f"From: {label}")
            self.participants_label.setText(f"Participants: {label}")
            self.participants_label.show()
        else:
            self.header_title.setText(f"From: {label}")
            self.participants_label.hide()
        self.clear_messages()
        for msg in conv["messages"]:
            self.add_message(msg["message"], msg["time_str"], is_me=False, sender=msg["sender"])

    def clear_messages(self):
        while self.msg_layout.count():
            child = self.msg_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def add_message(self, text, time_str, is_me=False, sender=None):
        bubble = MessageBubble(text, time_str, is_me, sender)
        self.msg_layout.addWidget(bubble)
        QApplication.processEvents()
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())


if __name__ == "__main__":
    contact_arg = None
    if "--contact" in sys.argv:
        idx = sys.argv.index("--contact")
        if idx + 1 < len(sys.argv):
            contact_arg = sys.argv[idx + 1]
    if contact_arg is None:
        contact_arg = get_last_contact()

    QGuiApplication.setDesktopFileName("sms-viewer")
    app = QApplication(sys.argv)
    app.setApplicationName("sms-viewer")
    app.setWindowIcon(QIcon.fromTheme("sms-viewer"))
    app.setFont(QFont("Inter", 11))
    window = iMessageClone(initial_contact=contact_arg)
    window.setWindowTitle("SMS Viewer")
    window.show()
    sys.exit(app.exec())
