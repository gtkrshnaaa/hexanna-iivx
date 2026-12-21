import os

SUPPORTED_FORMATS = (".parquet", ".pq", ".csv", ".tsv", ".json", ".ndjson")


def _escape_sql_literal(value: str) -> str:
    return value.replace("'", "''")


def quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def dataset_expression(file_path: str) -> str:
    extension = os.path.splitext(file_path)[1].lower()
    if extension not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported dataset format '{extension or 'none'}' for path: {file_path}")
    literal = _escape_sql_literal(file_path)
    if extension in (".parquet", ".pq"):
        return f"read_parquet('{literal}')"
    if extension == ".csv":
        return f"read_csv_auto('{literal}', header=true)"
    if extension == ".tsv":
        return f"read_csv_auto('{literal}', header=true, delim='\\t')"
    return f"read_json_auto('{literal}')"


def file_format_label(file_path: str) -> str:
    return os.path.splitext(file_path)[1].lower().lstrip(".")
