import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from app.modules.inventory.public import window


def main():
    app = QApplication(sys.argv)
    form = window()
    form.show()

    def smoke():
        form.quantity.setValue(2)
        form.reserve.click()
        if form.isVisible() and form.status.text() == "10 available":
            print("RAPID_DESKTOP_READY", flush=True)
        app.quit()

    if "--rapid-smoke" in sys.argv:
        QTimer.singleShot(100, smoke)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
