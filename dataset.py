"""
Задание 1. Подготовка данных к работе.

Файл загружает dataset.csv в глобальную переменную df. При прямом запуске
выводит сведения о наборе данных в консоль и дублирует их в report.txt.
"""

from pathlib import Path
from io import StringIO
import pandas as pd

DATASET_PATH = Path(__file__).with_name("dataset.csv")
REPORT_PATH = Path(__file__).with_name("report.txt")

# Глобальная переменная, требуемая в задании.
df = pd.read_csv(DATASET_PATH)

# Классификация колонок для варианта 6.
# Служебный индекс не используется в визуализациях и расчетах содержательных показателей.
SERVICE_COLUMNS = [col for col in ["Unnamed: 0"] if col in df.columns]

# Количественные / счетные значения, по которым можно строить числовые графики.
NUMERIC_COLUMNS = [
    col for col in ["Year", "Import", "Export ", "Production", "Consumption"] if col in df.columns
]

# Категориальные признаки и коды, суммы которых не дают содержательного результата.
CATEGORICAL_COLUMNS = [
    col
    for col in [
        "Domain Code",
        "Domain",
        "Area Code (M49)",
        "Area",
        "Element Code",
        "Item Code (CPC)",
        "Item",
        "Unit",
    ]
    if col in df.columns
]

# Если датасет неожиданно отличается, добавляем объектные колонки в категориальные,
# а числовые колонки, не являющиеся кодами и индексами, — в числовые.
for col in df.columns:
    if col in SERVICE_COLUMNS or col in NUMERIC_COLUMNS or col in CATEGORICAL_COLUMNS:
        continue
    if pd.api.types.is_numeric_dtype(df[col]):
        lower = col.lower()
        if "code" in lower or "id" in lower:
            CATEGORICAL_COLUMNS.append(col)
        else:
            NUMERIC_COLUMNS.append(col)
    else:
        CATEGORICAL_COLUMNS.append(col)

DISPLAY_NAMES = {
    "Domain Code": "Код домена",
    "Domain": "Раздел данных",
    "Area Code (M49)": "Код территории",
    "Area": "Территория",
    "Element Code": "Код показателя",
    "Item Code (CPC)": "Код продукции",
    "Item": "Вид продукции",
    "Year": "Год",
    "Unit": "Единица измерения",
    "Import": "Импорт",
    "Export ": "Экспорт",
    "Production": "Производство",
    "Consumption": "Потребление",
}


def display_name(column: str) -> str:
    return DISPLAY_NAMES.get(column, column)


def _dataframe_info_text(frame: pd.DataFrame) -> str:
    """Возвращает текст стандартной распечатки DataFrame.info()."""
    buffer = StringIO()
    frame.info(buf=buffer)
    return buffer.getvalue().rstrip()


def build_report() -> str:
    """Формирует текст отчета по датасету."""
    lines: list[str] = []

    lines.append(str(df.shape))
    lines.append(_dataframe_info_text(df))

    lines.append("Количество незаполненных ячеек по колонкам:")
    lines.append(df.isna().sum().to_string())

    lines.append("Служебные колонки:")
    lines.append(", ".join(SERVICE_COLUMNS) if SERVICE_COLUMNS else "не выделены")

    lines.append("Количественные / счетные колонки:")
    lines.append(", ".join(NUMERIC_COLUMNS) if NUMERIC_COLUMNS else "не выделены")

    lines.append("Категориальные колонки:")
    lines.append(", ".join(CATEGORICAL_COLUMNS) if CATEGORICAL_COLUMNS else "не выделены")

    lines.append("Колонка> среднее медиана отклонение")
    for col in NUMERIC_COLUMNS:
        values = pd.to_numeric(df[col], errors="coerce")
        mean_value = values.mean()
        median_value = values.median()
        std_value = values.std()
        lines.append(f"{col}> {mean_value:.2f}; {median_value:.2f}; {std_value:.2f}")

    for col in CATEGORICAL_COLUMNS:
        counts = df[col].value_counts(dropna=False)
        counts.index.name = None
        lines.append(str(col))
        lines.append(counts.to_string())

    return "\n".join(lines)


def main() -> None:
    report = build_report()
    print(report)
    REPORT_PATH.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
