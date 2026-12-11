from PySide6.QtCore import QPointF, QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from decision_log import file_label
from review_view import ACTION_COLORS

TILE_W, TILE_H, COLUMNS = 150, 170, 5
RED = ACTION_COLORS["escalate_now"]   # used for both escalate levels
YELLOW = ACTION_COLORS["review"]


class SessionTile(QWidget):
    clicked = Signal(object)

    def __init__(self, title, subtitle, result=None, failed=False, parent=None):
        super().__init__(parent)
        self.title, self.subtitle = title, subtitle
        self.result, self.failed = result, failed
        self.red = result.red if result else 0
        self.yellow = result.yellow if result else 0
        self.setFixedSize(TILE_W, TILE_H)
        if result is not None:
            self.setCursor(Qt.PointingHandCursor)
            self.setToolTip("Open this session")

    def mousePressEvent(self, event):
        if self.result is not None and event.button() == Qt.LeftButton:
            self.clicked.emit(self.result)
        super().mousePressEvent(event)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        self._draw_document(painter)
        self._draw_bubbles(painter)
        self._draw_text(painter)
        painter.end()

    def _draw_document(self, p):
        left, top, width, height, fold = 35, 8, 80, 100, 22
        doc = QPainterPath()
        doc.moveTo(left, top)
        doc.lineTo(left + width - fold, top)
        doc.lineTo(left + width, top + fold)
        doc.lineTo(left + width, top + height)
        doc.lineTo(left, top + height)
        doc.closeSubpath()
        p.setPen(QPen(QColor("#666666"), 2))
        p.setBrush(QColor("#eeeeee") if self.failed else QColor("#ffffff"))
        p.drawPath(doc)
        p.setPen(QPen(QColor("#bbbbbb"), 2))
        for i in range(4):
            y = top + 36 + i * 14
            p.drawLine(left + 12, y, left + width - 12, y)

    def _draw_bubbles(self, p):
        if self.failed:
            return
        visible = [(count, fill, text) for count, fill, text in (
            (self.red, RED, QColor("#ffffff")),
            (self.yellow, YELLOW, QColor("#222222")),
        ) if count]
        radius = 13
        font = QFont(p.font())
        font.setBold(True)
        p.setFont(font)
        for slot, (count, fill, text_colour) in enumerate(visible):
            cx, cy = 35, 16 + slot * 30
            p.setPen(Qt.NoPen)
            p.setBrush(fill)
            p.drawEllipse(QPointF(cx, cy), radius, radius)
            p.setPen(text_colour)
            p.drawText(QRect(cx - radius, cy - radius, radius * 2, radius * 2),
                       Qt.AlignCenter, str(count))

    def _draw_text(self, p):
        metrics = p.fontMetrics()
        bold = QFont(p.font())
        bold.setBold(True)
        p.setFont(bold)
        p.setPen(QColor("#888888" if self.failed else "#222222"))
        title = metrics.elidedText(self.title, Qt.ElideMiddle, TILE_W - 8)
        p.drawText(QRect(0, 120, TILE_W, 22), Qt.AlignHCenter, title)

        regular = QFont(self.font())
        regular.setBold(False)
        p.setFont(regular)
        p.setPen(QColor("#777777"))
        subtitle = "Could not be analysed" if self.failed else self.subtitle
        subtitle = p.fontMetrics().elidedText(subtitle, Qt.ElideMiddle, TILE_W - 8)
        p.drawText(QRect(0, 142, TILE_W, 22), Qt.AlignHCenter, subtitle)


class CorpusGrid(QWidget):
    """One tile per session, most urgent first. Failed files get a grey tile."""
    session_clicked = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.grid = QGridLayout(self)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)

    def show_results(self, results, failed):
        self._clear()
        if not results and not failed:
            self.grid.addWidget(QLabel("No session logs (.jsonl) were found in this folder."), 0, 0)
            return
        ordered = sorted(results, key=lambda r: (-r.red, -r.yellow, r.session_id))
        index = 0
        for result in ordered:
            tile = SessionTile(result.session_id, file_label(result.paths[0]), result=result)
            tile.clicked.connect(self.session_clicked)
            self.grid.addWidget(tile, *divmod(index, COLUMNS))
            index += 1
        for label in failed:
            self.grid.addWidget(SessionTile(label, "", failed=True), *divmod(index, COLUMNS))
            index += 1

    def _clear(self):
        while self.grid.count():
            widget = self.grid.takeAt(0).widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()