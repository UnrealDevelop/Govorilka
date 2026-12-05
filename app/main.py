"""Govorilka — точка входа.

Этап 1: окно хост/гость, обмен текстом между двумя процессами.
"""

from core.crashlog import install

install()

WINDOW_TITLE = "Govorilka"


def build_window():
    import tkinter as tk

    window = tk.Tk()
    window.title(WINDOW_TITLE)
    window.geometry("760x620")
    return window


def main():
    from ui.window import run_app

    run_app(build_window)


if __name__ == "__main__":
    main()
