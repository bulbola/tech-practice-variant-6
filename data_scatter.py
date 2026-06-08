"""
Задание 2. Разработка системы первичной визуализации данных.

Приложение импортирует dataset.df, позволяет выбирать две числовые колонки
и строит точечную диаграмму. График можно сохранить в PNG-файл.
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
import tkinter as tk
from tkinter import messagebox

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from PIL import Image, ImageTk

import dataset

# Индивидуальный код студента для расчета параметров визуализации.
STUDENT_ID = "ГБФИТВ5179/22-cД"

MARKERS = {
    1: "^",  # треугольник вверх
    2: ">",  # треугольник вправо
    3: "o",  # круг
    4: "s",  # квадрат
    5: "P",  # плюс
    6: "h",  # шестиугольник
    7: "*",  # звезда
    8: "H",  # шестиугольник
    9: "<",  # треугольник влево
}


def recursive_digit_sum(value: str) -> int:
    """Рекурсивная сумма цифр студенческого ID до одной цифры."""
    digits = [int(ch) for ch in str(value) if ch.isdigit()]
    if not digits:
        return 1
    total = sum(digits)
    while total > 9:
        total = sum(int(ch) for ch in str(total))
    return total if total != 0 else 1


def marker_for_student_id(value: str) -> str:
    return MARKERS[recursive_digit_sum(value)]


class ScatterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Первичная визуализация данных")

        self.numeric_columns = list(dataset.NUMERIC_COLUMNS)
        if len(self.numeric_columns) < 2:
            messagebox.showerror("Ошибка", "В датасете должно быть не менее двух числовых колонок")
            self.root.destroy()
            return

        self.x_column = self.numeric_columns[0]
        self.y_column = self.numeric_columns[1]
        self.marker = marker_for_student_id(STUDENT_ID)
        self.current_figure: Figure | None = None
        self.current_photo: ImageTk.PhotoImage | None = None

        self.left_panel = tk.Frame(root)
        self.left_panel.grid(row=0, column=0, sticky="ns", padx=5, pady=5)

        self.canvas = tk.Canvas(root, width=720, height=520, bg="white", highlightthickness=1, highlightbackground="#999999")
        self.canvas.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)

        self.bottom_panel = tk.Frame(root)
        self.bottom_panel.grid(row=1, column=1, sticky="ew", padx=5, pady=5)

        self.save_button = tk.Button(self.left_panel, text="Сохранить", command=self.save_graph)
        self.save_button.pack(side=tk.BOTTOM, fill=tk.X, pady=(12, 0))

        tk.Label(self.left_panel, text="Ось Y").pack(fill=tk.X)
        for col in self.numeric_columns:
            tk.Button(self.left_panel, text=dataset.display_name(col), command=lambda c=col: self.select_y(c)).pack(fill=tk.X, pady=1)

        tk.Label(self.bottom_panel, text="Ось X").pack(side=tk.LEFT, padx=(0, 10))
        for col in self.numeric_columns:
            tk.Button(self.bottom_panel, text=dataset.display_name(col), command=lambda c=col: self.select_x(c)).pack(side=tk.LEFT, padx=1)

        self.draw_graph()

    def select_x(self, column: str) -> None:
        self.x_column = column
        self.draw_graph()

    def select_y(self, column: str) -> None:
        self.y_column = column
        self.draw_graph()

    def make_figure(self) -> Figure:
        frame = dataset.df[[self.x_column, self.y_column]].dropna()
        fig = Figure(figsize=(7.2, 5.2), dpi=100)
        ax = fig.add_subplot(111)
        ax.scatter(frame[self.x_column], frame[self.y_column], marker=self.marker, alpha=0.7)
        ax.set_xlabel(dataset.display_name(self.x_column))
        ax.set_ylabel(dataset.display_name(self.y_column))
        ax.set_title(f"{dataset.display_name(self.y_column)} от {dataset.display_name(self.x_column)}")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        return fig

    def figure_to_image(self, fig: Figure) -> Image.Image:
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=100)
        buffer.seek(0)
        return Image.open(buffer).convert("RGB")

    def draw_graph(self) -> None:
        self.current_figure = self.make_figure()
        image = self.figure_to_image(self.current_figure)
        self.current_photo = ImageTk.PhotoImage(image)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.current_photo, anchor=tk.NW)

    def save_graph(self) -> None:
        if self.current_figure is None:
            return
        filename = f"graph{datetime.now():%H_%M_%S}.png"
        self.current_figure.savefig(filename, dpi=100)
        messagebox.showinfo("Сохранение", f"График сохранен в файл {filename}")


def main() -> None:
    root = tk.Tk()
    ScatterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
