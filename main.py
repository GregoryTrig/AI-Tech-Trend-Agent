"""
main.py — AI Tech Trend Agent
Finds the Top 20 technology topics of the last 10 days and presents them
as ready-to-use blog article titles. Uses free, legal data sources only.
"""

import sys
import logging
from datetime import datetime
from urllib.parse import urlparse

from PyQt6.QtWidgets import (  # type: ignore
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QProgressBar, QComboBox,
    QFrame, QScrollArea, QFileDialog, QSizePolicy,
    QDialog, QLineEdit, QFormLayout, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject, QTimer  # type: ignore
from PyQt6.QtGui import QFont, QMouseEvent, QEnterEvent  # type: ignore

import agent
import config
from app_logging import configure_logging
from http_client import get_http_client, HttpClientError, HttpTimeouts

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
#  Stylesheet
# ─────────────────────────────────────────────────────────────────────────────
STYLESHEET = """
QMainWindow, QWidget {
    background-color: #0d0f14;
    color: #e0e6f0;
    font-family: 'Inter', 'Segoe UI', sans-serif;
}

/* ── Header ── */
#header {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #1a1d2e, stop:1 #0d0f14);
    border-bottom: 1px solid #1e2235;
    padding: 0px;
}
#appTitle {
    font-size: 22px;
    font-weight: 700;
    color: #ffffff;
    letter-spacing: 1px;
}
#appSubtitle {
    font-size: 12px;
    color: #5a6a8a;
    letter-spacing: 2px;
    text-transform: uppercase;
}

/* ── Cards ── */
#card {
    background-color: #131620;
    border: 1px solid #1e2235;
    border-radius: 12px;
    padding: 16px;
}
#sourceCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #131620, stop:1 #161a27);
    border: 1px solid #1e2235;
    border-radius: 8px;
    padding: 10px 14px;
}

/* ── Labels ── */
#sectionLabel {
    font-size: 11px;
    font-weight: 600;
    color: #3d7eff;
    letter-spacing: 2px;
    text-transform: uppercase;
}
#statusLabel {
    font-size: 12px;
    color: #7888aa;
}
#statsLabel {
    font-size: 11px;
    color: #4a5570;
}

/* ── Combo Box ── */
QComboBox {
    background-color: #1a1d2e;
    border: 1px solid #2a3050;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
    color: #c0cce8;
    min-width: 160px;
}
QComboBox::drop-down {
    border: none;
    padding-right: 10px;
}
QComboBox QAbstractItemView {
    background-color: #1a1d2e;
    border: 1px solid #2a3050;
    selection-background-color: #3d7eff;
    color: #c0cce8;
}

/* ── Buttons ── */
#runBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3d7eff, stop:1 #5b42f3);
    border: none;
    border-radius: 10px;
    color: #ffffff;
    font-size: 14px;
    font-weight: 700;
    padding: 12px 32px;
    letter-spacing: 0.5px;
}
#runBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #5590ff, stop:1 #7060ff);
}
#runBtn:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #2a60dd, stop:1 #4432d0);
}
#runBtn:disabled {
    background-color: #1e2235;
    color: #3a4560;
}

#exportBtn, #copyBtn {
    background-color: #1a1d2e;
    border: 1px solid #2a3050;
    border-radius: 8px;
    color: #8898bb;
    font-size: 12px;
    font-weight: 600;
    padding: 8px 18px;
}
#exportBtn:hover, #copyBtn:hover {
    background-color: #1e2235;
    border-color: #3d7eff;
    color: #7ab0ff;
}
#exportBtn:disabled, #copyBtn:disabled {
    color: #2a3050;
    border-color: #1a1d2e;
}

/* ── Progress Bar ── */
QProgressBar {
    background-color: #1a1d2e;
    border: 1px solid #1e2235;
    border-radius: 6px;
    height: 8px;
    text-align: center;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3d7eff, stop:1 #5b42f3);
    border-radius: 6px;
}

/* ── Results Area ── */
QScrollArea {
    background-color: transparent;
    border: none;
}
#resultItem {
    background-color: #131620;
    border: 1px solid #1e2235;
    border-left: 3px solid #3d7eff;
    border-radius: 8px;
    padding: 12px 16px;
}
#resultItem:hover {
    background-color: #161a27;
    border-left-color: #5b42f3;
}
#rankLabel {
    font-size: 11px;
    font-weight: 700;
    color: #3d7eff;
    min-width: 26px;
}
#titleLabel {
    font-size: 14px;
    color: #d0daf0;
    font-weight: 500;
}
#emptyLabel {
    font-size: 14px;
    color: #3a4560;
    font-style: italic;
}

/* ── Divider ── */
#divider {
    background-color: #1e2235;
    max-height: 1px;
}

/* ── Source Tags ── */
#sourceTag {
    background-color: #1a2040;
    border: 1px solid #2a3a60;
    border-radius: 4px;
    color: #5a7acf;
    font-size: 10px;
    font-weight: 600;
    padding: 2px 8px;
    letter-spacing: 1px;
}
"""


# ─────────────────────────────────────────────────────────────────────────────
#  Settings Dialog
# ─────────────────────────────────────────────────────────────────────────────
class SettingsDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("⚙️  Ρυθμίσεις AI")
        self.setMinimumWidth(500)
        self.setModal(True)
        self.setStyleSheet(parent.styleSheet() if parent else "")
        self._setup_ui()
        self._load_values()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Form layout
        form = QFormLayout()
        form.setSpacing(12)

        # AI Endpoint
        endpoint_lbl = QLabel("Διεύθυνση AI (URL):")
        endpoint_lbl.setObjectName("statusLabel")
        self._endpoint_input = QLineEdit()
        self._endpoint_input.setPlaceholderText("π.χ. http://localhost:11434")
        self._endpoint_input.setMinimumHeight(32)
        form.addRow(endpoint_lbl, self._endpoint_input)

        # Model name
        model_lbl = QLabel("Όνομα Μοντέλου:")
        model_lbl.setObjectName("statusLabel")
        self._model_input = QLineEdit()
        self._model_input.setPlaceholderText("π.χ. qwen2.5:14b")
        self._model_input.setMinimumHeight(32)
        form.addRow(model_lbl, self._model_input)

        layout.addLayout(form)

        # Help text
        help_text = QLabel(
            "🔗 Για LM Studio:\n"
            "  • Διεύθυνση: http://localhost:8000\n"
            "  • Ή την διεύθυνση IP του υπολογιστή:\n"
            "    http://<IP_ADDRESS>:8000\n\n"
            "🔗 Για Ollama (προεπιλογή):\n"
            "  • Διεύθυνση: http://localhost:11434"
        )
        help_text.setObjectName("statsLabel")
        help_text.setWordWrap(True)
        layout.addWidget(help_text)

        layout.addSpacing(16)

        # Buttons
        btn_layout = QHBoxLayout()
        test_btn = QPushButton("🔌  Test Connection")
        test_btn.setObjectName("exportBtn")
        test_btn.setFixedHeight(36)
        test_btn.clicked.connect(self._test_connection)
        btn_layout.addWidget(test_btn)

        btn_layout.addStretch()

        cancel_btn = QPushButton("Ακύρωση")
        cancel_btn.setObjectName("exportBtn")
        cancel_btn.setFixedHeight(36)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        save_btn = QPushButton("💾  Αποθήκευση")
        save_btn.setObjectName("runBtn")
        save_btn.setFixedHeight(36)
        save_btn.clicked.connect(self._save_settings)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _load_values(self):
        """Load current settings into the input fields."""
        cfg = config.load_config()
        endpoint: str = cfg["ai_endpoint"]
        model: str = cfg["model"]
        self._endpoint_input.setText(endpoint)
        self._model_input.setText(model)

    def _save_settings(self):
        """Save settings and close dialog."""
        validated = self._validate_inputs(show_messages=True)
        if not validated:
            return
        endpoint, model = validated

        if config.save_config(endpoint, model):
            self.accept()
        else:
            QMessageBox.critical(
                self,
                "Save Failed",
                "Could not save settings to disk. Please check file permissions.",
            )

    def _validate_inputs(self, show_messages: bool = False) -> tuple[str, str] | None:
        endpoint = self._endpoint_input.text().strip()
        model = self._model_input.text().strip()

        if not endpoint or not model:
            if show_messages:
                QMessageBox.warning(
                    self,
                    "Missing Settings",
                    "Please provide both AI endpoint and model name.",
                )
            return None

        parsed = urlparse(endpoint)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            if show_messages:
                QMessageBox.warning(
                    self,
                    "Invalid Endpoint",
                    "AI endpoint must be a valid URL, e.g. http://localhost:11434",
                )
            return None

        return endpoint.rstrip("/"), model

    def _test_connection(self):
        validated = self._validate_inputs(show_messages=True)
        if not validated:
            return

        endpoint, model = validated
        http = get_http_client()

        try:
            data = http.get_json(
                f"{endpoint}/v1/models",
                timeouts=HttpTimeouts(connect=4, read=10),
                error_prefix="Connection test failed",
            )
        except HttpClientError as exc:
            QMessageBox.critical(
                self,
                "Connection Failed",
                f"Could not reach AI server at {endpoint}.\n\nReason: {exc}",
            )
            return

        models = [m.get("id") for m in data.get("data", []) if m.get("id")]
        if not models:
            QMessageBox.warning(
                self,
                "Connected, No Models",
                "Connected to AI server, but no loaded models were reported.",
            )
            return

        if model in models:
            QMessageBox.information(
                self,
                "Connection OK",
                f"Connected successfully. Model '{model}' is available.",
            )
            return

        sample = ", ".join(models[:4])
        QMessageBox.warning(
            self,
            "Connection OK, Model Missing",
            f"Connected successfully, but model '{model}' was not found.\n"
            f"Available models: {sample}",
        )


# ─────────────────────────────────────────────────────────────────────────────
#  Worker signals (bridge between background thread and Qt GUI)
# ─────────────────────────────────────────────────────────────────────────────
class WorkerSignals(QObject):
    progress = pyqtSignal(str, int, int)   # message, current, total
    finished = pyqtSignal(list, int, list, dict) # titles, raw_count, warnings, source_metrics
    error    = pyqtSignal(str)


# ─────────────────────────────────────────────────────────────────────────────
#  Result Item Widget
# ─────────────────────────────────────────────────────────────────────────────
class ResultItem(QFrame):
    def __init__(self, rank: int, title: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("resultItem")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._title = title

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(12)

        rank_lbl = QLabel(f"#{rank:02d}")
        rank_lbl.setObjectName("rankLabel")
        rank_lbl.setFixedWidth(32)
        layout.addWidget(rank_lbl)

        title_lbl = QLabel(title)
        title_lbl.setObjectName("titleLabel")
        title_lbl.setWordWrap(True)
        title_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout.addWidget(title_lbl)

    def mousePressEvent(self, a0: QMouseEvent | None) -> None:
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(self._title)
        super().mousePressEvent(a0)

    def enterEvent(self, event: QEnterEvent | None) -> None:
        self.setStyleSheet(self.styleSheet() + "")
        super().enterEvent(event)


# ─────────────────────────────────────────────────────────────────────────────
#  Main Window
# ─────────────────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Tech Trend Agent")
        self.setMinimumSize(820, 720)
        self.resize(900, 800)
        self._titles: list[str] = []
        self._raw_count = 0
        self._warnings: list[str] = []
        self._source_metrics: dict[str, int] = {}
        self._last_status_text = "Ready"
        self._signals = WorkerSignals()
        self._signals.progress.connect(self._on_progress)
        self._signals.finished.connect(self._on_finished)
        self._signals.error.connect(self._on_error)
        self._setup_ui()

    # ── UI Setup ──────────────────────────────────────────────────────────────
    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())
        root.addWidget(self._build_controls())

        # Progress
        self._prog_frame = self._build_progress()
        root.addWidget(self._prog_frame)
        self._prog_frame.setVisible(False)

        # Results
        self._results_scroll = self._build_results_area()
        root.addWidget(self._results_scroll, stretch=1)

        root.addWidget(self._build_footer())

    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(72)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 12, 28, 12)
        hl.setSpacing(0)

        # Icon + title
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        t = QLabel("🔭  AI Tech Trend Agent")
        t.setObjectName("appTitle")
        self._app_subtitle_lbl = QLabel("TOP 20 TRENDING TECH TOPICS · LAST 10 DAYS")
        self._app_subtitle_lbl.setObjectName("appSubtitle")
        title_col.addWidget(t)
        title_col.addWidget(self._app_subtitle_lbl)
        hl.addLayout(title_col)
        hl.addStretch()

        # Source tags
        for src in ["Hacker News", "TechCrunch", "The Verge", "Ars Technica", "Wired"]:
            tag = QLabel(src)
            tag.setObjectName("sourceTag")
            tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hl.addWidget(tag)
            hl.addSpacing(6)

        return header

    def _build_controls(self) -> QWidget:
        frame = QFrame()
        frame.setObjectName("card")
        frame.setContentsMargins(0, 0, 0, 0)
        frame.setFixedHeight(80)
        hl = QHBoxLayout(frame)
        hl.setContentsMargins(24, 0, 24, 0)
        hl.setSpacing(16)

        # Top-N selector
        topn_lbl = QLabel("Αριθμός θεμάτων:")
        topn_lbl.setObjectName("statusLabel")
        hl.addWidget(topn_lbl)

        self._topn_combo = QComboBox()
        for n in [5, 10, 15, 20, 30, 50]:
            self._topn_combo.addItem(f"Top {n}", n)
        self._topn_combo.setCurrentIndex(3)  # default: Top 20
        self._topn_combo.currentIndexChanged.connect(self._update_header_subtitle)
        hl.addWidget(self._topn_combo)

        hl.addStretch()

        self._status_lbl = QLabel("Έτοιμο για ανάλυση")
        self._status_lbl.setObjectName("statusLabel")
        hl.addWidget(self._status_lbl)

        hl.addSpacing(16)

        self._run_btn = QPushButton("🔍  Ανάλυση Τάσεων")
        self._run_btn.setObjectName("runBtn")
        self._run_btn.setFixedHeight(44)
        self._run_btn.clicked.connect(self._start_analysis)
        hl.addWidget(self._run_btn)

        return frame

    def _build_progress(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("card")
        vl = QVBoxLayout(frame)
        vl.setContentsMargins(24, 12, 24, 12)
        vl.setSpacing(8)

        self._prog_label = QLabel("Preparing…")
        self._prog_label.setObjectName("statusLabel")
        vl.addWidget(self._prog_label)

        self._prog_bar = QProgressBar()
        self._prog_bar.setRange(0, 100)
        self._prog_bar.setValue(0)
        self._prog_bar.setFixedHeight(8)
        self._prog_bar.setTextVisible(False)
        vl.addWidget(self._prog_bar)

        return frame

    def _build_results_area(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        container.setObjectName("resultsContainer")
        self._results_layout = QVBoxLayout(container)
        self._results_layout.setContentsMargins(24, 16, 24, 16)
        self._results_layout.setSpacing(8)
        self._results_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Placeholder
        self._empty_lbl = QLabel(
            "Press \"Analyze Trends\" to see the Top technology topics\n"
            "from the last 10 days."
        )
        self._empty_lbl.setObjectName("emptyLabel")
        self._empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._results_layout.addWidget(self._empty_lbl)

        scroll.setWidget(container)
        return scroll

    def _build_footer(self) -> QFrame:
        frame = QFrame()
        frame.setFixedHeight(52)
        frame.setObjectName("card")
        hl = QHBoxLayout(frame)
        hl.setContentsMargins(24, 0, 24, 0)
        hl.setSpacing(10)

        self._stats_lbl = QLabel("")
        self._stats_lbl.setObjectName("statsLabel")
        hl.addWidget(self._stats_lbl)

        hl.addStretch()

        settings_btn = QPushButton("⚙️  AI Settings / Ρυθμίσεις")
        settings_btn.setObjectName("exportBtn")
        settings_btn.setFixedHeight(36)
        settings_btn.clicked.connect(self._open_settings)
        hl.addWidget(settings_btn)

        self._copy_btn = QPushButton("📋  Αντιγραφή Όλων")
        self._copy_btn.setObjectName("copyBtn")
        self._copy_btn.setEnabled(False)
        self._copy_btn.clicked.connect(self._copy_all)
        hl.addWidget(self._copy_btn)

        self._export_btn = QPushButton("💾  Εξαγωγή .md")
        self._export_btn.setObjectName("exportBtn")
        self._export_btn.setEnabled(False)
        self._export_btn.clicked.connect(self._export_md)
        hl.addWidget(self._export_btn)

        self._diag_btn = QPushButton("🧪  Export Diagnostics")
        self._diag_btn.setObjectName("exportBtn")
        self._diag_btn.setFixedHeight(36)
        self._diag_btn.clicked.connect(self._export_diagnostics)
        hl.addWidget(self._diag_btn)

        return frame

    # ── Analysis ──────────────────────────────────────────────────────────────
    def _update_header_subtitle(self):
        n = self._topn_combo.currentData()
        self._app_subtitle_lbl.setText(f"TOP {n} TRENDING TECH TOPICS · LAST 10 DAYS")

    def _start_analysis(self):
        top_n = self._topn_combo.currentData()
        self._run_btn.setEnabled(False)
        self._topn_combo.setEnabled(False)
        self._copy_btn.setEnabled(False)
        self._export_btn.setEnabled(False)
        self._prog_frame.setVisible(True)
        self._prog_bar.setValue(0)
        self._prog_label.setText("Starting…")
        self._status_lbl.setText("Running…")
        self._clear_results()

        def progress_cb(msg: str, cur: int, total: int) -> None:
            self._signals.progress.emit(msg, cur, total)

        def result_cb(
            titles: list[str],
            raw_count: int,
            warnings: list[str],
            source_metrics: dict[str, int],
        ) -> None:
            self._signals.finished.emit(titles, raw_count, warnings, source_metrics)

        def error_cb(err: str) -> None:
            self._signals.error.emit(err)

        agent.run(
            days=10,
            top_n=top_n,
            progress_callback=progress_cb,
            result_callback=result_cb,
            error_callback=error_cb,
        )

    def _clear_results(self):
        while self._results_layout.count():
            item = self._results_layout.takeAt(0)
            widget = item.widget() if item else None
            if widget:
                widget.deleteLater()

    # ── Slots ─────────────────────────────────────────────────────────────────
    def _on_progress(self, msg: str, cur: int, total: int):
        self._prog_label.setText(msg)
        if total > 0:
            self._prog_bar.setValue(int(cur / total * 100))

    def _on_finished(
        self,
        titles: list[str],
        raw_count: int,
        warnings: list[str],
        source_metrics: dict[str, int],
    ):
        self._titles = titles
        self._raw_count = raw_count
        self._warnings = warnings
        self._source_metrics = source_metrics
        self._prog_frame.setVisible(False)
        self._run_btn.setEnabled(True)
        self._topn_combo.setEnabled(True)
        self._copy_btn.setEnabled(bool(titles))
        self._export_btn.setEnabled(bool(titles))

        now = datetime.now().strftime("%d/%m/%Y %H:%M")
        if warnings:
            status_text = f"Updated: {now} · ⚠ {len(warnings)} warnings"
            self._status_lbl.setText(status_text)
        else:
            status_text = f"Updated: {now}"
            self._status_lbl.setText(status_text)
        self._last_status_text = status_text

        stats = f"📰 {raw_count} articles analyzed  ·  🏆 {len(titles)} topics"
        if source_metrics:
            stats += (
                f"  ·  HN {source_metrics.get('hacker_news', 0)}"
                f" / GH {source_metrics.get('github_trending', 0)}"
                f" / RSS {source_metrics.get('rss', 0)}"
            )
        if warnings:
            stats += f"  ·  ⚠ {len(warnings)} source warnings"
        self._stats_lbl.setText(stats)

        self._clear_results()

        if not titles:
            lbl = QLabel("No results found.")
            lbl.setObjectName("emptyLabel")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._results_layout.addWidget(lbl)
            return

        if warnings:
            warn_lbl = QLabel("⚠ Some sources failed. Results are based on available data.")
            warn_lbl.setObjectName("statusLabel")
            warn_lbl.setWordWrap(True)
            self._results_layout.addWidget(warn_lbl)

            if source_metrics:
                summary_lbl = QLabel(
                    "Source items: "
                    f"HN {source_metrics.get('hacker_news', 0)} · "
                    f"GH {source_metrics.get('github_trending', 0)} · "
                    f"RSS {source_metrics.get('rss', 0)}"
                )
                summary_lbl.setObjectName("statsLabel")
                self._results_layout.addWidget(summary_lbl)

            shown_warnings = warnings[:4]
            for warning in shown_warnings:
                detail_lbl = QLabel(f"• {warning}")
                detail_lbl.setObjectName("statsLabel")
                detail_lbl.setWordWrap(True)
                self._results_layout.addWidget(detail_lbl)

            remaining = len(warnings) - len(shown_warnings)
            if remaining > 0:
                more_lbl = QLabel(f"• …and {remaining} more warnings")
                more_lbl.setObjectName("statsLabel")
                self._results_layout.addWidget(more_lbl)

        # Section header
        hdr = QLabel(f"🏆  TOP {len(titles)} TECHNOLOGY TOPICS — click any title to copy")
        hdr.setObjectName("sectionLabel")
        hdr.setContentsMargins(0, 4, 0, 8)
        self._results_layout.addWidget(hdr)

        for i, title in enumerate(titles, start=1):
            item = ResultItem(i, title)
            self._results_layout.addWidget(item)

        self._results_layout.addStretch()

    def _on_error(self, err: str):
        self._prog_frame.setVisible(False)
        self._run_btn.setEnabled(True)
        self._topn_combo.setEnabled(True)
        self._status_lbl.setText("❌ Error")
        self._last_status_text = f"Error: {err}"
        self._clear_results()
        lbl = QLabel(f"❌ Error: {err}\n\nΕλέγξτε τη διεύθυνση AI στις Ρυθμίσεις (⚙️) και εξασφαλίστε ότι το Ollama ή το LM Studio τρέχει.")
        lbl.setObjectName("emptyLabel")
        lbl.setWordWrap(True)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._results_layout.addWidget(lbl)

    def _open_settings(self):
        """Open the settings dialog."""
        dialog = SettingsDialog(self)
        dialog.exec()

    # ── Export / Copy ──────────────────────────────────────────────────────────
    def _copy_all(self):
        if not self._titles:
            return
        text = "\n".join(f"{i:02d}. {t}" for i, t in enumerate(self._titles, 1))
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(text)
        old = self._copy_btn.text()
        self._copy_btn.setText("✅  Αντιγράφηκε!")
        QTimer.singleShot(2000, lambda: self._copy_btn.setText(old))

    def _export_md(self):
        if not self._titles:
            return
        now = datetime.now()
        top_n = self._topn_combo.currentData()
        default_name = f"top{top_n}_tech_{now.strftime('%Y%m%d_%H%M')}.md"
        path, _ = QFileDialog.getSaveFileName(
            self, "Export to Markdown", default_name, "Markdown (*.md);;Text (*.txt)"
        )
        if not path:
            return

        content = f"# Top {top_n} Technology Topics\n\n"
        content += f"**Date:** {now.strftime('%d/%m/%Y %H:%M')}  \n"
        content += "**Period:** Last 10 days  \n"
        content += "**Sources:** Hacker News, TechCrunch, The Verge, Ars Technica, Wired, MIT Tech Review  \n\n"

        if self._warnings:
            content += "**Warnings:**  \n"
            for warning in self._warnings:
                content += f"- {warning}\n"
            content += "\n"

        if self._source_metrics:
            content += "**Source Items:**  \n"
            content += f"- Hacker News: {self._source_metrics.get('hacker_news', 0)}\n"
            content += f"- GitHub Trending: {self._source_metrics.get('github_trending', 0)}\n"
            content += f"- RSS Feeds: {self._source_metrics.get('rss', 0)}\n\n"

        content += "---\n\n"
        for i, title in enumerate(self._titles, 1):
            content += f"{i:02d}. {title}\n"

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            old = self._export_btn.text()
            self._export_btn.setText("✅  Αποθηκεύτηκε!")
            QTimer.singleShot(2500, lambda: self._export_btn.setText(old))
        except Exception as e:
            self._status_lbl.setText(f"Σφάλμα αποθήκευσης: {e}")

    def _build_diagnostics_report(self) -> str:
        now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        cfg = config.load_config()
        lines: list[str] = [
            "AI Tech Trend Agent - Diagnostics",
            "",
            f"Generated: {now}",
            f"Status: {self._last_status_text}",
            f"Topics Returned: {len(self._titles)}",
            f"Raw Articles: {self._raw_count}",
            "",
            "Configuration:",
            f"- AI Endpoint: {cfg.get('ai_endpoint', '')}",
            f"- Model: {cfg.get('model', '')}",
            "",
            "Source Metrics:",
            f"- Hacker News: {self._source_metrics.get('hacker_news', 0)}",
            f"- GitHub Trending: {self._source_metrics.get('github_trending', 0)}",
            f"- RSS Feeds: {self._source_metrics.get('rss', 0)}",
            "",
        ]

        if self._warnings:
            lines.append("Warnings:")
            for warning in self._warnings:
                lines.append(f"- {warning}")
            lines.append("")

        if self._titles:
            lines.append("Returned Titles:")
            for i, title in enumerate(self._titles, start=1):
                lines.append(f"{i:02d}. {title}")

        return "\n".join(lines) + "\n"

    def _export_diagnostics(self):
        now = datetime.now()
        default_name = f"diagnostics_{now.strftime('%Y%m%d_%H%M')}.txt"
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Diagnostics",
            default_name,
            "Text (*.txt);;Markdown (*.md)",
        )
        if not path:
            return

        report = self._build_diagnostics_report()
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(report)
            logger.info("Diagnostics exported to %s", path)
            old = self._diag_btn.text()
            self._diag_btn.setText("✅  Exported")
            QTimer.singleShot(2000, lambda: self._diag_btn.setText(old))
        except Exception as exc:
            logger.exception("Diagnostics export failed: %s", exc)
            QMessageBox.critical(
                self,
                "Export Failed",
                f"Could not export diagnostics file.\n\nReason: {exc}",
            )


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────
def main():
    log_file = configure_logging()
    logger.info("Application start")
    logger.info("Using log file: %s", log_file)

    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)

    # Try to use Inter font if available
    font = QFont("Inter", 11)
    if not font.exactMatch():
        font = QFont("Segoe UI", 11)
    app.setFont(font)

    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
