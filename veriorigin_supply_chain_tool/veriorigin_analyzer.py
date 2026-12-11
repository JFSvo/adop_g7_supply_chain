import sys
from pathlib import Path

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from privacy_filter import mask_identity
from session_pipeline import analyze_session, scan_corpus
from user_interface import VeriOrigin_UI

# VeriOrigin's entry point: wires the GUI signals to the analysis pipeline.
SETTINGS = QSettings("VeriOrigin", "VeriOrigin Analyzer")


def on_file_selected(window, path):
    try:
        result = analyze_session(path)
    except (OSError, ValueError) as exc:
        QMessageBox.warning(window, "Session could not be analyzed", mask_identity(str(exc)))
        return
    window.show_session(result)


def on_corpus_selected(window, folder):
    SETTINGS.setValue("corpus_dir", folder)
    try:
        results, failed = scan_corpus(folder)
    except (OSError, ValueError) as exc:
        QMessageBox.warning(window, "Corpus could not be scanned", mask_identity(str(exc)))
        return
    window.show_corpus(folder, results, failed)


def main():
    app = QApplication(sys.argv)
    window = VeriOrigin_UI()
    window.file_selected.connect(lambda path: on_file_selected(window, path))
    window.corpus_selected.connect(lambda folder: on_corpus_selected(window, folder))
    window.show()

    # Reopen the last corpus once the event loop is running, so the window paints first.
    saved = SETTINGS.value("corpus_dir")
    if saved and Path(saved).is_dir():
        QTimer.singleShot(0, lambda: on_corpus_selected(window, saved))

    sys.exit(app.exec())


if __name__ == "__main__":
    main()