# ============================================================
# test_unit_tracing.py
#
# Unit tests für selma/tracing.py — ohne Phoenix-Server.
#
# Run via: bash tests/scripts/run_tests.sh
# ============================================================

import importlib
import logging

from selma import tracing


def test_add_span_infos_without_active_span_is_noop():
    # Außerhalb eines aktiven Spans darf nichts werfen
    tracing.add_span_infos(a=1, b="x")


def test_trace_and_log_outside_span_is_noop(caplog):
    logger = logging.getLogger("tracing.test")
    with caplog.at_level(logging.DEBUG, logger="tracing.test"):
        tracing.trace_and_log(logger, "hallo payload")
    # trace_and_log loggt auf DEBUG-Level
    assert any("hallo payload" in r.message for r in caplog.records)


def test_setup_registers_providers(monkeypatch):
    """setup() ohne Endpoint: initialisiert LoggerProvider + otel_handler."""
    handler_before = tracing.get_otel_handler()
    try:
        tracing.setup(project_name="selma-tests", logging_in_terminal=True, endpoint=None)

        from opentelemetry._logs import get_logger_provider

        assert get_logger_provider() is not None
        current = tracing.get_otel_handler()
        assert current is not None

        # Root-Logger hat den otel-handler bekommen
        assert any(h is current for h in logging.getLogger().handlers)

        # und es funktioniert ohne active span:
        tracing.add_span_infos(k="v", n=7)
        logger = logging.getLogger("tracing.setup.test")
        tracing.trace_and_log(logger, "nach setup")
    finally:
        # Aufräumen: globalen Zustand zurücksetzen
        current = tracing.get_otel_handler()
        if current is not None:
            root = logging.getLogger()
            if any(h is current for h in root.handlers):
                root.removeHandler(current)
        # handler_before war vor dem Test — einfach zurücksetzen
        tracing.set_otel_handler(handler_before)


def test_import_logging_handler_falls_back_to_null(tmp_path, monkeypatch):
    """SDK >=1.46 exportiert LoggingHandler nicht mehr → Null-Fallback."""
    import sys

    # Beide Kandidaten-Pfade blockieren
    monkeypatch.setitem(sys.modules, "opentelemetry.sdk._logs", None)
    monkeypatch.setitem(sys.modules, "opentelemetry.sdk.logs", None)
    importlib.invalidate_caches()

    handler_cls = tracing._import_logging_handler()
    assert handler_cls is not None
    inst = handler_cls(logger_provider=object())
    assert isinstance(inst, logging.Handler)
    # emit ist ein No-op, wirft nicht
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "msg", (), None)
    inst.emit(record)
