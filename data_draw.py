"""
Задание 4. Разработка системы модификации визуализаций данных.

Приложение построено на основе улучшенной визуализации: поддерживает выбор
колонок и цветовой схемы, а также режим рисования поверх графика с выбором
цвета и толщины линии. Последнюю завершенную линию можно отменить Ctrl+Z.
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from PIL import Image, ImageDraw, ImageTk

import dataset

# Индивидуальный код студента для расчета параметров визуализации.
STUDENT_ID = "ГБФИТВ5179/22-cД"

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


def default_line_width(value: str) -> int:
    return recursive_digit_sum(value) // 2 + 5


def default_brush_color(value: str) -> str:
    digits = "".join(ch for ch in str(value) if ch.isdigit())[-6:].rjust(6, "0")
    red = int(digits[0:2])
    green = int(digits[2:4])
    blue = int(digits[4:6])
    return f"#{red:02x}{green:02x}{blue:02x}"


def limited_categories(series, limit: int = 12):
    counts = series.astype(str).value_counts(dropna=False)
    return list(counts.head(limit).index)


class DrawApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Модификация визуализаций данных")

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

        self.brush_color = default_brush_color(STUDENT_ID)
        self.brush_width = tk.IntVar(value=default_line_width(STUDENT_ID))
        self.draw_mode = False
        self.is_drawing = False
        self.current_line: list[tuple[int, int, int, str]] = []
        self.finished_lines: list[list[tuple[int, int, int, str]]] = []

        self.current_figure: Figure | None = None
        self.base_image: Image.Image | None = None
        self.current_photo: ImageTk.PhotoImage | None = None

        self.top_panel = tk.Frame(root)
        self.top_panel.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        tk.Label(self.top_panel, text="Цветовая схема:").pack(side=tk.LEFT)
        self.cmap_box = ttk.Combobox(self.top_panel, values=CMAPS, state="readonly", width=16)
        self.cmap_box.set(DEFAULT_CMAP)
        self.cmap_box.pack(side=tk.LEFT, padx=5)
        self.cmap_box.bind("<<ComboboxSelected>>", self.on_cmap_changed)

        self.draw_button = tk.Button(self.top_panel, text="Рисование", command=self.toggle_draw_mode)
        self.draw_button.pack(side=tk.LEFT, padx=(20, 5))
        tk.Label(self.top_panel, text="Толщина:").pack(side=tk.LEFT)
        self.width_spin = tk.Spinbox(self.top_panel, from_=1, to=30, textvariable=self.brush_width, width=4)
        self.width_spin.pack(side=tk.LEFT, padx=5)
        self.color_button = tk.Button(self.top_panel, text="    ", bg=self.brush_color, command=self.choose_color)
        self.color_button.pack(side=tk.LEFT, padx=5)

        self.left_panel = tk.Frame(root)
        self.left_panel.grid(row=1, column=0, sticky="ns", padx=5, pady=5)

        self.canvas = tk.Canvas(root, width=760, height=540, bg="white", highlightthickness=1, highlightbackground="#999999")
        self.canvas.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<ButtonPress-3>", self.on_right_click)
        self.root.bind("<Control-z>", self.undo_last_line)
        self.root.bind("<Control-Z>", self.undo_last_line)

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

        self.draw_graph(reset_drawings=True)

    def is_numeric(self, column: str) -> bool:
        return column in self.numeric_columns

    def is_categorical(self, column: str) -> bool:
        return column in self.categorical_columns

    def select_x(self, column: str) -> None:
        self.stop_draw_mode()
        self.x_column = column
        self.draw_graph(reset_drawings=True)

    def select_y(self, column: str) -> None:
        self.stop_draw_mode()
        self.y_column = column
        self.draw_graph(reset_drawings=True)

    def on_cmap_changed(self, _event=None) -> None:
        self.stop_draw_mode()
        self.cmap_name = self.cmap_box.get()
        self.draw_graph(reset_drawings=True)

    def choose_color(self) -> None:
        _, color = colorchooser.askcolor(initialcolor=self.brush_color, title="Выбор цвета кисти")
        if color:
            self.brush_color = color
            self.color_button.configure(bg=self.brush_color)

    def toggle_draw_mode(self) -> None:
        if self.draw_mode:
            self.stop_draw_mode()
        else:
            self.draw_mode = True
            self.draw_button.configure(relief=tk.SUNKEN)
            try:
                self.canvas.configure(cursor="pencil")
            except tk.TclError:
                self.canvas.configure(cursor="crosshair")

    def stop_draw_mode(self) -> None:
        self.draw_mode = False
        self.is_drawing = False
        self.current_line = []
        self.draw_button.configure(relief=tk.RAISED)
        self.canvas.configure(cursor="")

    def on_right_click(self, _event) -> None:
        self.stop_draw_mode()

    def on_mouse_down(self, event) -> None:
        if not self.draw_mode:
            return
        self.is_drawing = True
        self.current_line = []
        self.add_draw_point(event.x, event.y)

    def on_mouse_drag(self, event) -> None:
        if not self.draw_mode or not self.is_drawing:
            return
        self.add_draw_point(event.x, event.y)

    def on_mouse_up(self, _event) -> None:
        if not self.is_drawing:
            return
        self.is_drawing = False
        if self.current_line:
            self.finished_lines.append(self.current_line)
            self.current_line = []

    def add_draw_point(self, x: int, y: int) -> None:
        if self.base_image is None:
            return
        if not (0 <= x < self.base_image.width and 0 <= y < self.base_image.height):
            return
        size = int(self.brush_width.get())
        point = (x, y, size, self.brush_color)
        self.current_line.append(point)
        half = max(size // 2, 1)
        self.canvas.create_rectangle(x - half, y - half, x + half, y + half, fill=self.brush_color, outline=self.brush_color, tags="drawing")

    def undo_last_line(self, _event=None) -> None:
        if self.is_drawing:
            return
        if not self.finished_lines:
            return
        self.finished_lines.pop()
        self.redraw_canvas_with_drawings()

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

    def draw_graph(self, reset_drawings: bool = False) -> None:
        self.current_figure = self.make_figure()
        self.base_image = self.figure_to_image(self.current_figure)
        if reset_drawings:
            self.finished_lines = []
            self.current_line = []
        self.redraw_canvas_with_drawings()

    def redraw_canvas_with_drawings(self) -> None:
        if self.base_image is None:
            return
        image = self.render_final_image()
        self.current_photo = ImageTk.PhotoImage(image)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.current_photo, anchor=tk.NW)

    def render_final_image(self) -> Image.Image:
        if self.base_image is None:
            raise RuntimeError("График еще не построен")
        image = self.base_image.copy()
        draw = ImageDraw.Draw(image)
        for line in self.finished_lines:
            for x, y, size, color in line:
                half = max(size // 2, 1)
                draw.rectangle((x - half, y - half, x + half, y + half), fill=color, outline=color)
        return image

    def save_graph(self) -> None:
        if self.base_image is None:
            return
        filename = f"graph{datetime.now():%H_%M_%S}.png"
        self.render_final_image().save(filename)
        messagebox.showinfo("Сохранение", f"График сохранен в файл {filename}")


def main() -> None:
    root = tk.Tk()
    DrawApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
