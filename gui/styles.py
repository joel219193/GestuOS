DARK_THEME = """

QMainWindow {
    background-color: #0b1120;
}

QWidget {
    color: #e2e8f0;
    font-family: Segoe UI;
    font-size: 10pt;
}

QFrame#header {
    background-color: #111827;
    border-radius: 15px;
    padding: 10px;
}

QFrame#panel {
    background-color: #111827;
    border: 1px solid #1e293b;
    border-radius: 15px;
}

QFrame#interaction_panel {
    background-color: #172238;
    border: 1px solid #2563eb;
    border-radius: 15px;
}

QLabel#title {
    font-size: 25pt;
    font-weight: bold;
    color: #38bdf8;
}

QLabel#subtitle {
    color: #64748b;
    font-size: 9pt;
    letter-spacing: 2px;
}

QLabel#system_status {
    color: #22c55e;
    font-weight: bold;
}

QLabel#panel_title {
    color: #38bdf8;
    font-weight: bold;
    font-size: 11pt;
    padding-bottom: 8px;
}

QLabel#camera_placeholder {
    background-color: #020617;
    border: 2px dashed #334155;
    border-radius: 12px;
    color: #64748b;
    font-size: 15pt;
}

QLabel#status_value {
    color: #38bdf8;
    font-weight: bold;
}

QLabel#event_placeholder {
    color: #64748b;
}

QLabel#interaction_title {
    color: #38bdf8;
    font-weight: bold;
    font-size: 11pt;
}

QLabel#interaction_state {
    color: #22c55e;
    font-weight: bold;
    font-size: 15pt;
    qproperty-alignment: AlignCenter;
}

QLabel#interaction_instruction {
    color: #f8fafc;
    font-size: 16pt;
    font-weight: bold;
    padding: 10px;
}

QLabel#interaction_command {
    color: #94a3b8;
    font-size: 11pt;
    padding-top: 5px;
}

QPushButton#test_button {
    background-color: #1e293b;
    color: #38bdf8;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: bold;
}

QPushButton#test_button:hover {
    background-color: #2563eb;
    color: #ffffff;
}

QPushButton#test_button:pressed {
    background-color: #1d4ed8;
}

QListWidget#event_list {
    background-color: #020617;
    border: 1px solid #1e293b;
    border-radius: 8px;
    color: #94a3b8;
    padding: 5px;
}

QListWidget#event_list::item {
    padding: 6px;
    border-bottom: 1px solid #1e293b;
}

QListWidget#event_list::item:selected {
    background-color: #1e293b;
    color: #38bdf8;
}
QPushButton#camera_button {
    background-color: #1e293b;
    color: #38bdf8;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 10px;
    font-weight: bold;
}

QPushButton#camera_button:hover {
    background-color: #2563eb;
    color: white;
}

QPushButton#camera_button:pressed {
    background-color: #1d4ed8;
}
"""