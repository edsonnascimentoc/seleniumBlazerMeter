import os
import sys
import time
import json
import tempfile

from datetime import datetime

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

GRID_URL = os.getenv("SELENIUM_GRID_URL", "http://127.0.0.1:4444")
LOGIN_URL = os.getenv(
    "PAE_LOGIN_URL", "https://d-loginunico.praiagrande.sp.gov.br/"
)

# Relatório independente consumido pelo orquestrador A/B.
# Sem PAE_RESULT_JSON, o comportamento normal do pytest não é alterado.
_PAE_XDIST_ENABLED = False
_PAE_XDIST_COLLECTIONS = {}
_PAE_SERIAL_NODEIDS = []

_PAE_RESULT_PATH = os.getenv("PAE_RESULT_JSON")
_PAE_RESULT_WORKER = os.getenv("PAE_RESULT_WORKER", "UNKNOWN")

_PAE_IS_XDIST_WORKER = False
_PAE_REPORTS = {}
_PAE_COLLECTION_ERRORS = []
_PAE_WORKERS = set()


def pytest_configure(config):
    """Identifica controlador, workers e execução com xdist."""
    global _PAE_IS_XDIST_WORKER
    global _PAE_XDIST_ENABLED

    _PAE_IS_XDIST_WORKER = hasattr(config, "workerinput")
    _PAE_XDIST_ENABLED = bool(
        config.getoption("numprocesses", default=None)
    )

def pytest_xdist_node_collection_finished(node, ids):
    """Registra a coleção concluída por cada worker no controlador."""
    if _PAE_IS_XDIST_WORKER:
        return

    worker_id = getattr(
        getattr(node, "gateway", None),
        "id",
        None,
    )

    if not isinstance(worker_id, str) or not worker_id.strip():
        _PAE_COLLECTION_ERRORS.append({
            "nodeid": "xdist",
            "error": "Worker sem identificador gateway.id válido.",
        })
        return

    _PAE_XDIST_COLLECTIONS[worker_id] = list(ids)


def pytest_collection_finish(session):
    """Registra nodeids na execução serial, sem xdist."""
    if _PAE_IS_XDIST_WORKER or _PAE_XDIST_ENABLED:
        return

    _PAE_SERIAL_NODEIDS[:] = [
        item.nodeid for item in session.items
    ]

def _pae_report_error(report):
    """Converte a representação de erro em texto limitado e serializável."""
    longrepr = getattr(report, "longrepr", None)

    if longrepr is None:
        return None

    try:
        message = str(longrepr)
    except Exception:
        message = "Não foi possível serializar o erro do pytest."

    return message[:4000]


def pytest_runtest_logreport(report):
    """
    Registra setup, call e teardown no controlador.

    Os relatórios recebidos do xdist são agregados no processo principal.
    Os workers não gravam o arquivo individualmente.
    """
    if _PAE_IS_XDIST_WORKER:
        return

    nodeid = getattr(report, "nodeid", None)
    phase = getattr(report, "when", None)

    if not isinstance(nodeid, str) or phase not in (
        "setup", "call", "teardown"
    ):
        return

    worker_id = getattr(report, "worker_id", "local")
    _PAE_WORKERS.add(str(worker_id))

    entry = _PAE_REPORTS.setdefault(
        nodeid,
        {
            "nodeid": nodeid,
            "phases": {},
        },
    )

    entry["phases"][phase] = {
        "outcome": str(getattr(report, "outcome", "unknown")),
        "duration": float(getattr(report, "duration", 0.0)),
        "error": (
            _pae_report_error(report)
            if getattr(report, "failed", False)
            else None
        ),
    }


def pytest_collectreport(report):
    """Registra erros de coleta, inclusive quando nenhum teste é executado."""
    if _PAE_IS_XDIST_WORKER:
        return

    if getattr(report, "failed", False):
        _PAE_COLLECTION_ERRORS.append(
            {
                "nodeid": str(getattr(report, "nodeid", "unknown")),
                "error": _pae_report_error(report),
            }
        )


def _pae_final_status(phases):
    """Calcula o resultado funcional considerando as três fases."""
    required = ("setup", "call", "teardown")

    for phase in ("setup", "teardown"):
        result = phases.get(phase, {})
        if result.get("outcome") == "failed":
            return "BROKEN"

    if phases.get("call", {}).get("outcome") == "failed":
        return "FAILED"

    if any(
        phases.get(phase, {}).get("outcome") == "skipped"
        for phase in required
    ):
        return "SKIPPED"

    if not all(
        phases.get(phase, {}).get("outcome") == "passed"
        for phase in required
    ):
        return "INCOMPLETE"

    return "PASSED"


def _pae_write_result(payload):
    """Grava JSON atomicamente para impedir leitura de arquivo parcial."""
    destination = os.path.abspath(_PAE_RESULT_PATH)
    directory = os.path.dirname(destination)

    fd, temporary_path = tempfile.mkstemp(
        prefix=".pae-result-",
        suffix=".tmp",
        dir=directory,
        text=True,
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(
                payload,
                stream,
                ensure_ascii=False,
                indent=2,
            )
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())

        os.replace(temporary_path, destination)

    except Exception:
        try:
            os.unlink(temporary_path)
        except OSError:
            pass
        raise


def pytest_sessionfinish(session, exitstatus):
    """
    Produz o resultado independente no controlador.

    A ausência do arquivo, por falha do processo ou da gravação,
    será tratada como reprovação pelo orquestrador.
    """
    if _PAE_IS_XDIST_WORKER or not _PAE_RESULT_PATH:
        return

    tests = []

    for nodeid, entry in sorted(_PAE_REPORTS.items()):
        phases = entry["phases"]
        tests.append(
            {
                "nodeid": nodeid,
                "status": _pae_final_status(phases),
                "phases": phases,
            }
        )

    collection_errors = list(_PAE_COLLECTION_ERRORS)

    if _PAE_XDIST_ENABLED:
        if not _PAE_XDIST_COLLECTIONS:
            collection_errors.append({
                "nodeid": "xdist",
                "error": "Nenhuma coleção recebida dos workers.",
            })
            collected_nodeids = []
        else:
            collections = list(_PAE_XDIST_COLLECTIONS.values())
            collected_nodeids = collections[0]

            if any(ids != collected_nodeids for ids in collections[1:]):
                collection_errors.append({
                    "nodeid": "xdist",
                    "error": "Workers apresentaram coleções divergentes.",
                })
    else:
        collected_nodeids = list(_PAE_SERIAL_NODEIDS)

    if len(collected_nodeids) != len(set(collected_nodeids)):
        collection_errors.append({
            "nodeid": "pytest",
            "error": "A coleção contém nodeids duplicados.",
        })

    payload = {
        "schema_version": 1,
        "worker": _PAE_RESULT_WORKER,
        "pytest_exit_status": int(exitstatus),
        "tests_collected": len(collected_nodeids),
        "collected_nodeids": collected_nodeids,
        "tests": tests,
        "collection_errors": collection_errors,
        "worker_ids": sorted(
            set(_PAE_WORKERS) | set(_PAE_XDIST_COLLECTIONS)
        ),
    }

    try:
        _pae_write_result(payload)
        print(
            f"[PAE_RESULT] Relatório independente gravado: "
            f"{_PAE_RESULT_PATH}",
            file=sys.stderr,
            flush=True,
        )
    except Exception as exc:
        print(
            f"[PAE_RESULT_ERROR] Falha ao gravar relatório: {exc!r}",
            file=sys.stderr,
            flush=True,
        )


def registrar_teardown(mensagem):
    """Registra eventos de encerramento no stderr e em arquivo local."""
    timestamp = datetime.now().astimezone().isoformat(
        timespec="milliseconds"
    )
    linha = f"{timestamp} {mensagem}"

    print(linha, file=sys.stderr, flush=True)

    log_path = f"/tmp/pae-webdriver-teardown-{os.getpid()}.log"

    try:
        with open(log_path, "a", encoding="utf-8") as log:
            log.write(linha + "\n")
            log.flush()
    except OSError as exc:
        print(
            f"[PAE_TEARDOWN_LOG_ERROR] {exc!r}",
            file=sys.stderr,
            flush=True,
        )


@pytest.fixture
def pae_driver():
    options = Options()
    options.page_load_strategy = "none"

    driver = webdriver.Remote(
        command_executor=GRID_URL,
        options=options,
    )

    try:
        registrar_teardown(
            f"event=session_created session_id={driver.session_id}"
        )

        driver.set_window_size(1440, 1000)
        driver.get(LOGIN_URL)

        yield driver

    finally:
        session_id = getattr(driver, "session_id", None)
        inicio = time.monotonic()

        registrar_teardown(
            f"event=quit_start session_id={session_id}"
        )

        try:
            driver.quit()

        except Exception as exc:
            duracao = time.monotonic() - inicio

            registrar_teardown(
                "event=quit_finish "
                f"result=ERROR "
                f"session_id={session_id} "
                f"duration_seconds={duracao:.3f} "
                f"exception_type={type(exc).__name__} "
                f"exception={exc!r}"
            )

            raise

        else:
            duracao = time.monotonic() - inicio

            registrar_teardown(
                "event=quit_finish "
                f"result=SUCCESS "
                f"session_id={session_id} "
                f"duration_seconds={duracao:.3f}"
            )


@pytest.fixture
def timeout_autenticacao():
    return int(os.getenv("PAE_AUTH_TIMEOUT", "300"))

def pytest_sessionstart(session):
    if _PAE_IS_XDIST_WORKER:
        return

    _PAE_REPORTS.clear()
    _PAE_COLLECTION_ERRORS.clear()
    _PAE_WORKERS.clear()
    _PAE_XDIST_COLLECTIONS.clear()
    _PAE_SERIAL_NODEIDS.clear()
