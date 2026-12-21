from typing import Type
from pydantic import BaseModel

from hexanna.adapters.engine.duckdb_adapter import DuckDBAdapter
from hexanna.harness.dispatcher import ToolDispatcher
from hexanna.harness.error_diagnostics import (
    classify_error_message,
    classify_tool_result,
    diagnose_error,
)
from hexanna.tools.base import BaseTool
from hexanna.tools.schema_inspector import SchemaInspectorTool
from hexanna.tools.out_of_core_sql import OutOfCoreSQLTool


def test_classify_real_engine_error_messages():
    assert classify_error_message('Parser Error: syntax error at or near "SELEC"') == "syntax"
    assert classify_error_message('Binder Error: Referenced column "missing" not found') == "schema"
    assert classify_error_message("Conversion Error: Could not convert string 'paid' to INT32") == "type"
    assert classify_error_message("Catalog Error: Table with name missing does not exist") == "schema"
    assert classify_error_message("empty_result: query produced 0 rows") == "empty_result"
    assert classify_error_message("Out of Memory Error: memory limit exceeded") == "resource"
    assert classify_error_message("unexpected internal failure") == "unknown"


def test_diagnose_error_returns_hint_for_every_class():
    for message in (
        "Parser Error: syntax error",
        "Binder Error: missing column",
        "Conversion Error: could not convert",
        "empty_result",
        "out of memory",
        "unknown failure",
    ):
        payload = diagnose_error(message)
        assert payload["error_class"] in {
            "syntax",
            "schema",
            "type",
            "empty_result",
            "resource",
            "unknown",
        }
        assert payload["recovery_hint"]


def test_dispatcher_annotates_raised_exception(sample_parquet):
    engine = DuckDBAdapter(memory_limit="256MB")
    try:
        dispatcher = ToolDispatcher([SchemaInspectorTool(engine), OutOfCoreSQLTool(engine)])
        result = dispatcher.dispatch(
            "execute_out_of_core_sql",
            {
                "query": "SELEC * FROM '" + sample_parquet + "'",
                "output_path": str(sample_parquet) + ".out.parquet",
            },
        )
        assert "error" in result
        assert result["error_class"] == "syntax"
        assert "syntax" in result["recovery_hint"].lower()
        assert classify_tool_result(result) == "syntax"
    finally:
        engine.close()


class ErrorDictTool(BaseTool):
    name = "error_dict_tool"
    description = "Returns structured error dictionaries."
    args_schema: Type[BaseModel] = BaseModel

    def execute(self, **kwargs):
        return {"error": "empty_result: query produced 0 rows"}


def test_dispatcher_annotates_returned_error_dict():
    dispatcher = ToolDispatcher([ErrorDictTool()])
    result = dispatcher.dispatch("error_dict_tool", {})
    assert result["error_class"] == "empty_result"
    assert "predicate" in result["recovery_hint"].lower()
