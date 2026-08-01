import datetime as dt
from matplotlib import pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import QuantLib as ql


def plot_1D(curve_handle):
    # --- ЭТАЛОННЫЙ КОД ПОСТРОЕНИЯ 1D ФОРВАРДНОЙ СТАВКИ ---

    # 1. Раскрываем хэндл кривой
    curve = curve_handle.currentLink()
    ref_date = curve.referenceDate()
    calendar = curve.calendar()
    # ql.NullCalendar()  # или используйте календарь вашего рынка

    # 3. Задаем горизонт графика (например, на 5 лет вперед с шагом в 1 неделю)
    max_years = 20
    total_weeks = int(max_years * 52)

    dates_plot = []
    fwd_1d_rates = []

    # Опережающий шаг для расчета 1D форварда
    one_day_period = ql.Period(1, ql.Days)

    for i in range(total_weeks):
        # Текущая точка на кривой (сдвигаемся каждую неделю)
        current_date = ref_date + ql.Period(i, ql.Weeks)

        # Дата окончания 1D форвардного периода (через 1 рабочий день)
        next_date = calendar.advance(current_date, one_day_period)

        # Запоминаем дату для графика в формате datetime
        dates_plot.append(current_date.to_date())

        # Извлекаем 1D форвардную ставку.
        # Для дискретных периодов на рынке ВСЕГДА используется ql.Simple начисление!
        rate_1d = curve.forwardRate(
            current_date, next_date, curve.dayCounter(), ql.Simple
        ).rate()
        fwd_1d_rates.append(rate_1d)

    # 4. Визуализация в matplotlib
    fig, ax = plt.subplots(figsize=(10, 4.5))

    ax.plot(
        dates_plot,
        fwd_1d_rates,
        label="1-Day Forward Rate (Simple)",
        color="forestgreen",
        linewidth=2,
    )

    # Форматирование осей
    ax.yaxis.set_major_formatter(FuncFormatter(lambda r, pos: f"{r:.10%}"))
    ax.set_title("1D Forward Rate Curve", fontsize=12, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Forward Rate")
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()

    # Авто-наклон дат для читаемости
    fig.autofmt_xdate()

    plt.show()

import inspect
import re

if __name__ == "__main__":
    # --- ИНИЦИАЛИЗАЦИЯ ТЕСТОВОЙ КРИВОЙ (как в реальных примерах) ---
    today = ql.Date(16, 7, 2026)
    ql.Settings.instance().evaluationDate = today

    # Для демонстрации создадим простую кривую (у вас будет YieldTermStructureHandle)
    flat_curve = ql.FlatForward(0, ql.Russia(), 0.05, ql.ActualActual(ql.ActualActual.ISDA))
    curve_handle = ql.YieldTermStructureHandle(flat_curve)

    # plot_1D(curve_handle)


    # Get all classes exported by the library
    classes = inspect.getmembers(ql, inspect.isclass)

    # ^Piecewise   -> Строка строго должна начинаться с "Piecewise" (чувствительно к регистру)
    # .*           -> Между "Piecewise" и целевым словом может быть любой текст
    # (?i:forward|zero|discount) — флаг 'i' встроен внутрь группы
    pattern = r"^Piecewise.*(?i:forward|zero|discount)"
    for name, obj in classes:

        if re.search(pattern, name):
            print(f"'{name}':ql.{name}(*params),")




