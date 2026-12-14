from .domain.stock import available


def window():
    from .presentation.form import StockWindow
    return StockWindow()
