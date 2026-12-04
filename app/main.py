"""Govorilka — точка входа.

Этап 0: пустое окно (tkinter — временно, PySide6 появится на этапе 3).
tkinter импортируется лениво, чтобы тесты шли в headless-CI без графической
библиотеки.
"""

WINDOW_TITLE = "Govorilka"


def build_window():
    """Создаёт и возвращает главное окно. Импорт tkinter — ленивый."""
    import tkinter as tk

    window = tk.Tk()
    window.title(WINDOW_TITLE)
    window.geometry("640x480")
    return window


def main():
    build_window().mainloop()


if __name__ == "__main__":
    main()
