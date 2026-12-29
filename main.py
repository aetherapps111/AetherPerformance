
import sys
import glob
import psutil

from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QSystemTrayIcon,
    QMenu, QFrame, QStyle
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction


def get_temperature():
    try:
        sensors = psutil.sensors_temperatures()
        values = []

        for entries in sensors.values():
            for entry in entries:
                if entry.current is not None:
                    label = (entry.label or "").lower()

                    if any(x in label for x in
                           ["package", "cpu", "core", "tctl"]):
                        values.append(entry.current)

        if values:
            return max(values)

    except Exception:
        pass

    for path in glob.glob("/sys/class/hwmon/hwmon*/temp*_input"):
        try:
            with open(path) as f:
                value = int(f.read()) / 1000

            if 0 < value < 150:
                return value

        except Exception:
            pass

    return None


class Overlay(QWidget):
    def __init__(self):
        super().__init__()

        # Transparenter Fensterhintergrund
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground, True
        )

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )

        self.setFixedSize(350, 192)
        self.move(15, 40)

        self.setStyleSheet("""
            QWidget {
                font-family: "Noto Sans";
                color: #e8edf5;
                background: transparent;
            }

            QFrame#panel {
                background-color: #191e2b;
                border: 1px solid #354155;
                border-radius: 12px;
            }

            QLabel#title {
                color: #58d5df;
                font-size: 17px;
                font-weight: bold;
                background: transparent;
            }

            QLabel#subtitle {
                color: #77869e;
                font-size: 9px;
                font-weight: bold;
                background: transparent;
            }

            QFrame#statRow {
                background-color: #232b3a;
                border-radius: 7px;
                border: none;
            }

            QLabel#name {
                color: #aab6c9;
                font-size: 12px;
                background: transparent;
            }

            QLabel#value {
                color: #ffffff;
                font-size: 16px;
                font-weight: bold;
                background: transparent;
            }

            QPushButton {
                background-color: #252f40;
                color: #dce7f2;
                border: 1px solid #53677e;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
                padding: 2px;
            }

            QPushButton:hover {
                background-color: #35485d;
                border: 1px solid #58d5df;
            }

            QPushButton#closeButton:hover {
                background-color: #963f4b;
                border: 1px solid #ff7180;
            }
        """)

        main = QVBoxLayout(self)
        main.setContentsMargins(0, 0, 0, 0)

        panel = QFrame()
        panel.setObjectName("panel")
        main.addWidget(panel)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(13, 10, 13, 11)
        layout.setSpacing(8)

        # Header
        header = QHBoxLayout()
        header.setSpacing(7)

        title = QLabel("Æ Performance")
        title.setObjectName("title")

        subtitle = QLabel("SYSTEM MONITOR")
        subtitle.setObjectName("subtitle")

        hide_button = QPushButton("—")
        hide_button.setFixedSize(30, 25)
        hide_button.setToolTip("Ausblenden")
        hide_button.clicked.connect(self.hide)

        close_button = QPushButton("×")
        close_button.setObjectName("closeButton")
        close_button.setFixedSize(30, 25)
        close_button.setToolTip("Schließen")
        close_button.clicked.connect(QApplication.quit)

        header.addWidget(title)
        header.addWidget(subtitle)
        header.addStretch()
        header.addWidget(hide_button)
        header.addWidget(close_button)

        layout.addLayout(header)

        # Statistics
        self.cpu = self.add_stat(layout, "CPU USAGE")
        self.ram = self.add_stat(layout, "MEMORY")
        self.temp = self.add_stat(layout, "TEMPERATURE")

        # Monitoring
        psutil.cpu_percent(interval=None)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(1000)

        self.update_stats()
        self.create_tray()

    def add_stat(self, layout, name):
        row = QFrame()
        row.setObjectName("statRow")
        row.setFixedHeight(36)

        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(11, 0, 11, 0)

        label = QLabel(name)
        label.setObjectName("name")

        value = QLabel("--")
        value.setObjectName("value")
        value.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )

        row_layout.addWidget(label)
        row_layout.addStretch()
        row_layout.addWidget(value)

        layout.addWidget(row)

        return value

    def update_stats(self):
        # CPU
        cpu = psutil.cpu_percent(interval=None)
        self.cpu.setText(f"{cpu:.0f}%")

        # RAM
        memory = psutil.virtual_memory()
        used = memory.used / (1024 ** 3)
        total = memory.total / (1024 ** 3)

        self.ram.setText(f"{used:.1f} / {total:.1f} GB")

        # Temperature
        temp = get_temperature()

        if temp is not None:
            fahrenheit = temp * 9 / 5 + 32

            self.temp.setText(
                f"{temp:.1f} °C  |  {fahrenheit:.1f} °F"
            )
        else:
            self.temp.setText("Unavailable")

    def create_tray(self):
        self.tray = QSystemTrayIcon(self)

        self.tray.setIcon(
            QApplication.style().standardIcon(
                QStyle.StandardPixmap.SP_ComputerIcon
            )
        )

        menu = QMenu()

        show_action = QAction("Æ Performance öffnen", self)
        show_action.triggered.connect(self.show_overlay)

        quit_action = QAction("Beenden", self)
        quit_action.triggered.connect(QApplication.quit)

        menu.addAction(show_action)
        menu.addSeparator()
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)

        self.tray.activated.connect(
            lambda reason: self.show_overlay()
            if reason == QSystemTrayIcon.ActivationReason.DoubleClick
            else None
        )

        self.tray.setToolTip("Æ Performance")
        self.tray.show()

    def show_overlay(self):
        self.show()
        self.raise_()
        self.activateWindow()


app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)

window = Overlay()
window.show()

sys.exit(app.exec())

