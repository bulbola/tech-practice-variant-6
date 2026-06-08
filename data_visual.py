"""
Задание 3. Разработка системы улучшенной визуализации данных.

Приложение поддерживает числовые и категориальные колонки, автоматически
выбирает тип графика и позволяет менять цветовую схему matplotlib.
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from PIL import Image, ImageTk

import dataset

# Индивидуальный код студента для расчета параметров визуализации.
STUDENT_ID = "ГБФИТВ5179/22-cД"

# Для фамилии на Е/Ё по заданию используется цветовая схема Greys.
DEFAULT_CMAP = "Greys"

CMAPS = [
    "viridis", "plasma", "inferno", "magma", "cividis", "Greys", "Purples", "Blues",
    "Greens", "Oranges", "Reds", "YlOrBr", "YlOrRd", "OrRd", "PuRd", "RdPu",
    "BuPu", "GnBu", "PuBu", "YlGnBu", "PuBuGn", "BuGn", "YlGn", "binary",
    "gist_yarg", "spring", "summer", "autumn", "winter",
]

MARKERS = {1: "^", 2: ">", 3: "o", 4: "s", 5: "P", 6: "h", 7: "*", 8: "H", 9: "<"}


def recursive_digit_sum(value: str) -> int:
    digits = [int(ch) for ch in str(value) if ch.isdigit()]
    if not digits:
        return 1
    total = sum(digits)
    while total > 9:
        total = sum(int(ch) for ch in str(total))
    return total if total != 0 else 1


def marker_for_student_id(value: str) -> str:
    return MARKERS[recursive_digit_sum(value)]


def limited_categories(series, limit: int = 12):
    """Возвращает категории для отображения, чтобы график не стал нечитаемым."""
    counts = series.astype(str).value_counts(dropna=False)
    return list(counts.head(limit).index)


class VisualApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Улучшенная визуализация данных")

        self.numeric_columns = list(dataset.NUMERIC_COLUMNS)
        self.categorical_columns = list(dataset.CATEGORICAL_COLUMNS)
        self.all_columns = [col for col in dataset.df.columns if col not in dataset.SERVICE_COLUMNS]
        if len(self.all_columns) < 2:
            messagebox.showerror("Ошибка", "В датасете должно быть не менее двух колонок")
            self.root.destroy()
            return

        self.x_column = self.numeric_columns[0] if self.numeric_columns else self.all_columns[0]
        self.y_column = self.numeric_columns[1] if len(self.numeric_columns) > 1 else self.all_columns[1]
        self.marker = marker_for_student_id(STUDENT_ID)
        self.cmap_name = DEFAULT_CMAP
        self.current_figure: Figure | None = None
        self.current_photo: ImageTk.PhotoImage | None = None

        self.top_panel = tk.Frame(root)
        self.top_panel.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        tk.Label(self.top_panel, text="Цветовая схема:").pack(side=tk.LEFT)
        self.cmap_box = ttk.Combobox(self.top_panel, values=CMAPS, state="readonly", width=16)
        self.cmap_box.set(DEFAULT_CMAP)
        self.cmap_box.pack(side=tk.LEFT, padx=5)
        self.cmap_box.bind("<<ComboboxSelected>>", self.on_cmap_changed)

        self.left_panel = tk.Frame(root)
        self.left_panel.grid(row=1, column=0, sticky="ns", padx=5, pady=5)

        self.canvas = tk.Canvas(root, width=760, height=540, bg="white", highlightthickness=1, highlightbackground="#999999")
        self.canvas.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)

        self.bottom_panel = tk.Frame(root)
        self.bottom_panel.grid(row=2, column=1, sticky="ew", padx=5, pady=5)

        self.save_button = tk.Button(self.left_panel, text="Сохранить", command=self.save_graph)
        self.save_button.pack(side=tk.BOTTOM, fill=tk.X, pady=(12, 0))

        tk.Label(self.left_panel, text="Ось Y").pack(fill=tk.X)
        for col in self.all_columns:
            tk.Button(self.left_panel, text=dataset.display_name(col), command=lambda c=col: self.select_y(c)).pack(fill=tk.X, pady=1)

        tk.Label(self.bottom_panel, text="Ось X").grid(row=0, column=0, rowspan=2, padx=(0, 10))
        for index, col in enumerate(self.all_columns):
            row = index // 7
            column = index % 7 + 1
            tk.Button(
                self.bottom_panel,
                text=dataset.display_name(col),
                width=16,
                command=lambda c=col: self.select_x(c),
            ).grid(row=row, column=column, padx=1, pady=1, sticky="ew")

        self.draw_graph()

    def is_numeric(self, column: str) -> bool:
        return column in self.numeric_columns

    def is_categorical(self, column: str) -> bool:
        return column in self.categorical_columns

    def select_x(self, column: str) -> None:
        self.x_column = column
        self.draw_graph()

    def select_y(self, column: str) -> None:
        self.y_column = column
        self.draw_graph()

    def on_cmap_changed(self, _event=None) -> None:
        self.cmap_name = self.cmap_box.get()
        self.draw_graph()

    def make_figure(self) -> Figure:
        fig = Figure(figsize=(7.6, 5.4), dpi=100)
        ax = fig.add_subplot(111)
        if self.x_column == self.y_column:
            frame = dataset.df[[self.x_column]].dropna()
        else:
            frame = dataset.df[[self.x_column, self.y_column]].dropna()
        cmap = self.cmap_name

        x_is_num = self.is_numeric(self.x_column)
        y_is_num = self.is_numeric(self.y_column)
        x_is_cat = self.is_categorical(self.x_column)
        y_is_cat = self.is_categorical(self.y_column)

        if self.x_column == self.y_column and x_is_num:
            values = frame[self.x_column]
            ax.hist(values, bins=20, color=matplotlib.colormaps[cmap](0.65), edgecolor="black")
            ax.set_xlabel(dataset.display_name(self.x_column))
            ax.set_ylabel("Количество")
            ax.set_title(f"Гистограмма: {dataset.display_name(self.x_column)}")

        elif self.x_column == self.y_column and x_is_cat:
            counts = frame[self.x_column].astype(str).value_counts(dropna=False).head(12)
            colors = matplotlib.colormaps[cmap]([i / max(len(counts) - 1, 1) for i in range(len(counts))])
            ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", colors=colors)
            ax.set_title(f"Круговая диаграмма: {dataset.display_name(self.x_column)}")

        elif y_is_cat and x_is_num:
            categories = limited_categories(frame[self.y_column])
            data = [frame.loc[frame[self.y_column].astype(str) == category, self.x_column].dropna() for category in categories]
            ax.boxplot(data, labels=categories, vert=False, patch_artist=True)
            ax.set_xlabel(dataset.display_name(self.x_column))
            ax.set_ylabel(dataset.display_name(self.y_column))
            ax.set_title(f"Коробочная диаграмма: {dataset.display_name(self.x_column)} по {dataset.display_name(self.y_column)}")

        elif x_is_cat:
            work = frame.copy()
            work[self.x_column] = work[self.x_column].astype(str)
            categories = limited_categories(work[self.x_column])
            grouped = work[work[self.x_column].isin(categories)][self.x_column].value_counts().reindex(categories)
            colors = matplotlib.colormaps[cmap]([i / max(len(grouped) - 1, 1) for i in range(len(grouped))])
            ax.bar(grouped.index, grouped.values, color=colors)
            ax.set_xlabel(dataset.display_name(self.x_column))
            ax.set_ylabel("Количество записей")
            ax.set_title(f"Столбчатая диаграмма: {dataset.display_name(self.x_column)}")
            ax.tick_params(axis="x", rotation=45)

        else:
            x_values = frame[self.x_column]
            y_values = frame[self.y_column]
            if not x_is_num:
                x_values = x_values.astype("category").cat.codes
            if not y_is_num:
                y_values = y_values.astype("category").cat.codes
            colors = range(len(frame))
            ax.scatter(x_values, y_values, c=colors, cmap=cmap, marker=self.marker, alpha=0.7)
            ax.set_xlabel(dataset.display_name(self.x_column))
            ax.set_ylabel(dataset.display_name(self.y_column))
            ax.set_title(f"Точечная диаграмма: {dataset.display_name(self.y_column)} от {dataset.display_name(self.x_column)}")

        ax.grid(True, alpha=0.25)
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
    VisualApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
