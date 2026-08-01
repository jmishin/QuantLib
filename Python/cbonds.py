import datetime
import pandas as pd
import QuantLib as ql


def generate_cbonds_table(start_date_str, end_date_str, output_file="out/cbonds_table.csv"):
    # 1. Настройка календаря QuantLib для России
    calendar = ql.Russia()

    # Преобразование строк в формат даты
    start_dt = datetime.datetime.strptime(start_date_str, "%Y-%m-%d").date()
    end_dt = datetime.datetime.strptime(end_date_str, "%Y-%m-%d").date()

    # 2. Сбор только рабочих дней из диапазона
    working_days = []
    current_dt = start_dt
    while current_dt <= end_dt:
        ql_date = ql.Date(current_dt.day, current_dt.month, current_dt.year)
        if calendar.isBusinessDay(ql_date):
            # Конвертируем дату в порядковое число Excel (Excel Serial Date)
            # 1900-01-01 в Excel это 1, в Python разница составляет 2 дня из-за бага 1900 года в Excel
            excel_date = (current_dt - datetime.date(1899, 12, 30)).days
            working_days.append(excel_date)
        current_dt += datetime.timedelta(days=1)

    # 3. Базовый шаблон параметров (term и CbondsID) из вашего примера
    base_records = [
        ("ON", 1829), 
        ("1W", 93204),
        ("2W", 93206),
        ("1M", 93208),
        ("2M", 93210),
        ("3M", 93212),
        ("6M", 93214),
        ("9M", 93216),
        ("1Y", 93218),
        ("2Y", 93220),
        ("3Y", 93222),
        ("4Y", 93224),
        ("5Y", 93226),
        ("6Y", 93228),
        ("7Y", 93230),
        ("8Y", 94640),
        ("9Y", 94642),
        ("10Y", 98472),
    ]

    # 4. Формирование финального датасета
    table_data = []
    row_index = 2  # В Excel данные начинаются со 2-й строки (1-я строка — заголовки)

    for q_date in working_days:
        for term, cbonds_id in base_records:
            # Динамическое создание формул с привязкой к текущей строке Excel
            rate_formula = f"=@CBONDS.IndexValue($C{row_index};$A{row_index})"
            instrument_formula = f"=@CBONDS.IndexName($C{row_index})"

            table_data.append(
                [q_date, term, cbonds_id, rate_formula, instrument_formula]
            )
            row_index += 1

    # 5. Создание DataFrame и сохранение в Excel
    columns = ["quoteDate", "term", "CbondsID", "rate", "instrument"]
    df = pd.DataFrame(table_data, columns=columns)

    df.to_csv(output_file, index=False, sep=';')
    print(
        f"Таблица успешно создана! Сохранено строк: {len(df)} в файл '{output_file}'"
    )


# --- Пример запуска скрипта ---
if __name__ == "__main__":
    # Укажите нужный вам период (ГГГГ-ММ-ДД)
    START = "2026-01-01"
    END = datetime.date.today().isoformat()

    generate_cbonds_table(START, END)
