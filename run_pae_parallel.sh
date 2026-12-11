#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ARTIFACT_ROOT="${ARTIFACT_ROOT:-$SCRIPT_DIR/artifacts}"

SCENARIO_A="$SCRIPT_DIR/taurus-pae-a.yml"
SCENARIO_B="$SCRIPT_DIR/taurus-pae-b.yml"

TEST_A="test_sessao_pae_a"
TEST_B="test_sessao_pae_b"

NODEID_A="tests/functional/parallel/test_sessao_pae_a.py::test_sessao_pae_a"
NODEID_B="tests/functional/parallel/test_sessao_pae_b.py::test_sessao_pae_b"

log() {
    printf '\n[PAE-PARALLEL] %s\n' "$1"
}

fail() {
    printf '\n[ERRO] %s\n' "$1" >&2
}

BZT_BIN="${BZT_BIN:-$(command -v bzt || true)}"

[[ -n "$BZT_BIN" && -x "$BZT_BIN" ]] || {
    fail "Taurus CLI (bzt) não encontrado. Ajuste PATH ou BZT_BIN."
    exit 1
}

for cmd in curl jq python3 mktemp timeout; do
    command -v "$cmd" >/dev/null 2>&1 || {
        fail "Dependência obrigatória ausente: $cmd"
        exit 1
    }
done

# Limite individual para cada processo Taurus.
TAURUS_TIMEOUT="${TAURUS_TIMEOUT:-900}"

if [[ ! "$TAURUS_TIMEOUT" =~ ^[1-9][0-9]*$ ]]; then
    fail "TAURUS_TIMEOUT deve ser um inteiro positivo em segundos."
    exit 1
fi

for file in "$SCENARIO_A" "$SCENARIO_B"; do
    [[ -f "$file" ]] || {
        fail "Manifesto ausente: $file"
        exit 1
    }
done

cd "$SCRIPT_DIR"

# O runner Taurus precisa localizar pages/ e tests/.
PYTHONPATH_VALUE="$SCRIPT_DIR"

if [[ -n "${BZT_PYTHONPATH:-}" ]]; then
    PYTHONPATH_VALUE="$PYTHONPATH_VALUE:$BZT_PYTHONPATH"
fi

if [[ -n "${PYTHONPATH:-}" ]]; then
    PYTHONPATH_VALUE="$PYTHONPATH_VALUE:$PYTHONPATH"
fi

export PYTHONPATH="$PYTHONPATH_VALUE"

grid_status() {
    curl --silent --show-error --fail \
        --connect-timeout 3 \
        --max-time 8 \
        http://127.0.0.1:4444/status
}

log "Validando Selenium Grid."

GRID_BEFORE="$(grid_status)" || {
    fail "Grid indisponível em http://127.0.0.1:4444/status."
    exit 1
}

if ! printf '%s' "$GRID_BEFORE" | jq -e '
    (.value.ready == true)
    and ([.value.nodes[]? | select(.availability == "UP")] | length >= 2)
    and ([.value.nodes[]? | select(.availability == "UP") | .slots[]? | select(.session == null)] | length >= 2)
' >/dev/null; then
    fail "Grid precisa estar pronto, com dois Nodes UP e dois slots livres."
    printf '%s\n' "$GRID_BEFORE" | jq -C . >&2 || true
    exit 1
fi

mkdir -p "$ARTIFACT_ROOT"

RUN_DIR="$(mktemp -d "$ARTIFACT_ROOT/pae-parallel-XXXXXXXX")"

DIR_A="$RUN_DIR/a"
DIR_B="$RUN_DIR/b"

mkdir -p "$DIR_A/taurus" "$DIR_B/taurus"

log "Artefatos: $RUN_DIR"
log "Iniciando dois processos Taurus independentes."

run_taurus() {
    local scenario="$1"
    local artifact_dir="$2"
    local log_file="$3"
    local result_file="$4"
    local worker="$5"

    exec timeout \
        --signal=TERM \
        --kill-after=15s \
        "${TAURUS_TIMEOUT}s" \
        env \
        PAE_RESULT_JSON="$result_file" \
        PAE_RESULT_WORKER="$worker" \
        "$BZT_BIN" \
        -o "settings.artifacts-dir=$artifact_dir" \
        "$scenario" \
        >"$log_file" 2>&1
}

PID_A=""
PID_B=""

terminate_taurus() {
    local pid

    # GNU timeout encaminha sinais recebidos ao comando supervisionado.
    # Sinalizamos os wrappers timeout e aguardamos seu encerramento.
    for pid in "$PID_A" "$PID_B"; do
        if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
            kill -TERM "$pid" 2>/dev/null || true
        fi
    done

    # Aguarda os wrappers timeout concluírem o encerramento.
    for pid in "$PID_A" "$PID_B"; do
        if [[ -n "$pid" ]]; then
            wait "$pid" 2>/dev/null || true
        fi
    done
}

handle_signal() {
    local signal="$1"
    local exit_code="$2"

    trap - INT TERM
    fail "Sinal $signal recebido. Encerrando os processos Taurus A/B."
    terminate_taurus
    log "Artefatos preservados em: $RUN_DIR"
    exit "$exit_code"
}

trap 'handle_signal INT 130' INT
trap 'handle_signal TERM 143' TERM

run_taurus \
    "$SCENARIO_A" \
    "$DIR_A/taurus" \
    "$DIR_A/taurus-console.log" \
    "$DIR_A/pae-result.json" \
    "A" &

PID_A=$!

run_taurus \
    "$SCENARIO_B" \
    "$DIR_B/taurus" \
    "$DIR_B/taurus-console.log" \
    "$DIR_B/pae-result.json" \
    "B" &

PID_B=$!

log "Processos iniciados: A=$PID_A; B=$PID_B."

STATUS_A=0
STATUS_B=0

if wait "$PID_A"; then
    STATUS_A=0
else
    STATUS_A=$?
fi

case "$STATUS_A" in
    0)
        log "Taurus A terminou com código 0."
        ;;
    124)
        fail "Taurus A excedeu o limite de ${TAURUS_TIMEOUT}s."
        ;;
    137)
        fail "Taurus A terminou com código 137 (possível encerramento forçado)."
        ;;
    *)
        fail "Taurus A terminou com código $STATUS_A."
        ;;
esac

if wait "$PID_B"; then
    STATUS_B=0
else
    STATUS_B=$?
fi

case "$STATUS_B" in
    0)
        log "Taurus B terminou com código 0."
        ;;
    124)
        fail "Taurus B excedeu o limite de ${TAURUS_TIMEOUT}s."
        ;;
    137)
        fail "Taurus B terminou com código 137 (possível encerramento forçado)."
        ;;
    *)
        fail "Taurus B terminou com código $STATUS_B."
        ;;
esac

trap - INT TERM

validate_report() {
    local artifact_dir="$1"
    local expected_test="$2"

    python3 - "$artifact_dir" "$expected_test" <<'PY'
import json
import math
import pathlib
import sys

artifact_dir = pathlib.Path(sys.argv[1])
expected_test = sys.argv[2]
reports = sorted(artifact_dir.rglob("*.ldjson"))


def reject(message):
    print(f"[LDJSON ERRO] {message}", file=sys.stderr)
    raise SystemExit(1)


if len(reports) != 1:
    reject(
        f"Esperado um LDJSON; encontrados: {len(reports)}"
    )

samples = []

try:
    with reports[0].open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                reject(f"Linha {line_number} vazia.")

            sample = json.loads(line)

            if not isinstance(sample, dict):
                reject(
                    f"Linha {line_number}: amostra não é objeto JSON."
                )

            samples.append(sample)

except (OSError, UnicodeError, json.JSONDecodeError) as exc:
    reject(f"Relatório inválido: {exc}")

if len(samples) != 1:
    reject(
        f"Esperada uma amostra; encontradas: {len(samples)}"
    )

sample = samples[0]

if sample.get("status") != "PASSED":
    reject(f"Status da amostra: {sample.get('status')!r}")

if sample.get("test_case") != expected_test:
    reject(
        f"Caso inesperado: {sample.get('test_case')!r}; "
        f"esperado {expected_test!r}"
    )

duration = sample.get("duration")

if (
    type(duration) not in (int, float)
    or not math.isfinite(duration)
    or duration < 0
):
    reject("Duração ausente ou inválida.")

print(
    f"[PASS] {expected_test}: PASSED; "
    f"duração Taurus: {duration:.3f}s"
)
print(f"[LDJSON] {reports[0]}")
PY
}

validate_pae_result() {
    local result_file="$1"
    local expected_worker="$2"
    local expected_nodeid="$3"

    python3 - "$result_file" "$expected_worker" "$expected_nodeid" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
expected_worker = sys.argv[2]
expected_nodeid = sys.argv[3]


def reject(message):
    print(f"[PAE_RESULT ERRO] {message}", file=sys.stderr)
    raise SystemExit(1)


if not path.is_file():
    reject(f"Relatório independente ausente: {path}")

try:
    payload = json.loads(path.read_text(encoding="utf-8"))
except (OSError, UnicodeError, json.JSONDecodeError) as exc:
    reject(f"JSON inválido ou ilegível: {exc}")

if not isinstance(payload, dict):
    reject("Raiz do relatório não é um objeto JSON.")

if type(payload.get("schema_version")) is not int:
    reject("schema_version ausente ou inválido.")

if payload["schema_version"] != 1:
    reject("Versão de schema incompatível.")

if payload.get("worker") != expected_worker:
    reject(
        f"Worker incorreto: {payload.get('worker')!r}; "
        f"esperado {expected_worker!r}"
    )

pytest_exit_status = payload.get("pytest_exit_status")

if type(pytest_exit_status) is not int:
    reject("pytest_exit_status ausente ou inválido.")

if pytest_exit_status != 0:
    reject(
        f"Pytest terminou com código {pytest_exit_status}."
    )

tests_collected = payload.get("tests_collected")

if type(tests_collected) is not int:
    reject("tests_collected ausente ou não inteiro.")

if tests_collected != 1:
    reject(
        f"Esperado exatamente um teste coletado; "
        f"encontrado {tests_collected!r}."
    )

collected_nodeids = payload.get("collected_nodeids")

if not isinstance(collected_nodeids, list):
    reject("collected_nodeids ausente ou inválido.")

if collected_nodeids != [expected_nodeid]:
    reject(
        f"Coleção inesperada: {collected_nodeids!r}; "
        f"esperado {[expected_nodeid]!r}"
    )

collection_errors = payload.get("collection_errors")

if not isinstance(collection_errors, list):
    reject("collection_errors ausente ou inválido.")

if collection_errors:
    reject(f"Existem erros de coleta: {collection_errors!r}")

tests = payload.get("tests")

if not isinstance(tests, list) or len(tests) != 1:
    reject("Esperado exatamente um resultado de teste.")

test = tests[0]

if not isinstance(test, dict):
    reject("Resultado do teste não é um objeto JSON.")

nodeid = test.get("nodeid")

if nodeid != expected_nodeid:
    reject(
        f"Nodeid inesperado: {nodeid!r}; "
        f"esperado {expected_nodeid!r}"
    )

if test.get("status") != "PASSED":
    reject(
        f"Resultado funcional: {test.get('status')!r}"
    )

phases = test.get("phases")

if not isinstance(phases, dict):
    reject("Mapa de fases ausente ou inválido.")

for phase in ("setup", "call", "teardown"):
    result = phases.get(phase)

    if not isinstance(result, dict):
        reject(f"Fase {phase!r} ausente ou inválida.")

    if result.get("outcome") != "passed":
        reject(
            f"Fase {phase!r} não aprovada: "
            f"{result.get('outcome')!r}; "
            f"erro={result.get('error')!r}"
        )

worker_ids = payload.get("worker_ids")

if (
    not isinstance(worker_ids, list)
    or len(worker_ids) != 1
    or not isinstance(worker_ids[0], str)
    or not worker_ids[0].strip()
):
    reject(
        f"Identificação de worker inválida: {worker_ids!r}"
    )

if len(set(worker_ids)) != len(worker_ids):
    reject("worker_ids contém identificadores duplicados.")

print(
    f"[PASS] Worker {expected_worker}: "
    f"{expected_nodeid}; setup/call/teardown aprovados."
)
print(f"[PAE_RESULT] {path}")
PY
}

VALIDATION_STATUS=0

log "Validando relatório Taurus A."
validate_report "$DIR_A/taurus" "$TEST_A" || VALIDATION_STATUS=1

log "Validando relatório Taurus B."
validate_report "$DIR_B/taurus" "$TEST_B" || VALIDATION_STATUS=1

log "Validando resultado independente A."
validate_pae_result \
    "$DIR_A/pae-result.json" \
    "A" \
    "$NODEID_A" || VALIDATION_STATUS=1

log "Validando resultado independente B."
validate_pae_result \
    "$DIR_B/pae-result.json" \
    "B" \
    "$NODEID_B" || VALIDATION_STATUS=1

log "Verificando sessões remanescentes no Grid."

GRID_TIMEOUT=20
GRID_INTERVAL=2
GRID_START=$SECONDS
ACTIVE_SESSIONS="-1"

while true; do
    GRID_AFTER="$(grid_status)" || {
        fail "Não foi possível consultar o Grid durante a validação final."
        VALIDATION_STATUS=1
        break
    }

    ACTIVE_SESSIONS="$(printf '%s' "$GRID_AFTER" | jq -er '
        if .value.ready != true then
            error("Grid não está ready")
        elif (.value.nodes | type) != "array" then
            error("lista de Nodes inválida")
        elif ([.value.nodes[] | select(.availability == "UP")] | length) < 2 then
            error("menos de dois Nodes UP")
        elif (all(.value.nodes[]; (.slots | type) == "array") | not) then
            error("lista de slots inválida")
        else
            [.value.nodes[].slots[]?.session | select(. != null)] | length
        end
    ')" || {
        fail "Grid inválido, não ready, Nodes insuficientes ou falha ao contar sessões."
        ACTIVE_SESSIONS="-1"
        VALIDATION_STATUS=1
        break
    }

    if [[ "$ACTIVE_SESSIONS" == "0" ]]; then
        log "Grid ready, pelo menos dois Nodes UP e nenhuma sessão ativa remanescente."
        break
    fi

    ELAPSED=$((SECONDS - GRID_START))

    if [[ "$ELAPSED" -ge "$GRID_TIMEOUT" ]]; then
        fail "Grid ainda apresenta $ACTIVE_SESSIONS sessão(ões) ativa(s) após ${GRID_TIMEOUT}s."
        VALIDATION_STATUS=1
        break
    fi

    log "Grid apresenta $ACTIVE_SESSIONS sessão(ões) ativa(s). Aguardando ${GRID_INTERVAL}s (elapsed=${ELAPSED}s/${GRID_TIMEOUT}s)."
    sleep "$GRID_INTERVAL"
done

log "Log A: $DIR_A/taurus-console.log"
log "Log B: $DIR_B/taurus-console.log"
log "Artefatos preservados em: $RUN_DIR"

if [[ "$STATUS_A" -ne 0 || "$STATUS_B" -ne 0 || "$VALIDATION_STATUS" -ne 0 ]]; then
    fail "Execução paralela PAE REPROVADA. Consulte os artefatos preservados."
    exit 1
fi

log "Execução paralela PAE APROVADA pelos critérios automatizados."
