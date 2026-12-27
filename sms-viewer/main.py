import sys
import os
import re
import json
import glob
from datetime import datetime, date, timedelta
from PySide6.QtCore import Qt, QSize, QEvent, QRectF, QPointF, QPropertyAnimation, QEasingCurve, QTimer, QSettings
from PySide6.QtGui import (
    QFont, QFontMetrics, QGuiApplication, QIcon, QColor, QPainter, QPen, QPixmap,
    QShortcut, QKeySequence
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QLineEdit, QPushButton, QMessageBox,
    QScrollArea, QFrame, QSplitter, QSizePolicy, QDialog, QMenu, QStackedWidget, QComboBox,
    QSpinBox, QCheckBox, QTabWidget, QDialogButtonBox
)

LOG_DIR = os.path.expanduser("~/.local/share/sms-notify/logs")
LAST_CONTACT_FILE = os.path.expanduser("~/.local/share/sms-notify/last-contact")
CONTACTS_FILE = os.path.expanduser("~/.config/sms-notify/contacts.json")

LINE_RE = re.compile(r"\[(.*?)\]\s*From:\s*([^|]+?)\s*\|\s*Participants:\s*([^|]+?)\s*\|\s*(.*)")
OLD_LINE_RE = re.compile(r"\[(.*?)\]\s*From:\s*([^|]+?)\s*\|\s*(.*)")

AVATAR_PALETTE = [
    "#0A84FF", "#5E5CE6", "#BF5AF2", "#FF375F", "#FF9F0A",
    "#FFD60A", "#30D158", "#64D2FF", "#AC8E68", "#FF6482",
]

APP_STYLESHEET = """
QDialog { background-color: #1C1C1E; }
QLabel { color: #FFFFFF; }
QLineEdit {
    background-color: #232327;
    border: 1px solid #2E2E33;
    border-radius: 9px;
    padding: 7px 12px;
    color: #FFFFFF;
    font-size: 13px;
    selection-background-color: #0A84FF;
}
QLineEdit:focus { border-color: #0A84FF; }
QPushButton {
    background-color: #262629;
    color: #FFFFFF;
    border: 1px solid #35353B;
    border-radius: 9px;
    padding: 7px 14px;
    font-size: 13px;
}
QPushButton:hover { background-color: #34343A; }
QPushButton:pressed { background-color: #0A84FF; border-color: #0A84FF; }
QPushButton:disabled { color: #6E6E73; }
QPushButton#AccentButton {
    background-color: #0A84FF;
    border-color: #0A84FF;
    font-weight: 600;
}
QPushButton#AccentButton:hover { background-color: #2E96FF; }
QPushButton#AccentButton:pressed { background-color: #0A6CD6; }
QPushButton#DangerButton { color: #FF6B5E; }
QPushButton#DangerButton:hover { background-color: #3A2626; border-color: #5A3030; }
QPushButton#HeaderButton {
    background-color: transparent;
    border: 1px solid #35353B;
    border-radius: 8px;
    padding: 5px 11px;
    font-size: 12px;
}
QPushButton#HeaderButton:hover { background-color: #2A2A30; }
QPushButton#HeaderButton:pressed { background-color: #0A84FF; border-color: #0A84FF; }
QPushButton#ScrollDownButton {
    background-color: #3A3A40;
    border: 1px solid #4A4A52;
    border-radius: 19px;
    padding: 0px;
    font-size: 15px;
}
QPushButton#ScrollDownButton:hover { background-color: #4A4A52; }
QPushButton#ScrollDownButton:pressed { background-color: #0A84FF; border-color: #0A84FF; }
QListWidget#SidebarList {
    border: none;
    background-color: transparent;
    outline: none;
}
QListWidget#SidebarList::item {
    border-radius: 10px;
    margin-bottom: 2px;
}
QListWidget#SidebarList::item:selected { background-color: #0A84FF; }
QListWidget#SidebarList::item:hover:!selected { background-color: #242428; }
QListWidget#DialogList {
    background-color: #161618;
    border: 1px solid #2C2C2E;
    border-radius: 10px;
    outline: none;
}
QListWidget#DialogList::item { padding: 2px; border-radius: 8px; }
QListWidget#DialogList::item:selected { background-color: #2E96FF; }
QListWidget#DialogList::item:hover:!selected { background-color: #232327; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #3E3E44;
    border-radius: 4px;
    min-height: 28px;
}
QScrollBar::handle:vertical:hover { background: #55555C; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { height: 0px; }
QMessageBox { background-color: #1C1C1E; }
QToolTip {
    background-color: #3A3A40;
    color: #FFFFFF;
    border: none;
    padding: 4px 8px;
}

QTabWidget::pane { border: 1px solid #2C2C2E; background-color: #1C1C1E; }
QTabBar::tab {
    background-color: #232327;
    color: #A0A0A8;
    padding: 8px 16px;
    border: 1px solid #2C2C2E;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    min-width: 80px;
}
QTabBar::tab:selected { background-color: #1C1C1E; color: #FFFFFF; border-bottom: 1px solid #1C1C1E; }
QTabBar::tab:hover:!selected { background-color: #2A2A30; }
QSpinBox {
    background-color: #232327;
    border: 1px solid #2E2E33;
    border-radius: 6px;
    padding: 4px 8px;
    color: #FFFFFF;
    min-width: 60px;
}
QSpinBox:focus { border-color: #0A84FF; }
QSpinBox::up-button, QSpinBox::down-button {
    width: 16px;
    border: none;
    background-color: #2A2A30;
    border-radius: 4px;
}
QCheckBox {
    color: #FFFFFF;
    spacing: 8px;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border: 1px solid #2E2E33;
    border-radius: 4px;
    background-color: #232327;
}
QCheckBox::indicator:checked {
    background-color: #0A84FF;
    border-color: #0A84FF;
}
QComboBox {
    background-color: #232327;
    border: 1px solid #2E2E33;
    border-radius: 6px;
    padding: 4px 8px;
    color: #FFFFFF;
    min-width: 100px;
}
QComboBox:focus { border-color: #0A84FF; }
QComboBox::drop-down { border: none; width: 20px; }
QDialogButtonBox QPushButton {
    background-color: #262629;
    color: #FFFFFF;
    border: 1px solid #35353B;
    border-radius: 8px;
    padding: 6px 14px;
    min-width: 70px;
}
QDialogButtonBox QPushButton:hover { background-color: #34343A; }
QDialogButtonBox QPushButton#AccentButton {
    background-color: #0A84FF;
    border-color: #0A84FF;
    font-weight: 600;
}
QDialogButtonBox QPushButton#AccentButton:hover { background-color: #2E96FF; }
"""



VERSION = "v5"

LIGHT_STYLESHEET = """
QDialog { background-color: #FFFFFF; color: #000000; }
QLabel { color: #000000; }
QLineEdit { background-color: #F5F5F7; color: #000000; border: 1px solid #D1D1D6; border-radius: 9px; padding: 7px 12px; font-size: 13px; }
QLineEdit:focus { border-color: #0A84FF; }
QPushButton { background-color: #F5F5F7; color: #000000; border: 1px solid #D1D1D6; border-radius: 9px; padding: 7px 14px; font-size: 13px; }
QPushButton:hover { background-color: #E5E5EA; }
QPushButton:pressed { background-color: #0A84FF; color: #FFFFFF; }
QPushButton#AccentButton { background-color: #0A84FF; color: #FFFFFF; border-color: #0A84FF; font-weight: 600; }
QPushButton#DangerButton { color: #FF6B5E; }
QPushButton#HeaderButton { background-color: transparent; border: 1px solid #D1D1D6; border-radius: 8px; padding: 5px 11px; font-size: 12px; }
QPushButton#HeaderButton:hover { background-color: #E5E5EA; }
QListWidget#SidebarList { border: none; background-color: transparent; outline: none; }
QListWidget#SidebarList::item { border-radius: 10px; margin-bottom: 2px; }
QListWidget#SidebarList::item:selected { background-color: #0A84FF; }
QListWidget#SidebarList::item:hover:!selected { background-color: #F5F5F7; }
QListWidget#DialogList { background-color: #F5F5F7; border: 1px solid #D1D1D6; border-radius: 10px; outline: none; }
QListWidget#DialogList::item { padding: 2px; border-radius: 8px; }
QListWidget#DialogList::item:selected { background-color: #0A84FF; color: #FFFFFF; }
QListWidget#DialogList::item:hover:!selected { background-color: #E5E5EA; }
QScrollArea { border: none; background-color: #FFFFFF; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #D1D1D6; border-radius: 4px; min-height: 28px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QMessageBox { background-color: #FFFFFF; color: #000000; }

QTabWidget::pane { border: 1px solid #D1D1D6; background-color: #FFFFFF; }
QTabBar::tab {
    background-color: #F5F5F7;
    color: #7C7C84;
    padding: 8px 16px;
    border: 1px solid #D1D1D6;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    min-width: 80px;
}
QTabBar::tab:selected { background-color: #FFFFFF; color: #000000; border-bottom: 1px solid #FFFFFF; }
QTabBar::tab:hover:!selected { background-color: #E5E5EA; }
QSpinBox {
    background-color: #F5F5F7;
    border: 1px solid #D1D1D6;
    border-radius: 6px;
    padding: 4px 8px;
    color: #000000;
    min-width: 60px;
}
QSpinBox:focus { border-color: #0A84FF; }
QSpinBox::up-button, QSpinBox::down-button {
    width: 16px;
    border: none;
    background-color: #E5E5EA;
    border-radius: 4px;
}
QCheckBox {
    color: #000000;
    spacing: 8px;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border: 1px solid #D1D1D6;
    border-radius: 4px;
    background-color: #F5F5F7;
}
QCheckBox::indicator:checked {
    background-color: #0A84FF;
    border-color: #0A84FF;
}
QComboBox {
    background-color: #F5F5F7;
    border: 1px solid #D1D1D6;
    border-radius: 6px;
    padding: 4px 8px;
    color: #000000;
    min-width: 100px;
}
QComboBox:focus { border-color: #0A84FF; }
QComboBox::drop-down { border: none; width: 20px; }
QDialogButtonBox QPushButton {
    background-color: #F5F5F7;
    color: #000000;
    border: 1px solid #D1D1D6;
    border-radius: 8px;
    padding: 6px 14px;
    min-width: 70px;
}
QDialogButtonBox QPushButton:hover { background-color: #E5E5EA; }
QDialogButtonBox QPushButton#AccentButton {
    background-color: #0A84FF;
    border-color: #0A84FF;
    color: #FFFFFF;
    font-weight: 600;
}
QDialogButtonBox QPushButton#AccentButton:hover { background-color: #2E96FF; }
"""


def ui_font(point_size=None, bold=False):
    font = QFont(QApplication.font())
    if point_size is not None:
        font.setPointSize(point_size)
    if bold:
        font.setBold(True)
    return font


def normalize_number(number):
    digits = re.sub(r"\D", "", str(number))
    if digits.startswith("1") and len(digits) == 11:
        digits = digits[1:]
    return digits


def format_number(number):
    raw = str(number)
    digits = normalize_number(raw)
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return raw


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
            current = None
            for line in f:
                line = line.rstrip("\n")
                parsed = parse_log_line(line, contacts)
                if parsed is not None:
                    current = parsed
                    key, label, is_group = conversation_info(parsed)
                    conv = conversations.get(key)
                    if conv is None:
                        conv = {"label": label, "is_group": is_group, "messages": []}
                        conversations[key] = conv
                    elif is_group and not conv["is_group"]:
                        conv["is_group"] = True
                        conv["label"] = label
                    conv["messages"].append(parsed)
                elif current is not None and line.strip():
                    current["message"] += "\n" + line.strip()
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


def friendly_date(ts):
    today = date.today()
    if ts.date() == today:
        return "Today"
    if ts.date() == today - timedelta(days=1):
        return "Yesterday"
    if ts.year == today.year:
        return ts.strftime("%A, %B %-d")
    return ts.strftime("%A, %B %-d, %Y")


def list_time_label(ts):
    today = date.today()
    days = (today - ts.date()).days
    if days <= 0:
        return ts.strftime("%-I:%M %p")
    if days == 1:
        return "Yesterday"
    if days < 7:
        return ts.strftime("%a")
    return ts.strftime("%-m/%-d/%y")


def initials_for(name):
    text = str(name).strip()
    if not text:
        return "?"
    if text.isdigit():
        return "#"
    words = [w for w in re.split(r"[\s,]+", text) if w]
    letters = []
    for w in words:
        ch = w[0].upper()
        if ch.isalpha():
            letters.append(ch)
        if len(letters) == 2:
            break
    if not letters:
        return text[0].upper()
    return "".join(letters)


def avatar_color(name):
    total = sum((i + 1) * ord(ch) for i, ch in enumerate(str(name).lower()))
    return AVATAR_PALETTE[total % len(AVATAR_PALETTE)]


def magnifier_icon(color="#98989F", size=16):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidthF(1.6)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QRectF(1.5, 1.5, size - 7.5, size - 7.5))
    p.drawLine(QPointF(size - 5.2, size - 5.2), QPointF(size - 1.8, size - 1.8))
    p.end()
    return QIcon(pm)


class Avatar(QWidget):
    def __init__(self, name, diameter=36, parent=None):
        super().__init__(parent)
        self._diameter = diameter
        self._color = QColor(avatar_color(name))
        self._initials = initials_for(name)
        self.setFixedSize(diameter, diameter)

    def set_name(self, name):
        self._color = QColor(avatar_color(name))
        self._initials = initials_for(name)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._color)
        p.drawEllipse(self.rect())
        p.setPen(QColor("#FFFFFF"))
        f = QFont(QApplication.font())
        f.setPixelSize(max(9, int(self._diameter * 0.36)))
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._initials)
        p.end()


class MessageBubble(QFrame):
    def __init__(self, text, time_str, is_me=False, sender=None, show_sender=False,
                 show_time=True, max_width=420, hover_callback=None):
        super().__init__()
        self.is_me = is_me
        self._text = text
        self._sender = sender
        self.copy_all_callback = None
        self._max_width = max_width
        self._hover_callback = hover_callback
        self._highlighted = False
        self._hover_timer = QTimer(self)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.setInterval(550)
        self._hover_timer.timeout.connect(self._on_long_hover)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)

        container = QVBoxLayout()
        container.setSpacing(2)
        container.setContentsMargins(0, 0, 0, 0)

        if show_sender and sender:
            sender_lbl = QLabel(sender)
            sender_lbl.setFont(ui_font(9, bold=True))
            sender_lbl.setStyleSheet(f"color: {avatar_color(sender)}; padding-left: 4px;")
            container.addWidget(sender_lbl)

        self.bubble = QLabel(text)
        self.bubble.setWordWrap(True)
        self.bubble.setFont(ui_font(12))
        self.bubble.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        container.addWidget(self.bubble)

        self.time_lbl = QLabel(time_str or "")
        self.time_lbl.setFont(ui_font(9))
        self.time_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.time_lbl.setVisible(bool(show_time and time_str))
        container.addWidget(self.time_lbl)

        if is_me:
            layout.addStretch()
            layout.addLayout(container)
        else:
            layout.addLayout(container)
            layout.addStretch()

        self._resize_to_text()
        self._apply_style(False)

    def _resize_to_text(self):
        fm = QFontMetrics(self.bubble.font())
        lines = self._text.splitlines() or [""]
        natural = max(fm.horizontalAdvance(line) for line in lines)
        width = max(44, min(self._max_width, natural + 32))
        self.bubble.setFixedWidth(width)

    def set_max_width(self, width):
        if width == self._max_width:
            return
        self._max_width = width
        self._resize_to_text()

    def _apply_style(self, highlighted):
        if self.is_me:
            background = "#2E96FF" if highlighted else "#0A84FF"
            time_color = "#BDD7FF"
            radius = "border-bottom-right-radius: 5px;"
        else:
            background = "#3D3D45" if highlighted else "#2A2A30"
            time_color = "#98989F"
            radius = "border-bottom-left-radius: 5px;"
        self.bubble.setStyleSheet(f"""
            QLabel {{
                background-color: {background};
                color: #FFFFFF;
                border-radius: 17px;
                {radius}
                padding: 9px 14px;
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

    def contextMenuEvent(self, event):
        from PySide6.QtWidgets import QApplication
        menu = QMenu(self)
        act_copy = menu.addAction("Copy message text")
        act_all = menu.addAction("Copy all messages in conversation")
        act_sender = menu.addAction("Copy sender")
        chosen = menu.exec(event.globalPos())
        if chosen == act_copy:
            QApplication.clipboard().setText(self._text)
        elif chosen == act_all:
            if callable(self.copy_all_callback):
                self.copy_all_callback()
        elif chosen == act_sender:
            QApplication.clipboard().setText(str(self._sender) if self._sender is not None else "")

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
        self._floating = None
        self.viewport().installEventFilter(self)

    def set_floating_widget(self, widget):
        self._floating = widget
        widget.setParent(self.viewport())
        widget.hide()
        self._position_floating()

    def _position_floating(self):
        if self._floating is None:
            return
        vp = self.viewport()
        self._floating.move(
            vp.width() - self._floating.width() - 14,
            vp.height() - self._floating.height() - 14,
        )

    def eventFilter(self, obj, event):
        if obj is self.viewport() and event.type() == QEvent.Type.Resize:
            self._position_floating()
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_floating()

    def wheelEvent(self, event):
        super().wheelEvent(event)

    def keyPressEvent(self, event):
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
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def setText(self, text):
        self._full_text = text
        self._update_elided()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided()

    def _update_elided(self):
        metrics = QFontMetrics(self.font())
        elided = metrics.elidedText(self._full_text, Qt.TextElideMode.ElideRight, max(0, self.width()))
        super().setText(elided)


class ConversationItem(QWidget):
    def __init__(self, name, preview, time_label):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 12, 8)
        layout.setSpacing(11)

        layout.addWidget(Avatar(name, 40))

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(3)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)

        name_lbl = ElidedLabel(name)
        name_lbl.setFont(ui_font(11, bold=True))
        name_lbl.setStyleSheet("color: #FFFFFF; background: transparent;")

        time_lbl = QLabel(time_label)
        time_lbl.setStyleSheet("font-size: 11px; color: #A0A0A8; background: transparent;")
        time_lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)

        top_row.addWidget(name_lbl, 1)
        top_row.addWidget(time_lbl)

        preview_lbl = ElidedLabel(preview)
        preview_lbl.setStyleSheet("font-size: 12px; color: #9A9AA2; background: transparent;")

        text_col.addLayout(top_row)
        text_col.addWidget(preview_lbl)
        layout.addLayout(text_col, 1)


class ContactsDialog(QDialog):
    def __init__(self, window, initial_phone=None):
        super().__init__(window)
        self.window = window
        self.setWindowTitle("Contacts")
        self.setMinimumWidth(480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        title = QLabel("Contacts")
        title.setStyleSheet("font-size: 17px; font-weight: 700;")
        layout.addWidget(title)

        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Filter contacts")
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.textChanged.connect(self.apply_filter)
        layout.addWidget(self.filter_edit)

        self.list = QListWidget()
        self.list.setObjectName("DialogList")
        self.list.setMaximumHeight(240)
        self.list.currentItemChanged.connect(self.on_select)
        self.list.itemDoubleClicked.connect(lambda item: self.list.setCurrentItem(item))
        layout.addWidget(self.list)

        form_row = QHBoxLayout()
        form_row.setSpacing(8)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Name")
        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("Phone number")
        self.name_edit.returnPressed.connect(self.save)
        self.phone_edit.returnPressed.connect(self.save)
        form_row.addWidget(self.name_edit, 3)
        form_row.addWidget(self.phone_edit, 2)
        layout.addLayout(form_row)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("AccentButton")
        self.delete_button = QPushButton("Delete")
        self.delete_button.setObjectName("DangerButton")
        self.unknown_button = QPushButton("Name unknown senders")
        self.close_button = QPushButton("Close")
        self.save_button.clicked.connect(self.save)
        self.delete_button.clicked.connect(self.delete)
        self.unknown_button.clicked.connect(self.name_unknown_senders)
        self.close_button.clicked.connect(self.accept)
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch()
        buttons.addWidget(self.unknown_button)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)

        self._current_number = None
        self.refresh()
        if initial_phone:
            self._select_number(normalize_number(initial_phone))

    def refresh(self):
        self.list.blockSignals(True)
        self.list.clear()
        contacts = self.window.contacts
        for number, name in sorted(contacts.items(), key=lambda item: (item[1].lower(), item[0])):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, number)
            item.setData(Qt.ItemDataRole.UserRole + 1, f"{name} {number}".lower())
            item.setSizeHint(QSize(0, 46))
            self.list.addItem(item)
            row = QWidget()
            row.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            row.setStyleSheet("background: transparent;")
            h = QHBoxLayout(row)
            h.setContentsMargins(8, 4, 10, 4)
            h.setSpacing(10)
            h.addWidget(Avatar(name, 28))
            name_lbl = QLabel(name)
            name_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
            h.addWidget(name_lbl)
            h.addStretch()
            num_lbl = QLabel(format_number(number))
            num_lbl.setStyleSheet("color: #98989F; font-size: 12px;")
            h.addWidget(num_lbl)
            self.list.setItemWidget(item, row)
        self.list.blockSignals(False)
        if self._current_number is not None and self._current_number in contacts:
            self._select_number(self._current_number)
        elif self.list.count() > 0:
            self.list.setCurrentRow(0)
        else:
            self._current_number = None
            self.name_edit.clear()
            self.phone_edit.clear()
            self.phone_edit.setReadOnly(False)
        self.apply_filter()

    def apply_filter(self, *_):
        query = self.filter_edit.text().strip().lower()
        for i in range(self.list.count()):
            item = self.list.item(i)
            hay = item.data(Qt.ItemDataRole.UserRole + 1) or ""
            item.setHidden(bool(query) and query not in hay)

    def _select_number(self, number):
        number = normalize_number(number)
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == number:
                self.list.setCurrentRow(i)
                return

    def on_select(self, current, previous):
        if current is None:
            return
        number = current.data(Qt.ItemDataRole.UserRole)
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
        self._current_number = number
        self.refresh()

    def delete(self):
        number = self._current_number or normalize_number(self.phone_edit.text())
        if not number:
            return
        contacts = dict(self.window.contacts)
        contacts.pop(number, None)
        self.window.contacts = contacts
        save_contacts(contacts)
        self.window.refresh_messages()
        self._current_number = None
        self.refresh()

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
        self.setMinimumWidth(460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        title = QLabel("Unknown senders")
        title.setStyleSheet("font-size: 17px; font-weight: 700;")
        layout.addWidget(title)

        hint = QLabel("Numbers from messages that don't have a contact yet. Give them a name to add them.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #98989F; font-size: 12px;")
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
            label.setStyleSheet("color: #98989F;")
            self.container_layout.addWidget(label)
            return
        for number in sorted(senders, key=lambda n: senders[n], reverse=True):
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            row_layout.addWidget(Avatar(number, 26))
            number_label = QLabel(format_number(number))
            number_label.setStyleSheet("color: #FFFFFF; font-size: 13px; font-weight: 600; min-width: 120px;")
            row_layout.addWidget(number_label)
            edit = QLineEdit()
            edit.setPlaceholderText("Name")
            row_layout.addWidget(edit, 1)
            add_button = QPushButton("Add")
            add_button.setObjectName("AccentButton")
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
        self.resize(960, 660)
        self.setMinimumSize(760, 480)
        self.setWindowIcon(QIcon.fromTheme("sms-viewer"))
        self.setStyleSheet("QMainWindow, QWidget#ChatArea { background-color: #1C1C1E; color: #FFFFFF; }")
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
        self._bubbles = []

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet("QSplitter::handle { background-color: #2C2C2E; }")
        splitter.setChildrenCollapsible(False)

        sidebar = QWidget()
        sidebar.setMinimumWidth(280)
        sidebar.setMaximumWidth(400)
        sidebar.setStyleSheet("background-color: #161618;")
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(10, 12, 6, 10)
        side_layout.setSpacing(10)

        search_row = QHBoxLayout()
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Search")
        search_bar.setClearButtonEnabled(True)
        search_bar.addAction(magnifier_icon(), QLineEdit.ActionPosition.LeadingPosition)
        search_bar.textChanged.connect(self.apply_filter)
        search_row.addWidget(search_bar, 1)
        person_btn = QPushButton("\U0001F464")
        person_btn.setObjectName("HeaderButton")
        person_btn.setToolTip("Contacts")
        person_btn.clicked.connect(self.open_contacts)
        search_row.addWidget(person_btn)
        side_layout.addLayout(search_row)
        self.search_bar = search_bar

        self.contact_list = QListWidget()
        self.contact_list.setObjectName("SidebarList")
        self.contact_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.contact_list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.contact_list.setUniformItemSizes(False)
        self.contact_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.contact_list.currentItemChanged.connect(self.on_contact_changed)
        side_layout.addWidget(self.contact_list)

        chat_area = QWidget()
        chat_area.setObjectName("ChatArea")
        chat_layout = QVBoxLayout(chat_area)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)

        self.header = QFrame()
        self.header.setObjectName("ChatHeader")
        self.header.setFixedHeight(64)
        self.header.setStyleSheet(
            "QFrame#ChatHeader { background-color: #1C1C1E; border-bottom: 1px solid #2C2C2E; }"
        )
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(14, 0, 12, 0)
        header_layout.setSpacing(11)

        self.header_avatar = Avatar("?", 36)
        self.header_avatar.hide()
        header_layout.addWidget(self.header_avatar)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(1)
        self.header_title = ElidedLabel("Select a conversation")
        self.header_title.setStyleSheet("font-size: 15px; font-weight: 600; color: #FFFFFF;")
        self.header_subtitle = ElidedLabel("")
        self.header_subtitle.setStyleSheet("font-size: 12px; color: #98989F;")
        self.header_subtitle.hide()
        title_col.addWidget(self.header_title)
        title_col.addWidget(self.header_subtitle)
        header_layout.addLayout(title_col, 1)

        self.add_button = QPushButton("+")
        self.add_button.setObjectName("HeaderButton")
        self.add_button.setToolTip("Add contact")
        self.add_button.clicked.connect(self.open_contacts)
        header_layout.addWidget(self.add_button)

        self.options_button = QPushButton("\u2699")
        self.options_button.setObjectName("HeaderButton")
        self.options_button.setToolTip("Options")
        self.options_button.clicked.connect(self.open_settings)
        header_layout.addWidget(self.options_button)

        self.search_btn = QPushButton("\U0001F50D")  # magnifying glass 🔍
        self.search_btn.setObjectName("HeaderButton")
        self.search_btn.setToolTip("Search messages")
        self.search_btn.clicked.connect(self._toggle_chat_search)
        header_layout.addWidget(self.search_btn)

        chat_layout.addWidget(self.header)

        self.chat_search_container = QWidget()
        self.chat_search_container.setMaximumHeight(0)  # collapsible
        cs_layout = QHBoxLayout(self.chat_search_container)
        cs_layout.setContentsMargins(12, 6, 12, 6)
        cs_layout.setSpacing(8)
        self.chat_search = QLineEdit()
        self.chat_search.setPlaceholderText("Search messages")
        self.chat_search.setClearButtonEnabled(True)
        self.chat_search.addAction(magnifier_icon(), QLineEdit.ActionPosition.LeadingPosition)
        self.chat_search.textChanged.connect(self._on_chat_search_changed)
        cs_layout.addWidget(self.chat_search, 1)
        self.chat_count = QLabel("")
        self.chat_count.setStyleSheet("color: #98989F; font-size: 11px;")
        cs_layout.addWidget(self.chat_count)
        chat_close = QPushButton("✕")
        chat_close.setFixedSize(24, 24)
        chat_close.setObjectName("HeaderButton")
        chat_close.setToolTip("Close search")
        chat_close.clicked.connect(self._clear_chat_search)
        cs_layout.addWidget(chat_close)
        self.chat_search_container.hide()
        chat_layout.addWidget(self.chat_search_container)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background-color: #1C1C1E; } QScrollBar:vertical { width: 8px; background: transparent; } QScrollBar::handle:vertical { background: #3A3A3C; border-radius: 4px; min-height: 20px; } QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }")
        self.scroll.verticalScrollBar().setSingleStep(22)
        self.msg_container = QWidget()
        self.msg_container.setStyleSheet("background-color: #1C1C1E;")
        self.msg_layout = QVBoxLayout(self.msg_container)
        self.msg_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.msg_layout.setSpacing(0)
        self.msg_layout.setContentsMargins(12, 16, 12, 18)
        self.scroll.setWidget(self.msg_container)
        chat_layout.addWidget(self.scroll, 1)
        self.scroll.verticalScrollBar().valueChanged.connect(self._on_scrollbar_value_changed)

        self.empty_state = QWidget()
        self.empty_state.setStyleSheet("background-color: #1C1C1E;")
        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setContentsMargins(24, 24, 24, 24)
        empty_layout.setSpacing(8)
        empty_layout.addStretch()
        icon_lbl = QLabel()
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setPixmap(self._chat_icon_pixmap(68))
        empty_layout.addWidget(icon_lbl)
        empty_title = QLabel("No conversation selected")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_title.setStyleSheet("font-size: 15px; font-weight: 600; color: #D1D1D6;")
        empty_layout.addWidget(empty_title)
        empty_hint = QLabel("Pick a conversation from the sidebar, or wait for a new message.")
        empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_hint.setStyleSheet("font-size: 12px; color: #7C7C84;")
        empty_layout.addWidget(empty_hint)
        empty_layout.addStretch()
        self.empty_state.hide()
        chat_layout.addWidget(self.empty_state, 1)

        self.scroll_down_button = QPushButton("\u2193")
        self.scroll_down_button.setObjectName("ScrollDownButton")
        self.scroll_down_button.setFixedSize(38, 38)
        self.scroll_down_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.scroll_down_button.setToolTip("Scroll to latest")
        self.scroll_down_button.clicked.connect(self._jump_to_latest)
        self.scroll_down_button.setParent(self.scroll.viewport())
        self.scroll_down_button.hide()

        splitter.addWidget(sidebar)
        splitter.addWidget(chat_area)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([330, 630])
        self.setCentralWidget(splitter)

        QShortcut(QKeySequence("Ctrl+F"), self).activated.connect(self._focus_search)
        search_esc = QShortcut(QKeySequence("Escape"), self.search_bar)
        search_esc.setContext(Qt.ShortcutContext.WidgetShortcut)
        search_esc.activated.connect(self._clear_search)

        esc_global = QShortcut(QKeySequence("Escape"), self)
        esc_global.setContext(Qt.ShortcutContext.WindowShortcut)
        esc_global.activated.connect(self._on_global_escape)

        self.populate_sidebar(select_first=True)

        if self.initial_contact:
            self.select_contact(self.initial_contact)

        self._sync_empty_state()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(2000)
        self.refresh_timer.timeout.connect(self.refresh_messages)
        self.refresh_timer.start()

    @staticmethod
    def _chat_icon_pixmap(size):
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor("#48484F"))
        pen.setWidthF(3)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        rect = QRectF(size * 0.14, size * 0.16, size * 0.72, size * 0.50)
        p.drawRoundedRect(rect, 16, 16)
        tail = QPen(QColor("#48484F"))
        tail.setWidthF(3)
        tail.setCapStyle(Qt.PenCapStyle.RoundCap)
        tail.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(tail)
        p.drawLine(rect.left() + 14, rect.bottom(), rect.left() + 14, rect.bottom() + 10)
        p.drawLine(rect.left() + 14, rect.bottom() + 10, rect.left() + 28, rect.bottom())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#48484F"))
        dot_y = rect.center().y() - 4
        for i in range(3):
            p.drawEllipse(QRectF(rect.left() + size * 0.16 + i * size * 0.13, dot_y, 8, 8))
        p.end()
        return pm

    def _focus_search(self):
        if self.current_contact is not None and self.chat_search_container.isVisible():
            self.chat_search.setFocus()
            self.chat_search.selectAll()
        elif self.current_contact is not None:
            self._toggle_chat_search()
        else:
            self.search_bar.setFocus()
            self.search_bar.selectAll()

    def _clear_search(self):
        self.search_bar.clear()
        self.search_bar.clearFocus()

    def _on_global_escape(self):
        if self.current_contact is not None and self.chat_search_container.isVisible():
            self._clear_chat_search()
        else:
            self.search_bar.clear()
            self.search_bar.clearFocus()

    def _toggle_chat_search(self):
        if self.current_contact is None:
            return
        visible = not self.chat_search_container.isVisible()
        self.chat_search_container.setVisible(visible)
        if visible:
            self.chat_search_container.setMaximumHeight(16777215)
            self.chat_search.setFocus()
            self.chat_search.selectAll()
            self._on_chat_search_changed(self.chat_search.text())
        else:
            self.chat_search_container.setMaximumHeight(0)
            self._restore_all_bubbles()

    def _clear_chat_search(self):
        self.chat_search.clear()
        self.chat_search_container.hide()
        self._restore_all_bubbles()

    def _on_chat_search_changed(self, text):
        query = text.strip().lower()
        self.chat_count.setText("")
        if not query:
            self._restore_all_bubbles()
            return
        matches = 0
        first_match = None
        for bubble in self._bubbles:
            txt = getattr(bubble, "_text", "")
            if query in txt.lower():
                bubble.setVisible(True)
                bubble.setStyleSheet("QFrame { background-color: rgba(10, 132, 255, 0.18); border-radius: 10px; }")
                matches += 1
                if first_match is None:
                    first_match = bubble
            else:
                bubble.setVisible(False)
                bubble.setStyleSheet("")
        self.chat_count.setText(f"{matches} match{'es' if matches != 1 else ''}")
        if first_match is not None:
            QTimer.singleShot(50, lambda: self.scroll_bubble_into_view(first_match, 150))

    def _restore_all_bubbles(self):
        for bubble in self._bubbles:
            bubble.setVisible(True)
            bubble.setStyleSheet("")

    def _number_for_name(self, name):
        for number, contact_name in self.contacts.items():
            if contact_name == name:
                return number
        return None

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
            if item.data(Qt.ItemDataRole.UserRole) == key:
                return item
        return None

    def apply_filter(self):
        query = self.search_bar.text().strip().lower()
        for i in range(self.contact_list.count()):
            item = self.contact_list.item(i)
            key = item.data(Qt.ItemDataRole.UserRole)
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
        self.contact_list.blockSignals(True)
        self.contact_list.clear()
        ordered = sorted(self.conversations.items(), key=lambda kv: kv[1]["messages"][-1]["timestamp"] if kv[1]["messages"] else datetime.min, reverse=True)
        for key, conv in ordered:
            messages = conv["messages"]
            last = messages[-1]
            preview = " ".join(last["message"].splitlines())
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 68))
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.contact_list.addItem(item)
            widget = ConversationItem(conv["label"], preview, list_time_label(last["timestamp"]))
            self.contact_list.setItemWidget(item, widget)
        self.contact_list.blockSignals(False)
        self.apply_filter()

        target = None
        if keep_key is not None and self._item_for_key(keep_key) is not None:
            target = keep_key
        elif keep_label is not None:
            matches = [k for k, conv in self.conversations.items() if conv["label"] == keep_label]
            if len(matches) == 1:
                target = matches[0]
        if target is None and select_first and self.contact_list.count() > 0:
            target = self.contact_list.item(0).data(Qt.ItemDataRole.UserRole)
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
        self._sync_empty_state()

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

    def _update_header(self, conv):
        label = conv["label"]
        self.header_avatar.set_name(label)
        self.header_avatar.show()
        self.header_title.setText(label)
        subtitle = ""
        if conv["is_group"]:
            members = [p.strip() for p in label.split(",") if p.strip()]
            subtitle = f"{len(members)} participants"
        else:
            key = self.current_contact or ""
            if key.isdigit():
                subtitle = format_number(key)
            else:
                number = self._number_for_name(label)
                if number:
                    subtitle = format_number(number)
        self.header_subtitle.setText(subtitle)
        self.header_subtitle.setVisible(bool(subtitle))
        self.setWindowTitle(f"{label} \u2014 SMS Viewer")

    def _bubble_max_width(self):
        vp = self.scroll.viewport().width()
        if vp < 100:
            vp = 620
        return max(280, min(640, int(vp * 0.64)))

    def _sync_empty_state(self):
        item = self.contact_list.currentItem()
        has_conv = self.current_contact is not None and item is not None
        self.scroll.setVisible(has_conv)
        self.empty_state.setVisible(not has_conv)
        if not has_conv:
            self.scroll_down_button.hide()

    def on_contact_changed(self, current, previous):
        if current is None:
            return
        key = current.data(Qt.ItemDataRole.UserRole)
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
        self._update_header(conv)
        if switching:
            self._follow = True
        ratio = None
        if not self._follow:
            bar = self.scroll.verticalScrollBar()
            ratio = bar.value() / max(bar.maximum(), 1)
        self.scroll_down_button.hide()
        self.clear_messages()
        msgs = conv["messages"]
        prev = None
        for i, msg in enumerate(msgs):
            ts = msg["timestamp"]
            if prev is None or ts.date() != prev["timestamp"].date():
                self.add_date_separator(friendly_date(ts))
                grouped_with_prev = False
            else:
                grouped_with_prev = (
                    msg["sender"] == prev["sender"]
                    and (ts - prev["timestamp"]).total_seconds() <= 300
                )
            nxt = msgs[i + 1] if i + 1 < len(msgs) else None
            continued_by_next = (
                nxt is not None
                and nxt["sender"] == msg["sender"]
                and nxt["timestamp"].date() == ts.date()
                and (nxt["timestamp"] - ts).total_seconds() <= 300
            )
            self.add_message(
                msg["message"],
                msg["time_str"],
                is_me=False,
                sender=msg["sender"],
                show_sender=conv["is_group"] and not grouped_with_prev,
                show_time=not continued_by_next,
                spacing_before=3 if grouped_with_prev else 14,
            )
            prev = msg
        self._sync_empty_state()
        if (not switching) and (not self._follow) and ratio is not None:
            bar = self.scroll.verticalScrollBar()
            new_max = bar.maximum()
            bar.setValue(int(ratio * new_max))
        should_scroll = switching or self._follow
        if should_scroll:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda: self._scroll_to_bottom(animated=True))
            timer.start(0)
        self._update_header_buttons()

    def _update_header_buttons(self):
        numeric = bool(self.current_contact and self.current_contact.isdigit())
        self.add_button.setVisible(numeric and self.current_contact not in self.contacts)

    def clear_messages(self):
        self._bubbles = []
        while self.msg_layout.count():
            child = self.msg_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def add_date_separator(self, text):
        if self.msg_layout.count() > 0:
            self.msg_layout.addSpacing(8)
        sep = QLabel(text)
        sep.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sep.setFont(ui_font(10, bold=True))
        sep.setStyleSheet("""
            background-color: #27272C;
            color: #A0A0A8;
            border-radius: 10px;
            padding: 4px 12px;
            font-size: 11px;
            font-weight: 600;
        """)
        self.msg_layout.addWidget(sep, 0, Qt.AlignmentFlag.AlignHCenter)
        self.msg_layout.addSpacing(8)

    def add_message(self, text, time_str, is_me=False, sender=None, show_sender=False,
                    show_time=True, spacing_before=4):
        if self.msg_layout.count() > 0 and spacing_before > 0:
            self.msg_layout.addSpacing(spacing_before)
        bubble = MessageBubble(
            text,
            time_str,
            is_me,
            sender=sender,
            show_sender=show_sender,
            show_time=show_time,
            max_width=self._bubble_max_width(),
            hover_callback=self.scroll_bubble_into_view,
        )
        bubble.copy_all_callback = lambda: self._copy_all_conversation()
        self._bubbles.append(bubble)
        self.msg_layout.addWidget(bubble)

    def _copy_all_conversation(self):
        from PySide6.QtWidgets import QApplication
        conv = self.conversations.get(self.current_contact) if hasattr(self, "conversations") else None
        msgs = conv["messages"] if conv else []
        lines = []
        for m in msgs:
            lines.append(f"[{m.get('timestamp')}] {m.get('sender')}: {m.get('message')}")
        QApplication.clipboard().setText("\n".join(lines))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._bubbles:
            width = self._bubble_max_width()
            for bubble in self._bubbles:
                bubble.set_max_width(width)

    def _animate_scroll(self, target, duration=250):
        bar = self.scroll.verticalScrollBar()
        if self._scroll_anim is not None:
            self._scroll_anim.stop()
        self._scroll_anim = QPropertyAnimation(bar, b"value", self)
        self._scroll_anim.setDuration(duration)
        self._scroll_anim.setStartValue(bar.value())
        self._scroll_anim.setEndValue(target)
        self._scroll_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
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

    def _jump_to_latest(self):
        self._follow = True
        self._scroll_to_bottom(animated=True)

    def _on_scrollbar_value_changed(self, value):
        bar = self.scroll.verticalScrollBar()
        if bar.maximum() <= 0:
            self.scroll_down_button.hide()
            return
        near_bottom = value >= bar.maximum() - 40
        if near_bottom:
            self._follow = True
        elif value < bar.maximum() - 60:
            self._follow = False
        show_button = (
            not near_bottom
            and not self.scroll._bouncing
            and self._displayed_key is not None
            and self.scroll.isVisible()
        )
        self.scroll_down_button.setVisible(show_button)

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

    def open_settings(self):
        dialog = QDialog(self)
        dialog.setStyleSheet("QDialog { background-color: #1C1C1E; color: #FFFFFF; } QLabel { color: #FFFFFF; }")
        dialog.setWindowTitle("Settings")
        dialog.resize(520, 400)
        settings = QSettings("sms-viewer", "sms-viewer")
        outer = QVBoxLayout(dialog)
        tabs = QTabWidget()
        outer.addWidget(tabs, 1)

        # General
        general = QWidget()
        gl = QVBoxLayout(general)
        gl.addWidget(QLabel("Auto-refresh interval:"))
        spin = QSpinBox()
        spin.setRange(1, 300)
        spin.setSuffix(" s")
        spin.setValue(settings.value("refresh_interval", 2, type=int))
        gl.addWidget(spin)
        cb_auto = QCheckBox("Open conversation from desktop notification click")
        cb_auto.setChecked(settings.value("auto_open", True, type=bool))
        gl.addWidget(cb_auto)
        cb_show = QCheckBox("Show unknown sender names as clickable in header")
        cb_show.setChecked(settings.value("show_unknown", True, type=bool))
        gl.addWidget(cb_show)
        gl.addWidget(QLabel(f"Log directory: {LOG_DIR}"))
        tabs.addTab(general, "General")

        # Theme
        theme = QWidget()
        tl = QVBoxLayout(theme)
        tl.addWidget(QLabel("Application theme:"))
        theme_combo = QComboBox()
        theme_combo.addItems(["Dark", "Light", "System"])
        theme_combo.setCurrentText(settings.value("theme", "Dark"))
        tl.addWidget(theme_combo)
        def apply_theme(t):
            app = QApplication.instance()
            if t == "Light":
                app.setStyleSheet(LIGHT_STYLESHEET)
            elif t == "Dark":
                app.setStyleSheet(APP_STYLESHEET)
            else:
                try:
                    scheme = QGuiApplication.styleHints().colorScheme()
                    if scheme == Qt.ColorScheme.Dark:
                        app.setStyleSheet(APP_STYLESHEET)
                    else:
                        app.setStyleSheet(LIGHT_STYLESHEET)
                except Exception:
                    app.setStyleSheet(APP_STYLESHEET)
        apply_theme(theme_combo.currentText())
        theme_combo.currentTextChanged.connect(apply_theme)
        tabs.addTab(theme, "Theme")

        # About
        about = QWidget()
        al = QVBoxLayout(about)
        al.setSpacing(10)

        bold = QLabel("SMS Viewer")
        f = bold.font(); f.setBold(True); f.setPointSize(17); bold.setFont(f)
        al.addWidget(bold)

        al.addWidget(QLabel(f"Version: {VERSION}"))
        al.addWidget(QLabel("SMS app that receives messages over SSH, posts them to a dated log file, and displays them in a desktop viewer."))
        al.addSpacing(6)

        repo = QLabel('<a href="https://github.com/brgjr10/ssh-message-sync">github.com/brgjr10/ssh-message-sync</a>')
        repo.setOpenExternalLinks(True)
        repo.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        al.addWidget(repo)

        al.addWidget(QLabel("Receive-only · No cloud · Plaintext logs · MIT License"))
        al.addStretch(1)
        tabs.addTab(about, "About")

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close_btn = btns.button(QDialogButtonBox.StandardButton.Close)
        close_btn.setObjectName("AccentButton")
        outer.addWidget(btns)

        def on_close():
            settings.setValue("refresh_interval", spin.value())
            settings.setValue("auto_open", cb_auto.isChecked())
            settings.setValue("show_unknown", cb_show.isChecked())
            settings.setValue("theme", theme_combo.currentText())
            self.refresh_timer.setInterval(spin.value() * 1000)
            dialog.accept()

        spin.valueChanged.connect(lambda v: self.refresh_timer.setInterval(v * 1000))
        btns.rejected.connect(on_close)
        close_btn.clicked.connect(on_close)
        dialog.exec()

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
    font = QFont()
    font.setFamilies(["Inter", "Inter UI", "SF Pro Text", "Segoe UI", "Noto Sans", "Ubuntu", "DejaVu Sans"])
    font.setPointSize(11)
    app.setFont(font)
    app.setStyleSheet(APP_STYLESHEET)
    window = iMessageClone(initial_contact=contact_arg)
    window.show()
    sys.exit(app.exec())
