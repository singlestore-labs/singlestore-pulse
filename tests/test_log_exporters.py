import json
import logging

import pytest
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import SimpleLogRecordProcessor

from pulse_otel.main import FileLogExporter, JSONLFileLogExporter


@pytest.fixture
def emit_log():
    handlers = []

    def emit(exporter, message):
        provider = LoggerProvider()
        provider.add_log_record_processor(SimpleLogRecordProcessor(exporter))
        handler = LoggingHandler(logger_provider=provider)
        logger = logging.getLogger("test_log_exporters")
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        handlers.append((logger, handler))
        logger.warning(message)
        provider.force_flush()

    yield emit
    for logger, handler in handlers:
        logger.removeHandler(handler)


def test_file_log_exporter_writes_the_record(tmp_path, emit_log):
    path = tmp_path / "pulse_logs.txt"
    emit_log(FileLogExporter(str(path)), "hello file")

    line = path.read_text().strip()
    assert "Message: hello file" in line
    assert "Severity: WARN" in line
    assert "Span ID : 0000000000000000" in line


def test_jsonl_file_log_exporter_writes_the_record(tmp_path, emit_log):
    path = tmp_path / "live.jsonl"
    exporter = JSONLFileLogExporter(str(path))
    emit_log(exporter, "hello jsonl")
    exporter.shutdown()

    record = json.loads(path.read_text().strip())
    assert record["body"] == "hello jsonl"
