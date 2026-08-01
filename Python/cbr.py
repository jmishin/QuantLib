# -*- coding: utf-8 -*-
"""Скрипт для выгрузки ставок RUONIA с ЦБ РФ, расчета индекса и валидации результатов.

Реализовано на базе SOAP-сервиса DailyInfo Банка России.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import List

import actact
import pandas as pd
from zeep import Client
from zeep.exceptions import Fault
from zeep.helpers import serialize_object

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Константы
WSDL_URL = 'https://cbr.ru/DailyInfoWebServ/DailyInfo.asmx?WSDL'
DATE_FORMAT = "%Y-%m-%d"
OUTPUT_DIR = Path("data")


def get_client(wsdl_url: str = WSDL_URL) -> Client:
    """Создает и возвращает SOAP-клиент для API Банка России."""
    try:
        return Client(wsdl_url)
    except Exception as e:
        logger.error(f"Не удалось подключиться к SOAP-сервису: {e}")
        raise


def parse_soap_response(response) -> pd.DataFrame:
    """Преобразует XML/SOAP ответ от сервиса DailyInfo в pandas DataFrame."""
    if response is None:
        return pd.DataFrame()

    serialized = serialize_object(list(response))
    rows = []
    for record in serialized:
        row = {child.tag: child.text for child in record.getchildren()}
        rows.append(row)
    return pd.DataFrame(rows)


def update_column_types(
    df: pd.DataFrame,
    date_columns: List[str],
    numeric_columns: List[str]
) -> pd.DataFrame:
    """Приводит типы колонок DataFrame к датам (MSK) и числам."""
    df = df.copy()

    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], utc=True, format='ISO8601').dt.tz_convert(
                'Europe/Moscow').dt.tz_localize(None)
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def get_keyrate_data(client: Client, from_date: str, to_date: str) -> pd.DataFrame:
    """Получает оперативные данные KeyRate за указанный период."""
    logger.info(f"Запрос ставок KeyRate с {from_date} по {to_date}")
    try:
        response = client.service.KeyRateXML(fromDate=from_date, ToDate=to_date)
        df = parse_soap_response(response)
        return update_column_types(df, ["DT"], ["Rate"])
    except Fault as e:
        logger.error(f"Ошибка SOAP при получении KeyRate: {e}")
        return pd.DataFrame()

    
def get_ruonia_data(client: Client, from_date: str, to_date: str) -> pd.DataFrame:
    """Получает оперативные данные RUONIA за указанный период."""
    logger.info(f"Запрос ставок RUONIA с {from_date} по {to_date}")
    try:
        response = client.service.RuoniaXML(fromDate=from_date, ToDate=to_date)
        df = parse_soap_response(response)
        return update_column_types(df, ["D0", "DateUpdate"], ["ruo", "vol"])
    except Fault as e:
        logger.error(f"Ошибка SOAP при получении RUONIA: {e}")
        return pd.DataFrame()


def get_ruonia_index_data(client: Client, from_date: str, to_date: str) -> pd.DataFrame:
    """Получает официальный индекс и срочные версии RUONIA."""
    logger.info(f"Запрос индексов RUONIA с {from_date} по {to_date}")
    try:
        response = client.service.RuoniaSVXML(
            fromDate=from_date, ToDate=to_date)
        df = parse_soap_response(response)
        return update_column_types(
            df,
            ["DT"],
            ["RUONIA_Index", "RUONIA_AVG_1M", "RUONIA_AVG_3M", "RUONIA_AVG_6M"]
        )
    except Fault as e:
        logger.error(f"Ошибка SOAP при получении индексов RUONIA: {e}")
        return pd.DataFrame()


def calculate_custom_ruonia_index(start_date: str, end_date: str, df_ruonia: pd.DataFrame) -> pd.DataFrame:
    """Вычисляет накопленный индекс RUONIA по методике (через actact.year_fraction)."""
    if df_ruonia.empty:
        logger.warning("Передан пустой DataFrame для расчета индекса.")
        return pd.DataFrame()

    date_range = pd.date_range(start=start_date, end=end_date, freq="D")
    index_df = pd.DataFrame({"D0": date_range})

    merged_data = index_df.merge(
        df_ruonia, on="D0", how="left").set_index("D0")

    merged_data["ruonia_index"] = 1.0
    merged_data["last_ruonia_date"] = pd.to_datetime(start_date)
    merged_data["day_count_fraction"] = 0.0
    merged_data["mult"] = 0.0

    d1 = pd.to_datetime(start_date)
    last_ruonia_date = d1
    last_ruonia = merged_data.at[d1,
                                 "ruo"] if "ruo" in merged_data.columns else None
    last_ruonia_index = 1.0

    if pd.isnull(last_ruonia):
        logger.warning(
            f"Отсутствует базовая ставка RUONIA на дату начала: {start_date}")
        last_ruonia = 0.0

    for current_date, row in merged_data.iterrows():
        if current_date == d1:
            continue

        day_count_fraction = actact.year_fraction(
            last_ruonia_date, current_date)
        mult = (1.0 + (last_ruonia / 100.0) * day_count_fraction)
        new_ruonia_index = last_ruonia_index * mult

        merged_data.at[current_date, "day_count_fraction"] = day_count_fraction
        merged_data.at[current_date, "ruonia_index"] = new_ruonia_index
        merged_data.at[current_date, "last_ruonia_date"] = last_ruonia_date
        merged_data.at[current_date, "mult"] = mult

        current_ruo = row["ruo"]
        if pd.notnull(current_ruo):
            last_ruonia_date = current_date
            last_ruonia = current_ruo
            last_ruonia_index = new_ruonia_index

    return merged_data


def compare_indices(df_official: pd.DataFrame, df_calculated: pd.DataFrame) -> pd.DataFrame:
    """Объединяет официальный и расчетный индексы без дублирования колонок дат."""
    if df_official.empty or df_calculated.empty:
        logger.warning(
            "Один из датафреймов пуст. Сравнение индексов невозможно.")
        return pd.DataFrame()

    logger.info("Выполняется сопоставление по индексу и расчет отклонений...")

    # Прямой merge колонки DT официального DF и временного индекса расчетного DF
    comparison_df = df_official.merge(
        df_calculated[["ruonia_index", "ruo"]],
        left_on="DT",
        right_index=True,
        how="inner"
    )

    # Вычисляем разницу между официальным индексом ЦБ и расчетным
    comparison_df["index_difference"] = (
        comparison_df["RUONIA_Index"] - comparison_df["ruonia_index"]).abs()

    # Сортировка и фильтрация финального набора колонок
    columns_order = [
        "DT", "ruo", "RUONIA_Index", "ruonia_index", "index_difference",
        "RUONIA_AVG_1M", "RUONIA_AVG_3M", "RUONIA_AVG_6M"
    ]
    columns_order = [
        col for col in columns_order if col in comparison_df.columns]

    return comparison_df[columns_order].sort_values(by="DT")


def main() -> None:
    """Основная функция выполнения пайплайна."""
    start_date = "2010-01-11"
    end_date = datetime.now().strftime(DATE_FORMAT)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Запуск процесса выгрузки данных...")
    client = get_client()

    # 1. Получение оперативных ставок
    df_ruonia = get_ruonia_data(client, start_date, end_date)
    if not df_ruonia.empty:
        df_ruonia.to_excel(OUTPUT_DIR / "ruonia.xlsx", index=False)

    df_keyrate = get_keyrate_data(client, start_date, end_date)
    if not df_keyrate.empty:
        df_keyrate.to_excel(OUTPUT_DIR / "keyrate.xlsx", index=False)

    # 2. Получение официального индекса ЦБ
    df_official_index = get_ruonia_index_data(client, start_date, end_date)
    if not df_official_index.empty:
        df_official_index.to_excel(
            OUTPUT_DIR / "ruonia_index.xlsx", index=False)

    # 3. Расчет кастомного индекса
    df_calculated_index = calculate_custom_ruonia_index(
        start_date, end_date, df_ruonia)
    if not df_calculated_index.empty:
        df_calculated_index.to_excel(
            OUTPUT_DIR / "ruonia_index_calculated.xlsx")

    # 4. Сравнение индексов по новой логике (прямой merge по DatetimeIndex)
    df_comparison = compare_indices(df_official_index, df_calculated_index)
    if not df_comparison.empty:
        df_comparison.to_excel(
            OUTPUT_DIR / "ruonia_index_comparison.xlsx", index=False)
        logger.info(
            "Файл сверки индексов 'ruonia_index_comparison.xlsx' успешно создан.")

        # Вывод максимального отклонения для контроля качества расчета
        max_diff = df_comparison["index_difference"].max()
        logger.info(
            f"Максимальное расхождение с данными ЦБ РФ: {max_diff:.8f}")

    logger.info("Пайплайн успешно завершен.")


if __name__ == "__main__":
    main()
