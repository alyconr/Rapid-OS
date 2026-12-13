from PySide6.QtWidgets import QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget
from ..application.preview import preview


class StockWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Stock • Preview a reservation")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(14)
        layout.addWidget(QLabel("Warehouse A   /   12 units on hand"))
        self.quantity = QSpinBox()
        self.quantity.setRange(0, 12)
        self.reserve = QPushButton("Preview reservation")
        self.status = QLabel(preview(0))
        self.reserve.clicked.connect(self.update_stock)
        for widget in (self.quantity, self.reserve, self.status):
            layout.addWidget(widget)

    def update_stock(self):
        self.status.setText(preview(self.quantity.value()))
