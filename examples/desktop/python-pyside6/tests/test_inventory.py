import pytest
from app.modules.inventory.public import available, window


def test_available():
    assert available(7, 2) == 5
    assert available(2, 2) == 0
    for invalid in (-1, 8):
        with pytest.raises(ValueError):
            available(7, invalid)


def test_window(qtbot):
    widget = window()
    qtbot.addWidget(widget)
    widget.quantity.setValue(3)
    widget.reserve.click()
    assert widget.status.text() == "9 available"
