import re
import pdfplumber
import pandas as pd


def parse_messy_date(date_str):
    if pd.isnull(date_str) or date_str == "":
        return pd.NaT

    formats_to_try = ["%Y-%m-%d", "%m/%d/%Y", "%b %d %Y"]

    for fmt in formats_to_try:
        try:
            return pd.to_datetime(date_str, format=fmt)
        except (ValueError, TypeError):
            continue

    return pd.NaT


def parse_amount(amount_str):
    if pd.isnull(amount_str) or amount_str == "":
        return None, None

    amount_str = str(amount_str).strip()

    currency = "INR"
    if amount_str.startswith("$"):
        currency = "USD"
    elif amount_str.startswith("₹"):
        currency = "INR"

    is_negative = amount_str.startswith("-") or amount_str.startswith("(")
    cleaned = re.sub(r"[^\d.]", "", amount_str)

    try:
        value = float(cleaned)
        if is_negative:
            value = -value
    except ValueError:
        value = None

    return value, currency


def parse_statement_pdf(file_path_or_buffer):
    """
    Extracts and cleans transactions from a bank statement PDF.
    Accepts either a file path (str) or an in-memory file object,
    since FastAPI hands us uploaded files as in-memory buffers, not disk paths.
    """
    all_rows = []
    with pdfplumber.open(file_path_or_buffer) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                all_rows.extend(table)

    if len(all_rows) < 2:
        return pd.DataFrame()  # no table found

    header = all_rows[0]
    data_rows = all_rows[1:]
    df = pd.DataFrame(data_rows, columns=header)

    df["date"] = df["Date"].apply(parse_messy_date)
    df[["amount", "currency"]] = df["Amount"].apply(lambda x: pd.Series(parse_amount(x)))
    df["description_missing"] = df["Description"].apply(lambda x: x.strip() == "")
    df["description"] = df["Description"]
    df["type"] = df["Type"]

    return df[["date", "description", "description_missing", "amount", "currency", "type"]]