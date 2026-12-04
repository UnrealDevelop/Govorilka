"""Дымовые тесты этапа 0: пакет импортируется, константы на месте.

Окно не создаём — CI (ubuntu) не имеет графической библиотеки.
"""

def test_package_imports():
    import app.main as m

    assert m.WINDOW_TITLE == "Govorilka"
    assert callable(m.build_window)
    assert callable(m.main)

def test_packages_exist():
    import core  # noqa: F401
    import ui  # noqa: F401
