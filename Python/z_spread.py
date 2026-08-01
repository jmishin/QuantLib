from typing import Any, Dict, List, Union
from datetime import datetime as dt
import QuantLib as ql
from datetime import datetime as dt, timedelta
from numpy import datetime64
import pandas as pd
import logging

from typing import Any, Tuple, Union, cast

from ql_plot import plot_1D
import re


# https://implementingquantlib.substack.com/p/spread-calculations
# https://www.quantlibguide.com/A%20taste%20of%20QuantLib.html
# https://www.quantlibguide.com/Spread%20calculations.html

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("QuantLibBondPricing")


def make_bond(forecast_curve: ql.YieldTermStructureHandle):
    # Россельхозбанк, БO-03-002P (RU000A107S10)

    index = avg_ruonia_index(forecast_curve)
    load_fixings(r'data/ruonia.xlsx', index,
                 forecast_curve.referenceDate().to_date(), "RUONIA")

    issue_date = ql.Date(9, ql.February, 2024)
    maturity_date = ql.Date(29, ql.January, 2027)
    settlement_days = 0
    face_amount = 1_000.0
    day_counter = index.dayCounter()
    gearing = 1.0
    spread = 0.013

    schedule = ql.MakeSchedule(
        effectiveDate=issue_date,
        terminationDate=maturity_date,
        tenor=ql.Period("31D"),
        calendar=ql.Russia(),
        convention=ql.Unadjusted,
        # backwards=False,
        # forwards=True,
        rule=ql.DateGeneration.Forward
    )

    leg = ql.Leg()

    for i in range(len(schedule) - 1):
        cp = ql.OvernightIndexedCoupon(
            ql.Russia(ql.Russia.Settlement).adjust(schedule[i + 1]),
            face_amount,
            schedule[i],
            schedule[i + 1],
            index,
            gearing,
            spread,
            ql.Date(),
            ql.Date(),
            day_counter,
            False,
            ql.RateAveraging.Simple,
            31 + 7
        )
        leg.append(cp)

    # Используем стандартный конструктор базового класса Bond
    bond = ql.Bond(settlement_days, ql.Russia(
        ql.Russia.Settlement), issue_date, leg)

    pricer = ql.ArithmeticLookbackONCouponPricer()
    ql.setCouponPricer(bond.cashflows(), pricer)

    return bond


def make_bond_2(forecast_curve: ql.YieldTermStructureHandle):
    # ВЭБ.РФ, ПБО-002Р-40 (RU000A107X96)

    index = avg_ruonia_index(forecast_curve)
    load_fixings(r'data/ruonia.xlsx', index,
                 forecast_curve.referenceDate().to_date(), "RUONIA")

    issue_date = ql.Date(9, ql.April, 2024)
    maturity_date = ql.Date(30, ql.March, 2032)
    settlement_days = 0
    face_amount = 1_000.0
    day_counter = index.dayCounter()
    gearing = 1.0
    spread = 0.014

    schedule = ql.MakeSchedule(
        effectiveDate=issue_date,
        terminationDate=maturity_date,
        tenor=ql.Period("91D"),
        calendar=ql.Russia(),
        convention=ql.Unadjusted,
        # backwards=False,
        # forwards=True,
        rule=ql.DateGeneration.Forward
    )

    leg = ql.Leg()

    for i in range(len(schedule) - 1):
        cp = ql.OvernightIndexedCoupon(
            ql.Russia(ql.Russia.Settlement).adjust(schedule[i + 1]),
            face_amount,
            schedule[i],
            schedule[i + 1],
            index,
            gearing,
            spread,
            ql.Date(),
            ql.Date(),
            day_counter,
            False,
            ql.RateAveraging.Simple,
            7
        )
        leg.append(cp)

    # Используем стандартный конструктор базового класса Bond
    bond = ql.Bond(settlement_days, ql.Russia(
        ql.Russia.Settlement), issue_date, leg)

    pricer = ql.ArithmeticLookbackONCouponPricer()
    ql.setCouponPricer(bond.cashflows(), pricer)

    return bond


def make_bond_3(forecast_curve: ql.YieldTermStructureHandle):
    # RU000A105W08
    # МЕТАЛЛОИНВЕСТ 001P-04

    index = avg_keyrate_index(forecast_curve)
    load_fixings(r'data/cbr.xlsx', index,
                 forecast_curve.referenceDate().to_date(), "KeyRate")

    issue_date = ql.Date().from_date(dt.fromisoformat("2023-02-22"))
    maturity_date = ql.Date().from_date(dt.fromisoformat("2027-02-17"))
    settlement_days = 0
    face_amount = 1_000.0
    day_counter = index.dayCounter()
    gearing = 1.0
    spread = 0.013 + 0.0  # spread + KC-RUONIA basis

    schedule = ql.MakeSchedule(
        effectiveDate=issue_date,
        terminationDate=maturity_date,
        tenor=ql.Period("182D"),
        calendar=ql.Russia(),
        convention=ql.Unadjusted,
        # backwards=False,
        # forwards=True,
        rule=ql.DateGeneration.Forward
    )

    leg = ql.Leg()

    for i in range(len(schedule) - 1):
        cp = ql.IborCoupon(
            ql.Russia(ql.Russia.Settlement).adjust(schedule[i + 1]),
            face_amount,
            schedule[i],
            schedule[i + 1],
            5,
            index,
            gearing,
            spread,
            ql.Date(),
            ql.Date(),
            day_counter,
            True
        )
        leg.append(cp)

    # Используем стандартный конструктор базового класса Bond
    bond = ql.Bond(settlement_days, ql.Russia(
        ql.Russia.Settlement), issue_date, leg)

    pricer = ql.BlackIborCouponPricer()
    volatility = 0.0
    vol = ql.OptionletVolatilityStructureHandle(ql.ConstantOptionletVolatility(
        0, ql.Russia(), ql.ModifiedFollowing, volatility, ql.Actual365Fixed()))
    pricer.setCapletVolatility(vol)

    ql.setCouponPricer(bond.cashflows(), pricer)

    return bond


def make_bond_4():

    # Россия, 26233 (ОФЗ-ПД, SU26233RMFS5) RU000A101F94

    issue_date = ql.Date(19, ql.February, 2020)
    maturity_date = ql.Date(18, ql.July, 2035)
    settlement_days = 0
    face_amount = 1_000.0
    day_counter = ql.Actual365Fixed()
    rate = 0.061

    schedule = ql.MakeSchedule(
        effectiveDate=issue_date,
        terminationDate=maturity_date,
        tenor=ql.Period("182D"),
        calendar=ql.Russia(),
        convention=ql.Unadjusted,
        rule=ql.DateGeneration.Backward
    )

    leg = ql.Leg()

    rounding = ql.ClosestRounding(2)

    for i in range(len(schedule) - 1):
        cp = ql.FixedRateCoupon(
            ql.Russia(ql.Russia.Settlement).adjust(schedule[i + 1]),
            face_amount,
            rate,
            day_counter,
            schedule[i],
            schedule[i + 1],
            paymentRounding=rounding
        )
        leg.append(cp)

    bond = ql.Bond(
        settlement_days,
        ql.Russia(ql.Russia.Settlement),
        issue_date,
        leg
    )

    return bond


def make_bond_5(forecast_curve: ql.YieldTermStructureHandle):
    # Россия, 29026 (ОФЗ-ПК, SU29026RMFS0) RU000A10A7D2

    index = cmp_ruonia_index(forecast_curve)
    load_fixings(r'data/ruonia.xlsx', index,
                 forecast_curve.referenceDate().to_date(), "RUONIA")

    issue_date = ql.Date().from_date(dt.fromisoformat("2024-12-04"))
    maturity_date = ql.Date().from_date(dt.fromisoformat("2038-09-04"))
    settlement_days = 0
    face_amount = 1_000.0
    day_counter = index.dayCounter()
    gearing = 1.0
    spread = 0.0  # spread + KC-RUONIA basis

    schedule = ql.MakeSchedule(
        effectiveDate=issue_date,
        terminationDate=maturity_date,
        tenor=ql.Period("3M"),
        calendar=ql.NullCalendar(),
        convention=ql.Unadjusted,
        # backwards=False,
        # forwards=True,
        rule=ql.DateGeneration.Forward
    )

    leg = ql.Leg()

    for i in range(len(schedule) - 1):
        cp = ql.OvernightIndexedCoupon(
            ql.Russia(ql.Russia.Settlement).adjust(schedule[i + 1]),
            face_amount,
            schedule[i],
            schedule[i + 1],
            index,
            gearing,
            spread,
            ql.Date(),
            ql.Date(),
            day_counter,
            False,
            ql.RateAveraging.Compound,
            7,
            0,
            applyObservationShift=True,
            paymentRounding=ql.ClosestRounding(2)
        )
        leg.append(cp)

    # Используем стандартный конструктор базового класса Bond
    bond = ql.Bond(settlement_days, ql.Russia(
        ql.Russia.Settlement), issue_date, leg)

    return bond


def make_bond_6(forecast_curve: ql.YieldTermStructureHandle):
    # Облигации: Россия, 29028 (ОФЗ-ПК, SU29028RMFS6) (FIGI BBG01YH390G2, 29028RMFS, ОФЗ 29028, RU000A10D4Z9)

    index = cmp_ruonia_index(forecast_curve)
    load_fixings(r'data/ruonia.xlsx', index,
                 forecast_curve.referenceDate().to_date(), "RUONIA")

    issue_date = ql.Date().from_date(dt.fromisoformat("2025-10-22"))
    maturity_date = ql.Date().from_date(dt.fromisoformat("2039-10-22"))
    settlement_days = 0
    face_amount = 1_000.0
    day_counter = index.dayCounter()
    gearing = 1.0
    spread = 0.0

    schedule = ql.MakeSchedule(
        effectiveDate=issue_date,
        terminationDate=maturity_date,
        tenor=ql.Period("3M"),
        calendar=ql.NullCalendar(),
        convention=ql.Unadjusted,
        # backwards=False,
        # forwards=True,
        rule=ql.DateGeneration.Forward
    )

    leg = ql.Leg()

    for i in range(len(schedule) - 1):
        cp = ql.OvernightIndexedCoupon(
            ql.Russia(ql.Russia.Settlement).adjust(
                schedule[i + 1], ql.Following),
            face_amount,
            schedule[i],
            schedule[i + 1],
            index,
            gearing,
            spread,
            ql.Date(),
            ql.Date(),
            day_counter,
            False,
            ql.RateAveraging.Compound,
            7,
            0,
            applyObservationShift=True,
            paymentRounding=ql.ClosestRounding(2)
        )
        leg.append(cp)

    # Используем стандартный конструктор базового класса Bond
    bond = ql.Bond(settlement_days, ql.Russia(
        ql.Russia.Settlement), issue_date, leg)

    return bond


def make_ofz_fix(isin: str, issue_date: dt, maturity_date: dt, rate: float, c_coupons: int | None) -> ql.Bond:

    settlement_days = 0
    face_amount = 1_000.0
    day_counter = ql.Actual365Fixed()

    schedule = ql.MakeSchedule(
        effectiveDate=ql.Date().from_date(issue_date),
        terminationDate=ql.Date().from_date(maturity_date),
        tenor=ql.Period("182D"),
        calendar=ql.Russia(),
        convention=ql.Unadjusted,
        rule=ql.DateGeneration.Backward
    )

    first_date = None
    first_dates_dict = {"RU000A102BT8": dt(2021, 5, 26)}
    if isin in first_dates_dict.keys():
        first_date = ql.Date().from_date(first_dates_dict[isin])
    elif c_coupons and (len(schedule) - 1) > c_coupons:
        first_date = schedule[2]

    if (first_date):

        schedule = ql.MakeSchedule(
            effectiveDate=ql.Date().from_date(issue_date),
            terminationDate=ql.Date().from_date(maturity_date),
            tenor=ql.Period("182D"),
            calendar=ql.Russia(),
            convention=ql.Unadjusted,
            rule=ql.DateGeneration.Backward,
            firstDate=first_date
        )

    leg = ql.Leg()

    rounding = ql.ClosestRounding(2)

    for i in range(len(schedule) - 1):
        cp = ql.FixedRateCoupon(
            ql.Russia(ql.Russia.Settlement).adjust(schedule[i + 1]),
            face_amount,
            rate,
            day_counter,
            schedule[i],
            schedule[i + 1],
            paymentRounding=rounding
        )
        leg.append(cp)

    bond = ql.Bond(
        settlement_days,
        ql.Russia(ql.Russia.Settlement),
        ql.Date().from_date(issue_date),
        leg
    )

    return bond


def make_ofz_ruonia_cmp(forecast_curve: ql.YieldTermStructureHandle, issue_date: dt, maturity_date: dt) -> ql.Bond:

    index = cmp_ruonia_index(forecast_curve)
    load_fixings(r'data/ruonia.xlsx', index,
                 forecast_curve.referenceDate().to_date(), "RUONIA")

    settlement_days = 0
    face_amount = 1_000.0
    day_counter = index.dayCounter()
    gearing = 1.0
    spread = 0.0

    schedule = ql.MakeSchedule(
        effectiveDate=ql.Date().from_date(issue_date),
        terminationDate=ql.Date().from_date(maturity_date),
        tenor=ql.Period("3M"),
        calendar=ql.NullCalendar(),
        convention=ql.Unadjusted,
        # backwards=False,
        # forwards=True,
        rule=ql.DateGeneration.Forward
    )

    leg = ql.Leg()

    for i in range(len(schedule) - 1):
        cp = ql.OvernightIndexedCoupon(
            ql.Russia(ql.Russia.Settlement).adjust(
                schedule[i + 1], ql.Following),
            face_amount,
            schedule[i],
            schedule[i + 1],
            index,
            gearing,
            spread,
            ql.Date(),
            ql.Date(),
            day_counter,
            False,
            ql.RateAveraging.Compound,
            7,
            0,
            applyObservationShift=True,
            paymentRounding=ql.ClosestRounding(2)
        )
        leg.append(cp)

    # Используем стандартный конструктор базового класса Bond
    bond = ql.Bond(settlement_days, ql.Russia(
        ql.Russia.Settlement), ql.Date().from_date(issue_date), leg)

    return bond


def avg_ruonia_index(forecast_curve: ql.YieldTermStructureHandle) -> ql.OvernightIndex:

    cal = ql.BespokeCalendar("no_calendar")

    return ql.OvernightIndex("AVG_BOND_RUONIA", 0, ql.RUBCurrency(), cal, ql.Actual365Fixed(), forecast_curve)


def cmp_ruonia_index(forecast_curve: ql.YieldTermStructureHandle) -> ql.OvernightIndex:

    cal = ql.NullCalendar()

    return ql.OvernightIndex("CMP_BOND_RUONIA", 0, ql.RUBCurrency(), cal, ql.ActualActual(ql.ActualActual.ISDA), forecast_curve)


def avg_keyrate_index(forecast_curve: ql.YieldTermStructureHandle) -> ql.OvernightIndex:

    cal = ql.Russia()
    return ql.OvernightIndex("AVG_BOND_KEYRATE", 0, ql.RUBCurrency(), cal, ql.Actual365Fixed(), forecast_curve)


def ruonia_index(forecast_curve: ql.YieldTermStructureHandle | None) -> ql.OvernightIndex:

    cal = ql.Russia()  # ql.BespokeCalendar("no_calendar")

    if forecast_curve:
        return ql.OvernightIndex("RUONIA", 0, ql.RUBCurrency(), cal, ql.ActualActual(ql.ActualActual.ISDA), forecast_curve)
    return ql.OvernightIndex("RUONIA", 0, ql.RUBCurrency(), cal, ql.ActualActual(ql.ActualActual.ISDA))


def load_ois_data(quote_date: dt, file_path: str = "../ois_ruonia.xlsx") -> dict:
    """Читает данные из Excel и формирует словарь со ставками на определенную дату.

    :param file_path: Путь к файлу Excel.
    :param quote_date: Объект datetime (или date) для фильтрации.
    """
    df = pd.read_excel(file_path)

    # Приводим входящую дату к строке ISO (ГГГГ-ММ-ДД)
    target_date_iso = quote_date.strftime("%Y-%m-%d")

    # Приводим колонку quoteDate к формату ISO
    # Если pandas уже распознал её как datetime, используем .dt.strftime
    if pd.api.types.is_datetime64_any_dtype(df["quoteDate"]):
        df["quoteDate_iso"] = df["quoteDate"].dt.strftime("%Y-%m-%d")
    else:
        # Если в Excel это была строка (например, '07.07.2026'), парсим её и переводим в ISO
        df["quoteDate_iso"] = (
            pd.to_datetime(df["quoteDate"], dayfirst=True, errors="coerce")
            .dt.strftime("%Y-%m-%d")
        )

    # Фильтруем по ISO дате, убираем "No data" и пустые значения
    df_filtered = df[
        (df["quoteDate_iso"] == target_date_iso)
        & (df["rate"].notna())
        & (df["rate"] != "No data")
        & (df["rate"] != "Нет данных")
        & (df["term"].notna())
    ].copy()

    # Очищаем строки от запятых и скрытых пробелов
    rates_str = (
        df_filtered["rate"]
        .astype(str)
        .str.replace(",", ".", regex=False)
        .str.replace(r"\s+", "", regex=True)
        .str.strip()
    )

    # Конвертируем в float и собираем словарь
    df_filtered["rate"] = rates_str.astype(float)
    ois_data = dict(zip(df_filtered["term"], df_filtered["rate"]))

    return ois_data


# Пример использования:
# from datetime import date
# target = date(2026, 7, 7)
# data = load_ois_data("path_to_your_file.xlsx", quote_date=target)
# print(data)


def make_rub_ois(curve_date):
    today = ql.Date().from_date(curve_date)
    ql.Settings.instance().evaluationDate = today

    # ois_data = dict(
    #     [
    #         ("1D", 16.99),
    #         ("1W", 16.95),
    #         ("2W", 16.91),
    #         ("1M", 17.0),
    #         ("2M", 17.15),
    #         ("3M", 17.0),
    #         ("6M", 16.85),
    #         ("9M", 16.3),

    #         ("1Y", 15.73),
    #         ("2Y", 14.59),
    #         ("3Y", 14.41),
    #         ("4Y", 14.24),
    #         ("5Y", 14.12),
    #         ("6Y", 14.16),
    #         ("7Y", 14.15),
    #         ("8Y", 14.12),
    #         ("9Y", 14.12),
    #         ("10Y", 14.14)
    #     ]
    # )

    ois_data = load_ois_data(curve_date)

    index = ruonia_index(None)

    settlement_days = 1

    ois_helpers = []
    for tenor in ois_data:
        q = ql.SimpleQuote(ois_data[tenor] / 100)

        if tenor == "1D":
            ois_helpers.append(
                ql.OISRateHelper.forDates(
                    today,
                    ql.Russia().advance(today, 1, ql.Days),
                    ql.QuoteHandle(q),
                    index,
                    # paymentFrequency=ql.Annual,
                )
            )
        else:
            ois_helpers.append(
                ql.OISRateHelper(
                    settlement_days,
                    ql.Period(tenor),
                    ql.QuoteHandle(q),
                    index,
                    # paymentFrequency=ql.Annual,
                )
            )

    curve = ql.PiecewiseNaturalCubicZero(
        0,
        ql.Russia(),
        ois_helpers,
        ql.Actual365Fixed()
    )

    handle = ql.YieldTermStructureHandle(curve)

    return handle


def make_rub_ois_flat_forward(curve_date):
    today = ql.Date().from_date(curve_date)
    ql.Settings.instance().evaluationDate = today

    ois_data = load_ois_data(curve_date)
    index = ruonia_index(None)
    settlement_days = 1

    ois_helpers = []
    for tenor in ois_data:
        q = ql.SimpleQuote(ois_data[tenor] / 100)
        if tenor == "ON":
            ois_helpers.append(
                ql.OISRateHelper.forDates(
                    today,
                    ql.Russia().advance(today, 1, ql.Days),
                    ql.QuoteHandle(q),
                    index,
                )
            )
        else:
            ois_helpers.append(
                ql.OISRateHelper(
                    settlement_days,
                    ql.Period(tenor),
                    ql.QuoteHandle(q),
                    index,
                )
            )
            last_quote = q

    # ois_helpers.append(
    #             ql.OISRateHelper(
    #                 settlement_days,
    #                 ql.Period("50Y"),
    #                 ql.QuoteHandle(last_quote),
    #                 index,
    #             )
    #         )

    params = [0,
              ql.Russia(),
              ois_helpers,
              ql.Actual365Fixed()
              ]

    piecewise_methods = {
       
        # 'PiecewiseLogLinearDiscount': ql.PiecewiseLogLinearDiscount(*params),      
        # 'PiecewiseLogMixedLinearCubicDiscount': ql.PiecewiseLogMixedLinearCubicDiscount(*params),    
        # 'PiecewiseLogParabolicCubicDiscount': ql.PiecewiseLogParabolicCubicDiscount(*params),
        # 'PiecewiseMonotonicLogParabolicCubicDiscount': ql.PiecewiseMonotonicLogParabolicCubicDiscount(*params),
        # 'PiecewiseMonotonicParabolicCubicZero': ql.PiecewiseMonotonicParabolicCubicZero(*params),
        'PiecewiseNaturalCubicZero': ql.PiecewiseNaturalCubicZero(*params),
        # 'PiecewiseNaturalLogCubicDiscount': ql.PiecewiseNaturalLogCubicDiscount(*params),      
        # 'PiecewiseParabolicCubicZero': ql.PiecewiseParabolicCubicZero(*params),    
    }

    handles = {k: add_tail(index, v) for k, v in piecewise_methods.items()}

    return handles


def add_tail(index, curve):
    # extend curve with flat forward 1D
    cal = index.fixingCalendar()
    last_date = curve.maxDate()
    last_date_1 = cal.advance(last_date, -1, ql.Days)
    last_fwd1d_rate = curve.forwardRate(
        last_date_1, last_date, index.dayCounter(), ql.Simple)
    last_df = curve.discount(last_date)

    # g_p = pd.read_excel('data/dynamic.xlsx')
    # g_p.set_index(['tradedate'], inplace=True)
    # beta0 = g_p.loc[[curve_date]]['B1'].values[0]
    # last_fwd1d_rate = ql.InterestRate(beta0/10000, index.dayCounter(), ql.Simple, ql.Annual)
    # logger.info(f"{curve_date} : {last_fwd1d_rate.rate()}")

    dates = ql.MakeSchedule(curve.referenceDate(), index.fixingCalendar().advance(
        curve.maxDate(), 10, ql.Years), ql.Period('1D'))
    dfs = []

    for i in range(len(dates)):
        d = dates[i]
        if (d <= last_date):
            last_df = curve.discount(d)
        else:
            last_df = last_df / (1 + last_fwd1d_rate.rate() *
                                 index.dayCounter().yearFraction(dates[i-1], dates[i]))
        dfs.append(last_df)

    assert (len(dfs) == len(dates))

    curve = ql.DiscountCurve(
        dates.dates(), dfs, index.dayCounter(), index.fixingCalendar(), ql.LogLinear())

    assert (curve.maxDate() == dates.dates()[-1])
    handle = ql.YieldTermStructureHandle(curve)
    return handle


def load_fixings(file_path: str, index: ql.Index, today: dt, index_name: str, sheet_name: str | None = 'Sheet1'):
    """Считывает данные RUONIA из Excel и загружает их в QuantLib."""
    try:

        if index_name == "RUONIA":
            rate_col = "ruo"
            date_col = "D0"
        elif index_name == "KeyRate":
            rate_col = "KeyRate"
            date_col = "DT"
        else:
            raise Exception(f"Unknown index{index_name}")

        if sheet_name is None:
            sheet_name = index_name

        df = pd.read_excel(file_path, sheet_name=sheet_name).dropna(
            subset=[date_col, rate_col])
        df[date_col] = pd.to_datetime(df[date_col])
        df = df[[date_col, rate_col]]

        date_range = pd.date_range(
            start=df[date_col].min(), end=today, freq='D')
        df_daily = df.set_index(date_col).reindex(date_range).ffill()
        df_daily.reset_index(level=0, inplace=True)
        df_daily.columns = [date_col, rate_col]
        df = df_daily

        df = df[df[date_col] < pd.to_datetime(today)]

        cal = index.fixingCalendar()

        ql_dates = []

        for _, r in df.iterrows():
            ql_date = ql.Date().from_date(r[date_col].to_pydatetime())
            rate = float(r[rate_col]) / 100.0
            if cal.isBusinessDay(ql_date):
                index.addFixing(ql_date, rate)
                ql_dates.append(ql_date)

    except Exception as e:
        logger.error(f"Ошибка при обработке или загрузке данных: {e}")
        raise e


def calculate_zspread_brent(today: ql.Date, bond: ql.Bond, base_curve: ql.YieldTermStructureHandle,
                            market_clean_price: float) -> float:
    """Рассчитывает Z-спред флоатера методом Brent через ZeroSpreadedTermStructure."""
    # logger.info(
    #     f"Запуск численного решателя Brent для поиска Z-спреда при цене {market_clean_price}...")

    spread_quote = ql.SimpleQuote(0.0)
    spread_handle = ql.QuoteHandle(spread_quote)

    # Строим spreaded-структуру (рыночный стандарт SimpleThenCompounded + Semiannual)
    spreaded_curve = ql.ZeroSpreadedTermStructure(
        base_curve, spread_handle, ql.Compounded, ql.Annual
    )

    spreaded_engine = ql.DiscountingBondEngine(
        ql.YieldTermStructureHandle(spreaded_curve))
    bond.setPricingEngine(spreaded_engine)

    # Целевая функция невязки для Brent: (Текущая чистая цена - Рыночная чистая цена)
    def objective_function(s: float) -> float:
        try:
            spread_quote.setValue(s)
            return bond.cleanPrice() - market_clean_price
        except Exception as e:
            logger.error(e)
        return 0.0

    solver = ql.Brent()
    accuracy = 1e-6
    guess = 0.0050  # Стартовое предположение: 50 bps
    step = 0.000001   # Шаг: 1 bp

    # Решаем уравнение objective_function(s) = 0
    z_spread = solver.solve(objective_function, accuracy, guess, step)
    return z_spread


def cashflows_table(instruments, discount_curve: ql.YieldTermStructureHandle | None = None) -> pd.DataFrame:
    """Строит детальный DataFrame по денежным потокам для любых объектов QuantLib.

    Добавлены поля:
        - fixing_weights: список весов (дней/долей) для каждого фиксинга в купоне.
    """
    # 1. Приводим входные данные к единому формату словаря {deal_id: instrument}
    if isinstance(instruments, dict):
        instruments_dict = instruments
    elif isinstance(instruments, (list, tuple)):
        instruments_dict = {f"deal_{i:2}": inst for i,
                            inst in enumerate(instruments, start=1)}
    else:
        instruments_dict = {"deal_1": instruments}

    records = []

    # 2. Основной цикл по всем объектам
    for deal_id, obj in instruments_dict.items():

        # Разворачиваем хелпер в базовый инструмент, если необходимо
        if hasattr(obj, "instrument"):
            instrument = obj.instrument()
        else:
            instrument = obj

        # Определяем структуру ног (Legs) для текущего инструмента
        if hasattr(instrument, "leg"):
            legs = [instrument.leg(i)
                    for i in range(instrument.numberOfLegs())]
        elif hasattr(instrument, "cashflows"):
            legs = [instrument.cashflows()]
        else:
            continue  # Пропускаем неподдерживаемые объекты

        # Итерируемся по каждой ноге инструмента
        for leg_idx, leg in enumerate(legs, start=1):
            for cf in leg:
                payment_date = cf.date().to_date()
                coupon = ql.as_coupon(cf)
                fl_coupon = ql.as_overnight_indexed_coupon(cf)
                # fix_coupon = ql.as_fixed_rate_coupon(cf)
                if fl_coupon is None:
                    fl_coupon = ql.as_floating_rate_coupon(cf)
                    is_overnight = False
                else:
                    is_overnight = True

                accrual_start = accrual_end = days = dcf = rate = convention = rate_type = None
                # Инициализируем поля фиксингов и весов
                first_fixing_date = last_fixing_date = None
                fixing_dates = fixing_rates = fixing_weights = None
                spread = None

                # Определяем купонные свойства
                if coupon is not None:
                    cf_type = "interest"
                    rate_type = "float" if fl_coupon is not None else "fix"
                    accrual_start = coupon.accrualStartDate().to_date()
                    accrual_end = coupon.accrualEndDate().to_date()
                    days = accrual_end - accrual_start
                    dcf = coupon.accrualPeriod()
                    convention = coupon.dayCounter().name()
                    rate = coupon.rate() * 100

                    if fl_coupon is not None:

                        spread = fl_coupon.spread() * 100

                        # try:
                        #     # Попытка работы со специфичным интерфейсом Overnight купонов

                        #     # Извлекаем веса фиксингов (число дней действия ставки)
                        #     if hasattr(fl_coupon, "fixingWeights"):
                        #         ≈
                        #     elif hasattr(fl_coupon, "dt"):

                        # except AttributeError:
                        #     pass

                        # Если это обычный флоатер (не овернайт) — у него 1 дата и вес равен 1 купонному периоду/дню
                        if not is_overnight:

                            fix_date = fl_coupon.fixingDate()
                            first_fixing_date = last_fixing_date = fix_date.to_date()
                            fixing_dates = [fix_date.to_date()]
                            fixing_rates = [fl_coupon.index().fixing(fix_date)]
                            # Для классического купона вес единичный
                            fixing_weights = [1]
                        else:
                            fixing_dates = [d.to_date().isoformat()[:10]
                                            for d in fl_coupon.fixingDates()]
                            fixing_rates = [fl_coupon.index().fixing(d)
                                            for d in fl_coupon.fixingDates()]

                            if (len(fixing_dates)):
                                first_fixing_date = fixing_dates[0]
                                last_fixing_date = fixing_dates[-1]
                                fixing_dates = [d.to_date().isoformat()[:10]
                                                for d in fl_coupon.fixingDates()]
                                fixing_rates = [fl_coupon.index().fixing(
                                    d) for d in fl_coupon.fixingDates()]
                                fixing_weights = list(fl_coupon.dt())
                else:
                    cf_type = "principal"

                today = df = payment_dcf = zero_rate = None
                if discount_curve:
                    today = discount_curve.referenceDate().to_date()
                    if (payment_date >= today):
                        df = discount_curve.discount(cf.date())
                        payment_dcf = discount_curve.dayCounter().yearFraction(
                            discount_curve.referenceDate(), cf.date())
                        zero_rate = discount_curve.zeroRate(
                            cf.date(), discount_curve.dayCounter(), ql.Compounded).rate()

                # Собираем финальную запись
                records.append(
                    {
                        "today": today,
                        "deal_id": deal_id,
                        "leg": leg_idx,
                        "type": cf_type,
                        "rate_type": rate_type,
                        "accrual_start": accrual_start,
                        "accrual_end": accrual_end,
                        "payment_date": payment_date,
                        "days": days,
                        "convention": convention,
                        "dcf": dcf,
                        "payment_dcf": payment_dcf,
                        "df": df,
                        "zero_rate": zero_rate,
                        "rate": rate,
                        "spread": spread,
                        "amount": cf.amount(),
                        "first_fixing_date": first_fixing_date,
                        "last_fixing_date": last_fixing_date,
                        "fixing_dates": fixing_dates,
                        "fixing_rates": fixing_rates,
                        "fixing_weights": fixing_weights,
                    }
                )

    # 3. Формируем DataFrame и сортируем данные
    df = pd.DataFrame(records)
    if not df.empty:
        df = df.sort_values(
            by=["deal_id", "leg", "payment_date"]).reset_index(drop=True)

    return df


class ExcelPriceProvider:

    def __init__(self, file_path: str):
        """Инициализирует провайдер данных и строит быстрый индекс для всех колонок."""

        # Вычисляем, какие типы данных применить при чтении
        # SECID читаем как строку, чтобы не потерялись ведущие нули
        dtype_dict = {"SECID": str}

        # Считываем весь файл
        df = pd.read_excel(file_path, dtype=dtype_dict)

        # 2. Очищаем текстовые поля SECID
        df["SECID"] = df["SECID"].astype(str).str.strip()

        # 3. Приводим TRADEDATE к типу datetime64
        if not pd.api.types.is_datetime64_any_dtype(df["TRADEDATE"]):
            df["TRADEDATE"] = pd.to_datetime(df["TRADEDATE"], errors="coerce")

        # 4. Удаляем строки, где нет обязательных ключей индекса
        df = df.dropna(subset=["SECID", "TRADEDATE"])

        # 5. Очищаем и нормализуем числовые колонки (все, кроме ключей)
        key_cols = ["SECID", "TRADEDATE"]
        for col in df.columns:
            if col in key_cols:
                continue

            # Если колонка текстовая, очищаем от пробелов и меняем запятые на точки
            if df[col].dtype == object:
                df[col] = (
                    df[col]
                    .astype(str)
                    .str.replace(",", ".", regex=False)
                    .str.replace(r"\s+", "", regex=True)
                )

            # Пробуем конвертировать в числа. Если не получается (например, текстовое имя),
            # errors='ignore' оставит колонку в исходном виде (строкой).
            df[col] = pd.to_numeric(df[col], errors="coerce")

        # 6. Строим MultiIndex по ключевым колонкам и сортируем его
        df = df.set_index(key_cols).sort_index()

        # Сохраняем весь DataFrame в память
        self._data = df

    def get_values(
        self, isin: str, trade_date: dt, columns: Union[List[str], Tuple[str, ...]]
    ) -> Tuple[Any, ...]:
        """Универсальный метод.

        Принимает ISIN, дату и перечень колонок. Возвращает кортеж значений в
        соответствующем порядке.
        """
        target_date = pd.Timestamp(trade_date).normalize()
        target_isin = str(isin).strip()

        try:
            # Получаем срез данных для ключа (isin, date)
            idx = cast(Any, (target_isin, target_date))
            row_data = self._data.loc[idx]

            # Страховка от дублей в Excel (если индекс неуникальный, loc вернет DataFrame)
            if isinstance(row_data, pd.DataFrame):
                row_data = row_data.iloc[-1]

            result_list = []
            for col in columns:
                if col not in row_data.index:
                    raise KeyError(
                        f"Колонка '{col}' отсутствует в исходном файле данных."
                    )

                val = row_data[col]

                # Проверяем на NaN (пустое значение в Excel)
                if pd.isna(val):
                    val = None
                # Конвертируем типы numpy в стандартные типы Python
                elif hasattr(val, "item"):
                    val = val.item()

                result_list.append(val)

            # Возвращаем строго кортеж
            return tuple(result_list)

        except KeyError:
            raise KeyError(
                f"Комбинация ISIN {target_isin} и даты {target_date.strftime('%Y-%m-%d')} не найдена в индексе."
            )


def load_bond_list(file_name: str = 'data/bonds.xlsx') -> pd.DataFrame:
    df = pd.read_excel(file_name)
    df['SECID'] = df["Бумага"].str.extract(r"([A-Z]{2}[A-Z0-9]{10})")
    return df


def main():
    try:
        logger.info(f"ql.__version__ = {ql.__version__}")

        # 1. Задаем параметры и диапазон дат

        start_date = dt(2026, 1, 1)  # Начало диапазона
        end_date = dt.today()  # Конец диапазона
        bps = 1e-4

        # Список для сохранения результатов каждой итерации
        results_list = []

        provider = ExcelPriceProvider("data/history.xlsx")

        # securities = {"SU29028RMFS6":make_bond_6, "SU29026RMFS0":make_bond_5}
        bonds_df = load_bond_list('data/ofz_fix.xlsx')
        securities = pd.read_excel('data/securities.xlsx')
        securities = securities.set_index('isin')

        # 2. Цикл по диапазону дат и бумагам
        bonds = {}
        base_curve = None
        for current_date in [d.to_date() for d in ql.Russia().businessDayList(ql.Date().from_date(start_date), ql.Date().from_date(end_date))]:
            try:

                # Настройка QuantLib на текущую дату
                today = ql.Date().from_date(current_date)
                ql.Settings.instance().evaluationDate = today

                # Инициализация кривой и облигации
                curves = make_rub_ois_flat_forward(current_date)
                # forecast_curve = make_rub_ois_flat_forward(current_date)
                for curve_name, forecast_curve in curves.items():
                    # plot_1D(forecast_curve)

                    # for sec_id, builder in securities.items():
                    for idx, r in bonds_df.iterrows():

                        isin = r['ISIN']
                        sec_id = securities.loc[isin]['secid']
                        effective_date = r['Начало начисления купонов']
                        maturity_date = r['Погашение']
                        rate = r['Текущий купон, %']
                        rate = rate / 100 if rate else 0
                        coupon_counts = re.findall(r"1-(\d+)\s+купоны", r['Купон'])
                        if len(coupon_counts) > 0:
                            c_coupons = int(coupon_counts[0])
                        else:
                            c_coupons = None

                        # if (isin not in ['RU000A102BT8']):
                        #     continue

                        if r['Тип ставки'] == 'Фиксированная':
                            bond = make_ofz_fix(
                                isin, effective_date, maturity_date, rate, c_coupons)
                        else:
                            bond = make_ofz_ruonia_cmp(
                                forecast_curve, effective_date, maturity_date)

                            # Получаем цену на текущую дату
                        close_price, moex_z_spread, moex_aci, moex_z_spread_waprice, wap_price, moex_ytm_at_wap = provider.get_values(
                            sec_id, current_date, ['CLOSE', 'ZSPREAD', 'ACCINT', 'ZSPREADATWAPRICE', 'WAPRICE', 'YIELDATWAP'])

                        clean_price = wap_price

                        if moex_z_spread is None:
                            logger.warning(
                                f"Нет moex_z_spread для {sec_id} на {current_date}, пропускаем.")
                            continue

                        base_curve = forecast_curve
                        pricing_engine = ql.DiscountingBondEngine(base_curve)
                        bond.setPricingEngine(pricing_engine)

                        market_price = ql.BondPrice(
                            clean_price, ql.BondPrice.Clean)

                        # Расчет метрик
                        npv = bond.NPV()
                        aci = bond.accruedAmount(
                            today) * bond.notional(today) / 100
                        ytm = (
                            bond.bondYield(
                                market_price,
                                ql.Actual365Fixed(),
                                ql.Compounded,
                                ql.Annual,
                            )
                            * 100
                        )
                        z_spread = (
                            calculate_zspread_brent(
                                today, bond, forecast_curve, market_price.amount()
                            )
                            / bps
                        )

                        # if current_date == dt(2026, 7, 15).date():
                        #     if sec_id == "SU26237RMFS6":
                        #         user_input = input("Enter something: ")
                        #         logger.info(f"{bond.accruedAmount(ql.Date().from_date(current_date))}")

                        logger.info(
                            f"Расчет для {curve_name}-{sec_id}-{current_date} успешно выполнен.")

                        ttm = (maturity_date.to_pydatetime().date() -
                            current_date) / 365
                        # Сохраняем метрики дня в словарь
                        results_list.append(
                            {
                                "Date": current_date.strftime("%Y-%m-%d"),
                                "Curve": curve_name,
                                "SECID": sec_id,
                                "Maturity": ttm,
                                "CleanPrice": clean_price,
                                "NPV": npv,
                                "ACI": aci,
                                "YTM": ytm,
                                "Z_Spread": z_spread,
                                "ZSPREAD": moex_z_spread * 100 if moex_z_spread is not None else None,
                                "ZSPREADATWAPRICE": moex_z_spread_waprice * 100 if moex_z_spread_waprice is not None else None,
                                "ACCINT": moex_aci,
                                "YIELDATWAP": moex_ytm_at_wap
                            }
                        )

                        # # Опционально: сохраняем кэш-флоу для каждого дня отдельно
                        # cf_table = cashflows_table(bond, base_curve)
                        # cf_table.to_excel(
                        #     f"out/{current_date.strftime('%Y-%m-%d')}_{sec_id}_cf.xlsx"
                        # )
                        # # break
                        bonds[isin] = bond

            except Exception as item_error:
                logger.exception(f"Ошибка при расчете на дату {current_date}: {item_error}", item_error)

        # 3. Сохранение итоговой таблицы по всем датам в один файл
        if results_list:
            df_results = pd.DataFrame(results_list)
            df_results['Diff_ZSpread'] = (
                df_results['ZSPREADATWAPRICE'] - df_results['Z_Spread']).round(1)
            df_results['Diff_YTM'] = (
                df_results['YIELDATWAP'] - df_results['YTM']).round(2)
            df_results['Diff_ACI'] = (
                df_results['ACCINT'] - df_results['ACI']).round(2)

            print(df_results.groupby(['Curve', 'SECID']).agg({
                'Diff_ZSpread': ['min', 'max', 'mean'],
                'Diff_YTM': ['min', 'max', 'mean'],
                'Diff_ACI': ['min', 'max', 'mean']
            })
            )
            output_path = f"out/metrics_history.xlsx"
            df_results.to_excel(output_path, index=False)
            logger.info(f"Все результаты успешно сохранены в {output_path}")
        else:
            logger.warning("Нет данных для сохранения.")

        cf_all = cashflows_table(bonds, base_curve)
        cf_all = cf_all[cf_all['type'].isin(['interest'])]
        cf_all.to_excel('out/all_bonds_cf.xlsx')

    except Exception as e:
        logger.error(f"Глобальная ошибка в main: {e}")


if __name__ == "__main__":
    main()
