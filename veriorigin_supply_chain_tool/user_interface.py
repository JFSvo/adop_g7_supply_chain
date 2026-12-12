import sys
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QStackedWidget, QTabWidget, QTextEdit, QVBoxLayout, QWidget)

from corpus_grid import CorpusGrid
from decision_log import read_decisions
from decisions_view import DecisionsView
from resources import bundled_path, project_root
from review_view import ReviewView
from trace_view import TraceView

PROJECT = project_root()
LOGO_PATH = bundled_path("veriorigin_supply_chain_tool", "VeriOrigin_logo.png")

# (width, height) per screen. The menu holds the logo and the corpus grid.
SCREEN_DIMENSIONS = [(900, 850), (1000, 700)]


class VeriOrigin_UI(QWidget):

    file_selected = Signal(str)
    corpus_selected = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("VeriOrigin Analyzer")
        self.current_result = None

        self.Stack = QStackedWidget()
        self.menu_screen = QWidget()
        self.results_screen = QWidget()
        self.menu_UI()
        self.results_UI()
        self.Stack.addWidget(self.menu_screen)
        self.Stack.addWidget(self.results_screen)

        QHBoxLayout(self).addWidget(self.Stack)
        self.resize(*SCREEN_DIMENSIONS[0])

    # ----- menu -----

    def menu_UI(self):
        layout = QVBoxLayout()

        logo = QLabel()
        pixmap = QPixmap(str(LOGO_PATH))
        logo.setPixmap(pixmap)
        logo.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        layout.addWidget(logo)

        buttons = QHBoxLayout()
        analyze_button = QPushButton("Analyze Session")
        analyze_button.clicked.connect(self.choose_log)
        corpus_button = QPushButton("Select Corpus Folder")
        corpus_button.clicked.connect(self.choose_corpus)
        quit_button = QPushButton("Quit")
        quit_button.clicked.connect(self.close)
        for button in (analyze_button, corpus_button, quit_button):
            buttons.addWidget(button)
        layout.addLayout(buttons)

        self.corpus_label = QLabel("No corpus folder selected.")
        layout.addWidget(self.corpus_label)

        self.corpus_grid = CorpusGrid()
        self.corpus_grid.session_clicked.connect(self.show_session)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.corpus_grid)
        layout.addWidget(scroll, stretch=1)

        self.menu_screen.setLayout(layout)

    def choose_log(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Session to Analyze", str(PROJECT / "corpus"), "JSON Lines (*.jsonl)")
        if path:
            self.file_selected.emit(path)

    def choose_corpus(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Corpus Folder", str(PROJECT / "corpus"))
        if folder:
            self.corpus_selected.emit(folder)

    def show_corpus(self, folder, results, failed):
        self.corpus_label.setText(f"Corpus: {Path(folder).name}")
        self.corpus_grid.show_results(results, failed)

    # ----- results -----

    def results_UI(self):
        layout = QVBoxLayout()

        self.tabs = QTabWidget()
        self.review_view = ReviewView()
        self.tabs.addTab(self.review_view, "Review")
        self.trace_view = TraceView()
        self.tabs.addTab(self.trace_view, "Origin Trail")
        self.decisions_view = DecisionsView()
        self.tabs.addTab(self.decisions_view, "Audit Trail")

        self.review_view.evidence_clicked.connect(self.show_evidence)
        self.tabs.currentChanged.connect(self._refresh_audit_trail)
        layout.addWidget(self.tabs)

        export_button = QPushButton("Export Analysis")
        export_button.clicked.connect(self.export_analysis)
        layout.addWidget(export_button)

        back_button = QPushButton("Back")
        back_button.clicked.connect(lambda: self.set_current_index(0))
        layout.addWidget(back_button)

        quit_button = QPushButton("Quit")
        quit_button.clicked.connect(self.close)
        layout.addWidget(quit_button)

        self.results_screen.setLayout(layout)

    def show_session(self, result):
        self.current_result = result
        self.review_view.show_review(result.report, result.cards, result.risks,
                                     result.events, result.paths)
        self.trace_view.show_trace(result.events)
        self.decisions_view.refresh(result.paths)
        self.tabs.setCurrentIndex(0)
        self.set_current_index(1)

    def show_evidence(self, seq):
        self.tabs.setCurrentWidget(self.trace_view)
        self.trace_view.select_seq(seq)

    def _refresh_audit_trail(self, index):
        if self.tabs.widget(index) is self.decisions_view and self.current_result:
            self.decisions_view.refresh(self.current_result.paths)

    def export_analysis(self):
        if not self.current_result:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Select Output File", "", "Text file (*.txt)")
        if path:
            if not path.endswith(".txt"):
                path += ".txt"
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.current_result.export_text(read_decisions()))

    def set_current_index(self, i):
        self.resize(*SCREEN_DIMENSIONS[i])
        self.Stack.setCurrentIndex(i)