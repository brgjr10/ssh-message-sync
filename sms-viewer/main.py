import sys
import os
import re
import json
import glob
from datetime import datetime
from PySide6.QtCore import Qt, QSize, QPropertyAnimation, QEasingCurve, QTimer
from PySide6.QtGui import QFont, QFontMetrics, QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QLineEdit, QPushButton, QMessageBox,
    QScrollArea, QFrame, QSplitter, QSizePolicy, QDialog
)

LOG_DIR = os.path.expanduser("~/.local/share/sms-notify/logs")
LAST_CONTACT_FILE = os.path.expanduser("~/.local/share/sms-notify/last-contact")
CONTACTS_FILE = os.path.expanduser("~/.config/sms-notify/contacts.json")

LINE_RE = re.compile(r"\[(.*?)\]\s*From:\s*([^|]+?)\s*\|\s*Participants:\s*([^|]+?)\s*\|\s*(.*)")
OLD_LINE_RE = re.compile(r"\[(.*?)\]\s*From:\s*([^|]+?)\s*\|\s*(.*)")

DIALOG_STYLESHEET = """
QDialog { background-color: #1C1C1E; }
QLabel { color: #FFFFFF; }
QPushButton {
    background-color: #262629;
    color: #FFFFFF;
    border: 1px solid #3A3A3C;
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 13px;
}
QPushButton:hover { background-color: #3A3A3C; }
QPushButton:pressed { background-color: #0A84FF; border-color: #0A84FF; }
QLineEdit {
    background-color: #262629;
    border: 1px solid #3A3A3C;
    border-radius: 8px;
    padding: 7px 10px;
    color: #FFFFFF;
    font-size: 13px;
    selection-background-color: #0A84FF;
}
QListWidget {
    background-color: #161618;
    border: 1px solid #2C2C2E;
    border-radius: 10px;
    outline: none;
}
QListWidget::item { padding: 8px 10px; border-radius: 8px; }
QListWidget::item:selected { background-color: #0A84FF; color: #FFFFFF; }
QScrollArea { background-color: #1C1C1E; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px 0px 2px 0px; }
QScrollBar::handle:vertical { background: #3A3A3C; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
"""


def normalize_number(number):
    digits = re.sub(r"\D", "", str(number))
    if digits.startswith("1") and len(digits) == 11:
        digits = digits[1:]
    return digits


def load_contacts():
    try:
        with open(CONTACTS_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    contacts = {}
    for number, name in raw.items():
        name = str(name).strip()
        number = normalize_number(number)
        if number and name:
            contacts[number] = name
    return contacts


def save_contacts(contacts):
    os.makedirs(os.path.dirname(CONTACTS_FILE), exist_ok=True)
    tmp = CONTACTS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(contacts, f, indent=2)
        f.write("\n")
    os.replace(tmp, CONTACTS_FILE)


def parse_log_line(line, contacts=None):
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

    if contacts:
        sender = contacts.get(sender, sender) if sender.isdigit() else sender
        participant_list = [contacts.get(p, p) if p.isdigit() else p for p in participant_list]
        participants = ", ".join(participant_list)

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


def load_messages(contacts=None):
    conversations = {}
    if not os.path.isdir(LOG_DIR):
        return conversations
    for path in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                parsed = parse_log_line(line, contacts)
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


def collect_unknown_senders(contacts):
    senders = {}
    if not os.path.isdir(LOG_DIR):
        return senders
    for path in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                parsed = parse_log_line(line)
                if not parsed:
                    continue
                sender = parsed["sender"]
                if sender.isdigit() and sender not in contacts:
                    senders[sender] = max(senders.get(sender, parsed["timestamp"]), parsed["timestamp"])
    return senders


def get_last_contact():
    if os.path.isfile(LAST_CONTACT_FILE):
        with open(LAST_CONTACT_FILE, "r", encoding="utf-8") as f:
            return f.read().strip() or None
    return None


class MessageBubble(QFrame):
    def __init__(self, text, time_str, is_me=False, sender=None, hover_callback=None):
        super().__init__()
        self.is_me = is_me
        self._hover_callback = hover_callback
        self._highlighted = False
        self._hover_timer = QTimer(self)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.setInterval(550)
        self._hover_timer.timeout.connect(self._on_long_hover)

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

        self.bubble = QLabel(text)
        self.bubble.setWordWrap(True)
        self.bubble.setMaximumWidth(420)
        self.bubble.setFont(QFont("Inter", 11))
        self.bubble.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.time_lbl = QLabel(time_str)
        self.time_lbl.setFont(QFont("Inter", 8))
        self.time_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)

        container.addWidget(self.bubble)
        container.addWidget(self.time_lbl)

        if is_me:
            layout.addStretch()
            layout.addLayout(container)
        else:
            layout.addLayout(container)
            layout.addStretch()

        self._apply_style(False)

    def _apply_style(self, highlighted):
        if self.is_me:
            background = "#1A73E8" if highlighted else "#0A84FF"
            time_color = "#BDD7FF"
            radius = "border-bottom-right-radius: 4px;"
        else:
            background = "#343438" if highlighted else "#262629"
            time_color = "#8E8E93"
            radius = "border-bottom-left-radius: 4px;"
        self.bubble.setStyleSheet(f"""
            QLabel {{
                background-color: {background};
                color: #FFFFFF;
                border-radius: 16px;
                {radius}
                padding: 10px 14px;
            }}
        """)
        if self.is_me:
            self.time_lbl.setStyleSheet(f"color: {time_color}; padding-right: 6px;")
        else:
            self.time_lbl.setStyleSheet(f"color: {time_color}; padding-left: 6px;")

    def enterEvent(self, event):
        self._hover_timer.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_timer.stop()
        self._set_highlight(False)
        super().leaveEvent(event)

    def _set_highlight(self, highlighted):
        if self._highlighted == highlighted:
            return
        self._highlighted = highlighted
        self._apply_style(highlighted)

    def _on_long_hover(self):
        self._set_highlight(True)
        if self._hover_callback is not None:
            self._hover_callback(self)


class BounceScrollArea(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._bouncing = False
        self._bounce_at_top = False
        self._bounce_min = 0
        self._bounce_max = 0

    def wheelEvent(self, event):
        bar = self.verticalScrollBar()
        delta = event.angleDelta().y()
        if not self._bouncing and bar.maximum() > 0:
            at_top = bar.value() <= 0
            at_bottom = bar.value() >= bar.maximum()
            if (at_top and delta < 0) or (at_bottom and delta > 0):
                self._start_bounce(at_top)
                event.accept()
                return
        super().wheelEvent(event)

    def keyPressEvent(self, event):
        bar = self.verticalScrollBar()
        if not self._bouncing and bar.maximum() > 0:
            at_top = bar.value() <= 0
            at_bottom = bar.value() >= bar.maximum()
            if at_top and event.key() in (Qt.Key_Up, Qt.Key_PageUp, Qt.Key_Home):
                self._start_bounce(True)
                event.accept()
                return
            if at_bottom and event.key() in (Qt.Key_Down, Qt.Key_PageDown, Qt.Key_End):
                self._start_bounce(False)
                event.accept()
                return
        super().keyPressEvent(event)

    def _start_bounce(self, at_top):
        self._bouncing = True
        self._bounce_at_top = at_top
        bar = self.verticalScrollBar()
        self._bounce_min = bar.minimum()
        self._bounce_max = bar.maximum()
        self._apply_bounce_range()
        QTimer.singleShot(0, self._apply_bounce_range)
        QTimer.singleShot(220, self._end_bounce)

    def _apply_bounce_range(self):
        if not self._bouncing:
            return
        bar = self.verticalScrollBar()
        bar.setRange(-20, self._bounce_max + 20)
        bar.setValue(-10 if self._bounce_at_top else self._bounce_max + 10)

    def _end_bounce(self):
        bar = self.verticalScrollBar()
        bar.setRange(self._bounce_min, self._bounce_max)
        bar.setValue(self._bounce_min if self._bounce_at_top else self._bounce_max)
        self._bouncing = False
        self._bounce_at_top = False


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


class ContactsDialog(QDialog):
    def __init__(self, window, initial_phone=None):
        super().__init__(window)
        self.window = window
        self.setWindowTitle("Contacts")
        self.setMinimumWidth(440)
        self.setStyleSheet(DIALOG_STYLESHEET)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel("Contacts")
        title.setStyleSheet("font-size: 16px; font-weight: 600;")
        layout.addWidget(title)

        self.list = QListWidget()
        self.list.setMaximumHeight(220)
        self.list.currentItemChanged.connect(self.on_select)
        layout.addWidget(self.list)

        form = QVBoxLayout()
        form.setSpacing(6)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Name")
        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("Phone number")
        form.addWidget(self.name_edit)
        form.addWidget(self.phone_edit)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.save_button = QPushButton("Save")
        self.delete_button = QPushButton("Delete")
        self.unknown_button = QPushButton("Name unknown senders")
        self.close_button = QPushButton("Close")
        self.save_button.clicked.connect(self.save)
        self.delete_button.clicked.connect(self.delete)
        self.unknown_button.clicked.connect(self.name_unknown_senders)
        self.close_button.clicked.connect(self.accept)
        self.list.itemDoubleClicked.connect(lambda item: self.list.setCurrentItem(item))
        self.name_edit.returnPressed.connect(self.save)
        self.phone_edit.returnPressed.connect(self.save)
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch()
        buttons.addWidget(self.unknown_button)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)

        self._current_number = None
        if initial_phone:
            self._select_number(normalize_number(initial_phone))
        else:
            self.refresh()

    def refresh(self):
        self.list.clear()
        contacts = self.window.contacts
        for number, name in sorted(contacts.items(), key=lambda item: (item[1].lower(), item[0])):
            item = QListWidgetItem(f"{name} — {number}")
            item.setData(Qt.UserRole, number)
            self.list.addItem(item)
        if self._current_number is not None and self._current_number not in contacts:
            self._current_number = None
            self.name_edit.clear()
            self.phone_edit.clear()
            self.phone_edit.setReadOnly(False)
        if self.list.count() > 0 and self._current_number is None:
            self.list.setCurrentRow(0)

    def _select_number(self, number):
        number = normalize_number(number)
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.data(Qt.UserRole) == number:
                self.list.setCurrentRow(i)
                return

    def on_select(self, current, previous):
        if current is None:
            return
        number = current.data(Qt.UserRole)
        self._current_number = number
        self.name_edit.setText(self.window.contacts.get(number, ""))
        self.phone_edit.setText(number)
        self.phone_edit.setReadOnly(True)

    def save(self):
        name = self.name_edit.text().strip()
        number = normalize_number(self.phone_edit.text())
        if not name or not number:
            QMessageBox.warning(self, "Contacts", "Enter both a name and a phone number.")
            return
        contacts = dict(self.window.contacts)
        old = self._current_number
        contacts[number] = name
        if old and old != number:
            contacts.pop(old, None)
        self.window.contacts = contacts
        save_contacts(contacts)
        self.window.refresh_messages(select_key=name)
        self.refresh()
        self._select_number(number)

    def delete(self):
        number = self._current_number or normalize_number(self.phone_edit.text())
        if not number:
            return
        contacts = dict(self.window.contacts)
        contacts.pop(number, None)
        self.window.contacts = contacts
        save_contacts(contacts)
        self.window.refresh_messages()
        self.refresh()
        if self.list.count() > 0:
            self.list.setCurrentRow(0)

    def name_unknown_senders(self):
        dialog = UnknownSendersDialog(self.window, self)
        dialog.exec()
        self.refresh()
        self.window.refresh_messages()


class UnknownSendersDialog(QDialog):
    def __init__(self, window, contacts_dialog):
        super().__init__(window)
        self.window = window
        self.contacts_dialog = contacts_dialog
        self.setWindowTitle("Unknown senders")
        self.setMinimumWidth(420)
        self.setStyleSheet(DIALOG_STYLESHEET)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        hint = QLabel("Numbers from messages that don't have a contact yet. Give them a name to add them.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #D1D1D6; font-size: 12px;")
        layout.addWidget(hint)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.container.setStyleSheet("background-color: #1C1C1E;")
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(8)
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll, 1)

        buttons = QHBoxLayout()
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        buttons.addStretch()
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

        self.build_rows()

    def build_rows(self):
        while self.container_layout.count():
            child = self.container_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        senders = collect_unknown_senders(self.window.contacts)
        if not senders:
            label = QLabel("No unknown senders.")
            label.setStyleSheet("color: #8E8E93;")
            self.container_layout.addWidget(label)
            return
        for number in sorted(senders, key=lambda n: senders[n], reverse=True):
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            number_label = QLabel(number)
            number_label.setStyleSheet("color: #FFFFFF; font-size: 13px; min-width: 120px;")
            row_layout.addWidget(number_label)
            edit = QLineEdit()
            edit.setPlaceholderText("Name")
            row_layout.addWidget(edit, 1)
            add_button = QPushButton("Add")
            add_button.clicked.connect(lambda checked=False, n=number, e=edit: self.add_sender(n, e))
            row_layout.addWidget(add_button)
            self.container_layout.addWidget(row)

    def add_sender(self, number, edit):
        name = edit.text().strip()
        if not name:
            edit.setFocus()
            return
        contacts = dict(self.window.contacts)
        contacts[normalize_number(number)] = name
        self.window.contacts = contacts
        save_contacts(contacts)
        self.window.refresh_messages(select_key=name)
        self.build_rows()
        self.contacts_dialog.refresh()
        self.contacts_dialog._select_number(normalize_number(number))


class iMessageClone(QMainWindow):
    def __init__(self, initial_contact=None):
        super().__init__()
        self.setWindowTitle("SMS Viewer")
        self.resize(900, 620)
        self.setWindowIcon(QIcon.fromTheme("sms-viewer"))
        self.setStyleSheet("background-color: #1C1C1E; color: #FFFFFF;")
        self.initial_contact = initial_contact
        self.contacts = load_contacts()
        self._loaded_contacts = dict(self.contacts)
        self.conversations = load_messages(self.contacts)
        self.current_contact = None
        self.current_label = None
        self._displayed_key = None
        self._displayed_label = None
        self._displayed_count = 0
        self._follow = True
        self._scroll_anim = None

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
        search_bar.textChanged.connect(self.apply_filter)
        side_layout.addWidget(search_bar)
        self.search_bar = search_bar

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
        header_layout.setContentsMargins(14, 0, 10, 0)
        self.header_title = QLabel("Select a conversation")
        self.header_title.setStyleSheet("font-weight: 600; font-size: 14px; border: none;")
        header_layout.addWidget(self.header_title, 1)
        self.contacts_button = QPushButton("Contacts")
        self.contacts_button.clicked.connect(self.open_contacts)
        self.contacts_button.setStyleSheet("""
            QPushButton {
                background-color: #262629;
                border: none;
                border-radius: 8px;
                padding: 5px 10px;
                color: #FFFFFF;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #3A3A3C; }
        """)
        self.name_button = QPushButton("Name contact")
        self.name_button.clicked.connect(self.name_current_contact)
        self.name_button.setStyleSheet(self.contacts_button.styleSheet())
        self.name_button.hide()
        header_layout.addWidget(self.contacts_button)
        header_layout.addWidget(self.name_button)
        chat_layout.addWidget(self.header)

        self.participants_label = QLabel()
        self.participants_label.setStyleSheet("font-size: 11px; color: #8E8E93; border: none; padding-left: 14px; padding-bottom: 4px;")
        self.participants_label.setWordWrap(True)
        self.participants_label.hide()
        chat_layout.addWidget(self.participants_label)

        self.scroll = BounceScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none; background-color: #1C1C1E;")
        self.msg_container = QWidget()
        self.msg_layout = QVBoxLayout(self.msg_container)
        self.msg_layout.setAlignment(Qt.AlignTop)
        self.msg_layout.setSpacing(6)
        self.msg_layout.setContentsMargins(12, 16, 12, 16)
        self.scroll.setWidget(self.msg_container)
        chat_layout.addWidget(self.scroll)
        self.scroll.verticalScrollBar().valueChanged.connect(self._on_scrollbar_value_changed)

        splitter.addWidget(sidebar)
        splitter.addWidget(chat_area)
        splitter.setStretchFactor(1, 1)
        self.setCentralWidget(splitter)

        self.populate_sidebar(select_first=True)

        if self.initial_contact:
            self.select_contact(self.initial_contact)

        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(2000)
        self.refresh_timer.timeout.connect(self.refresh_messages)
        self.refresh_timer.start()

    def _signature(self, conversations):
        entries = []
        for key, conv in conversations.items():
            messages = conv["messages"]
            entries.append((
                key,
                conv["label"],
                conv["is_group"],
                len(messages),
                messages[-1]["timestamp"] if messages else None,
            ))
        return tuple(sorted(entries))

    def _item_for_key(self, key):
        for i in range(self.contact_list.count()):
            item = self.contact_list.item(i)
            if item.data(Qt.UserRole) == key:
                return item
        return None

    def apply_filter(self):
        query = self.search_bar.text().strip().lower()
        for i in range(self.contact_list.count()):
            item = self.contact_list.item(i)
            key = item.data(Qt.UserRole)
            conv = self.conversations.get(key)
            if conv is None:
                item.setHidden(True)
                continue
            if not query:
                item.setHidden(False)
                continue
            text = conv["label"] + "\n" + "\n".join(m["message"] for m in conv["messages"])
            item.setHidden(query not in text.lower())
        current = self.contact_list.currentItem()
        if current is not None and current.isHidden():
            for i in range(self.contact_list.count()):
                item = self.contact_list.item(i)
                if not item.isHidden():
                    self.contact_list.setCurrentRow(i)
                    break

    def populate_sidebar(self, keep_key=None, keep_label=None, select_first=False):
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
        self.apply_filter()

        target = None
        if keep_key is not None and self._item_for_key(keep_key) is not None:
            target = keep_key
        elif keep_label is not None:
            matches = [k for k, conv in self.conversations.items() if conv["label"] == keep_label]
            if len(matches) == 1:
                target = matches[0]
        if target is None and select_first and self.contact_list.count() > 0:
            target = self.contact_list.item(0).data(Qt.UserRole)
        if target is not None:
            item = self._item_for_key(target)
            if item is not None:
                self.contact_list.setCurrentItem(item)

    def find_key_for_name(self, name, conversations=None):
        conversations = self.conversations if conversations is None else conversations
        if name in conversations:
            return name
        for key, conv in conversations.items():
            if conv["is_group"] and name in [p.strip() for p in conv["label"].split(",")]:
                return key
        for key, conv in conversations.items():
            if not conv["is_group"] and conv["label"] == name:
                return key
        return None

    def refresh_contact_choice(self, select_key=None):
        new_conversations = load_messages(self.contacts)
        contacts_changed = self.contacts != self._loaded_contacts
        if select_key is None and not contacts_changed and self._signature(new_conversations) == self._signature(self.conversations):
            return
        old_key = self.current_contact
        old_label = self.current_label
        if select_key is not None:
            target = self.find_key_for_name(select_key, new_conversations)
            if target is None and old_key in new_conversations:
                target = old_key
        else:
            target = old_key if old_key in new_conversations else None
            if target is None and old_label is not None:
                matches = [k for k, conv in new_conversations.items() if conv["label"] == old_label]
                if len(matches) == 1:
                    target = matches[0]
        self.conversations = new_conversations
        self._loaded_contacts = dict(self.contacts)
        self.populate_sidebar(keep_key=target)
        if target is None and self.contact_list.count() > 0:
            self.contact_list.setCurrentRow(0)

    def refresh_messages(self, select_key=None):
        self.refresh_contact_choice(select_key)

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
        item = self._item_for_key(key)
        if item is not None:
            self.contact_list.setCurrentItem(item)

    def on_contact_changed(self, current, previous):
        if current is None:
            return
        key = current.data(Qt.UserRole)
        conv = self.conversations.get(key)
        if conv is None:
            return
        switching = key != self._displayed_key
        if key == self._displayed_key and conv["label"] == self._displayed_label and len(conv["messages"]) == self._displayed_count:
            return
        self.current_contact = key
        self.current_label = conv["label"]
        self._displayed_key = key
        self._displayed_label = conv["label"]
        self._displayed_count = len(conv["messages"])
        label = conv["label"]
        if conv["is_group"]:
            self.header_title.setText(f"From: {label}")
            self.participants_label.setText(f"Participants: {label}")
            self.participants_label.show()
        else:
            self.header_title.setText(f"From: {label}")
            self.participants_label.hide()
        if switching:
            self._follow = True
        self.clear_messages()
        for msg in conv["messages"]:
            self.add_message(msg["message"], msg["time_str"], is_me=False, sender=msg["sender"])
        should_scroll = switching or self._follow
        if should_scroll:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda: self._scroll_to_bottom(animated=True))
            timer.start(0)
        self._update_header_buttons()

    def _update_header_buttons(self):
        numeric = bool(self.current_contact and self.current_contact.isdigit())
        self.name_button.setVisible(numeric and self.current_contact not in self.contacts)
        self.contacts_button.setVisible(True)

    def clear_messages(self):
        while self.msg_layout.count():
            child = self.msg_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def add_message(self, text, time_str, is_me=False, sender=None):
        bubble = MessageBubble(
            text,
            time_str,
            is_me,
            sender,
            hover_callback=self.scroll_bubble_into_view,
        )
        self.msg_layout.addWidget(bubble)

    def _animate_scroll(self, target, duration=250):
        bar = self.scroll.verticalScrollBar()
        if self._scroll_anim is not None:
            self._scroll_anim.stop()
        self._scroll_anim = QPropertyAnimation(bar, b"value", self)
        self._scroll_anim.setDuration(duration)
        self._scroll_anim.setStartValue(bar.value())
        self._scroll_anim.setEndValue(target)
        self._scroll_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._scroll_anim.start()

    def _scroll_to_bottom(self, animated=True, retries=0):
        bar = self.scroll.verticalScrollBar()
        if bar.maximum() <= 0 and self.msg_layout.count() > 0 and retries < 10:
            QTimer.singleShot(0, lambda: self._scroll_to_bottom(animated, retries + 1))
            return
        if not animated:
            bar.setValue(bar.maximum())
            return
        self._animate_scroll(bar.maximum(), 250)

    def _on_scrollbar_value_changed(self, value):
        bar = self.scroll.verticalScrollBar()
        if bar.maximum() <= 0:
            return
        if value >= bar.maximum() - 3:
            self._follow = True
        elif value < bar.maximum() - 60:
            self._follow = False

    def _scroll_target_for(self, bubble, margin=32):
        bar = self.scroll.verticalScrollBar()
        geom = bubble.geometry()
        top = geom.top()
        bottom = geom.bottom()
        viewport_h = self.scroll.viewport().height()
        target = bar.value()
        if top < bar.value() + margin:
            target = bar.value() - (bar.value() + margin - top)
        elif bottom > bar.value() + viewport_h - margin:
            target = bar.value() + (bottom - (bar.value() + viewport_h - margin))
        return max(0, min(target, bar.maximum()))

    def _bubble_visible(self, bubble):
        bar = self.scroll.verticalScrollBar()
        geom = bubble.geometry()
        vp_h = self.scroll.viewport().height()
        return geom.top() >= bar.value() - 1 and geom.bottom() <= bar.value() + vp_h + 1

    def scroll_bubble_into_view(self, bubble, duration=250):
        bar = self.scroll.verticalScrollBar()
        if bar.maximum() <= 0:
            return
        target = self._scroll_target_for(bubble)
        if target == bar.value():
            return
        self._animate_scroll(target, duration)
        attempts = getattr(bubble, "_scroll_attempts", 0) + 1
        bubble._scroll_attempts = attempts
        if attempts > 2:
            return

        def verify():
            if not self._bubble_visible(bubble):
                self.scroll_bubble_into_view(bubble, 150)

        QTimer.singleShot(duration + 120, verify)

    def open_contacts(self, initial_phone=None):
        dialog = ContactsDialog(self, initial_phone=initial_phone)
        dialog.exec()
        self.refresh_messages()

    def name_current_contact(self):
        if self.current_contact and self.current_contact.isdigit():
            self.open_contacts(initial_phone=self.current_contact)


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