#!/usr/bin/env python3
"""Collect L14 B1--B6 on an isolated Mac stand; Python 3.9 stdlib only.

No healer, labels, proposals, GitHub writes, native installs or original-stand edits.
After any durable evaluator intent, a repeat invocation only exports existing evidence.
"""

import argparse
from datetime import datetime, timezone
import difflib
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
import zipfile

REPO = "Leed131/paypilot-dz12"
SOURCE_COMMIT = "afc37c5949324246354691571a767b318482d4d6"
FORECAST_COMMIT = "a883de7f8f243b610e133ca7746762b618065f9b"
STAND_REPO = "sergeytkachenko/paypilot-stand-shared"
STAND_COMMIT = "74f1995ca8e8e64e4526e374535c2c4e71a2bde1"
L11_REPO = "Leed131/paypilot-dz10"
L11_COMMIT = "f5ef08fa215d369603116328000729d10cebba82"
ORIGINAL = "l08-stand-stand-1"
MODEL = "anthropic/claude-haiku-5.5"
B1_PATH = "reports/ci-evidence/d19-46688704640/report.json"
B1_SHA = "c9b08170e18566df9471e3d58ca1df80f022c83d845cf8c1d67680b41807423e"
VERSION_FIELDS = ("prompt_version", "set_hash", "profile", "judge_model", "rubric_version", "elapsed")
SCENARIOS = (
    {"id": "B2", "sets": "l03,l12", "cases": "DIS-007,JNT-026", "defects": "D26"},
    {"id": "B3", "sets": "l03", "cases": "FX-002", "defects": "D20"},
    {"id": "B4", "sets": "l03", "cases": "LIM-003", "defects": "D22"},
    {"id": "B5", "sets": "l04", "cases": "RET-107", "defects": ""},
    {"id": "B6", "sets": "l03", "cases": "DIS-006", "defects": ""},
)
SCHEMA = "l14-red-build-collection-v1"
SECRETS = []


class SafeError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise SafeError(message)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def redact(text):
    for value in SECRETS:
        if value:
            text = text.replace(value, "[REDACTED]")
    return text


def safe_bytes(data):
    require(not any(value.encode() in data for value in SECRETS if value),
            "Дані містять приватний ключ; їх не записано до доказів.")
    require(b"sk-or-v1-" not in data, "Неочікуваний credential-подібний рядок; експорт зупинено.")
    return data


def save(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = safe_bytes((json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode())
    temp = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    fd = os.open(str(temp), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(path)
    fd = os.open(str(path.parent), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def load(path):
    require(path.is_file() and not path.is_symlink(), "Файл checkpoint відсутній або небезпечний; нових запусків немає.")
    try:
        out = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError):
        raise SafeError("Checkpoint пошкоджений; повторний запуск evaluator заборонено.") from None
    require(isinstance(out, dict), "Неправильний checkpoint; нових запусків немає.")
    return out


def child_environment():
    allowed = {"HOME", "PATH", "LANG", "LC_ALL", "LC_CTYPE", "TERM", "TMPDIR", "USER", "LOGNAME", "SHELL"}
    env = {k: v for k, v in os.environ.items() if k in allowed}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1")
    return env


def private(args, env, allowed=(0,), timeout=90):
    try:
        p = subprocess.run([str(x) for x in args], env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        raise SafeError("Службова команда не завершилась; приватний вивід не збережено.") from None
    require(p.returncode in allowed, "Службова команда не виконалась (exit %s); приватний вивід не збережено." % p.returncode)
    return p.stdout


def run(args, cwd, env, log, allowed=(0,), timeout=900):
    """Drain redacted output; terminate this invocation's process group on interruption."""
    p = subprocess.Popen([str(x) for x in args], cwd=str(cwd), env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    errors = []
    def drain():
        try:
            with Path(log).open("w", encoding="utf-8") as handle:
                for line in iter(p.stdout.readline, b""):
                    handle.write(redact(line.decode("utf-8", errors="replace")))
                    handle.flush()
        except BaseException:
            errors.append("log_capture_failed")
    worker = threading.Thread(target=drain, daemon=True)
    worker.start()
    start = beat = time.monotonic()
    try:
        while p.poll() is None:
            time.sleep(0.25)
            require(time.monotonic() - start < timeout, "Команда перевищила час; повторних платних викликів немає.")
            if time.monotonic() - beat > 25:
                print("Виконується %s (%d с)…" % (Path(log).stem, time.monotonic() - start), flush=True)
                beat = time.monotonic()
    except BaseException:
        try:
            os.killpg(p.pid, signal.SIGTERM)
            p.wait(timeout=8)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
        raise
    finally:
        worker.join(timeout=10)
        p.stdout.close()
    require(not errors and not worker.is_alive(), "Не вдалося безпечно зберегти журнал; нових спроб немає.")
    require(p.returncode in allowed, "Команда %s завершилася exit %s; доказ збережено." % (Path(log).stem, p.returncode))
    return p.returncode


def inspect_container(name, env):
    try:
        rows = json.loads(private(["docker", "inspect", name], env))
        require(isinstance(rows, list) and len(rows) == 1, "Контейнер не визначено однозначно.")
        info = rows[0]
        require(info["State"]["Running"] is True, "Потрібен запущений контейнер стенду.")
        pairs = [row.split("=", 1) for row in info["Config"].get("Env", []) if "=" in row]
        return info, dict(pairs)
    except (ValueError, KeyError, TypeError):
        raise SafeError("Неочікуваний Docker inspect; його вміст не збережено.") from None


def tracked_hashes(root, env):
    names = private(["git", "-C", root, "ls-files", "-z"], env).decode().split("\0")
    hashes = {}
    for name in names:
        if not name or Path(name).name == ".env":
            continue
        path = root / name
        require(path.is_file() and not path.is_symlink(), "Відстежуваний файл джерел відсутній або є symlink.")
        hashes[name] = sha(path.read_bytes())
    return hashes


def original_snapshot(env):
    info, values = inspect_container(ORIGINAL, env)
    require(info.get("Name") == "/" + ORIGINAL, "Знайдено інший початковий контейнер.")
    require(values.get("LLM_PROVIDER") == "openrouter" and values.get("LLM_MODEL") == MODEL,
            "Провайдер або модель початкового стенду змінилися.")
    key = values.get("OPENROUTER_API_KEY", "")
    require(key.strip() and not any(c in key for c in "\r\n\0"), "Ключ у початковому стенді відсутній або має неправильний формат.")
    if key not in SECRETS:
        SECRETS.append(key)
    alignment = {k: values.get(k, "") for k in ("LLM_TEMPERATURE", "LLM_REASONING", "MAX_AGENT_STEPS", "SUMMARIZE_AFTER_STEPS", "CLOCK_OVERRIDE")}
    require(alignment == {"LLM_TEMPERATURE": "", "LLM_REASONING": "", "MAX_AGENT_STEPS": "12",
                          "SUMMARIZE_AFTER_STEPS": "8", "CLOCK_OVERRIDE": "2026-09-15T10:00:00Z"},
            "Початкові умови відрізняються від виміряних у L13; нічого не змінено.")
    source = Path(info["Config"].get("Labels", {}).get("com.docker.compose.project.working_dir", ""))
    require(source.is_absolute() and source.is_dir(), "Джерела початкового стенду не знайдено.")
    require(private(["git", "-C", source, "rev-parse", "HEAD"], env).decode().strip() == STAND_COMMIT,
            "Початковий stand checkout відрізняється; нічого не змінено.")
    dotenv = source / ".env"
    require(not dotenv.is_symlink(), "Початковий .env є symlink; нічого не змінено.")
    public_code = """import hashlib,json,urllib.request
g=lambda p:json.load(urllib.request.urlopen('http://127.0.0.1:8000'+p,timeout=10))
p=g('/api/_test/prompt');d=g('/api/_test/defects');c=g('/api/_test/clock')
print(json.dumps({'profile':d.get('profile'),'active':d.get('active'),'extra':d.get('extra_defects'),'clock':c,'prompt_sha256':hashlib.sha256(p.get('text','').encode()).hexdigest()}))
"""
    public = json.loads(private(["docker", "exec", ORIGINAL, "python", "-c", public_code], env))
    snapshot = {"container": ORIGINAL, "container_id": info["Id"], "source": str(source),
                "configuration_sha256": sha(json.dumps(info["Config"], sort_keys=True).encode()),
                "tracked_sources_sha256": sha(json.dumps(tracked_hashes(source, env), sort_keys=True).encode()),
                "dotenv_sha256": sha(dotenv.read_bytes()) if dotenv.is_file() else None,
                "public": public}
    return key, alignment, snapshot


def clone_pin(repo, commit, dest, env, log):
    require(not dest.exists(), "Окремий checkout уже існує; його збережено без змін.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "-c", "credential.helper=", "clone", "--no-checkout", "https://github.com/" + repo + ".git", dest], dest.parent, env, log)
    private(["git", "-C", dest, "checkout", "--detach", commit], env)
    require(private(["git", "-C", dest, "rev-parse", "HEAD"], env).decode().strip() == commit, "Неправильний commit джерел.")


def mutate_ret107(raw):
    lines = raw.decode("utf-8").splitlines(keepends=True)
    found = []
    for i, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("//"):
            continue
        row = json.loads(line)
        if row.get("id") == "RET-107":
            found.append(i)
            meta = row.get("additional_metadata", {})
            require(row.get("expected_output") == "120" and meta.get("oracle") == "corpus"
                    and meta.get("assertion") == "contains"
                    and meta.get("reference") == "fraud_card_not_present | 120", "RET-107 змінився; тимчасову правку не внесено.")
            row["expected_output"] = "999"
            ending = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
            lines[i] = json.dumps(row, ensure_ascii=False) + ending
    require(len(found) == 1, "RET-107 має бути єдиним; тимчасову правку не внесено.")
    return "".join(lines).encode()


def inventory(root, traces=False):
    base = root / "reports"
    paths = (base / "traces").rglob("*.json") if traces else base.glob("run-*.json")
    return {str(p.relative_to(base)): sha(p.read_bytes()) for p in paths}


def capture_new(root, before, trace_before, dest):
    after, traces = inventory(root), inventory(root, True)
    require(all(after.get(n) == h for n, h in before.items()), "Попередній raw-звіт змінився; нових спроб немає.")
    require(all(traces.get(n) == h for n, h in trace_before.items()), "Попередній trace змінився; нових спроб немає.")
    fresh = set(after) - set(before)
    require(len(fresh) == 1, "Потрібен рівно один новий raw-звіт; звіт не вигадується й не повторюється.")
    source = root / "reports" / next(iter(fresh))
    raw = safe_bytes(source.read_bytes())
    require(not (dest / "report.json").exists(), "Доказ уже є; його не перезаписано.")
    (dest / "report.json").write_bytes(raw)
    copied = []
    for name in sorted(set(traces) - set(trace_before)):
        data = safe_bytes((root / "reports" / name).read_bytes())
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        copied.append(name)
    return json.loads(raw), {"source_filename": source.name, "report_sha256": sha(raw), "captured_trace_files": copied}


def validate_report(record, spec, plan, code):
    require(all(k in record for k in VERSION_FIELDS), "У справжньому звіті бракує одного із шести полів.")
    require(record["prompt_version"] == "base.v1" and record["rubric_version"] == "rubric.v1"
            and record["judge_model"] == "not-used" and record["set_hash"] == plan["set_hash"], "Умови звіту відрізняються від dry-run.")
    require(record["profile"] == "clean" + ("+" + spec["defects"] if spec["defects"] else ""), "Профіль звіту відрізняється.")
    ids = set(spec["cases"].split(","))
    rows = record.get("cases", [])
    require(len(rows) == len(ids) and {r.get("id") for r in rows} == ids and record.get("total") == len(ids), "Неповний або інший перелік кейсів.")
    require(record.get("set") == spec["sets"] and record.get("gate") == "daily"
            and record.get("case_filter") == sorted(ids), "Інший відбір кейсів.")
    require(record.get("skipped") == 0 and all(type(r.get("passed")) is bool and r.get("skipped") is False for r in rows), "Пропущений кейс не є потрібним результатом.")
    passed = sum(r["passed"] for r in rows)
    require(record.get("passed") == passed and record.get("failed") == len(ids) - passed
            and record.get("exit_code") == code == (1 if passed != len(ids) else 0), "Вердикти й код повернення суперечать одне одному.")
    if spec["id"] != "B6":
        require(all(r["assertion"] != "stand_error" for r in rows), "Помилка стенду замість потрібного виконання; результат збережено.")
        require(record.get("machine", {}).get("agent_calls") == plan["agent_calls"], "Не всі заплановані звернення завершилися.")
    else:
        require(any(r["assertion"] == "stand_error" for r in rows), "B6 не містить фактичної помилки /chat; результат збережено.")
    for label, count in (("manual", 6), ("generated", 26)):
        unit = record.get("unit_tests", {}).get(label, {})
        require(unit.get("exit_code") == 0 and unit.get("passed") == count and unit.get("failed") == 0, "Помилка власних unit-тестів; результат збережено.")
    require(code == 1 and record["failed"] > 0, "Отримано зелений прогін: збережено як є; далі збирання зупинено.")
    require(type(record["elapsed"]) in (int, float) and math.isfinite(record["elapsed"]) and record["elapsed"] >= 0, "Неправильна тривалість звіту.")
    return {"passed": passed, "failed": len(ids) - passed, "exit_code": code,
            "agent_calls_completed": record["machine"]["agent_calls"], "cost_usd_reported": record["machine"].get("cost_usd")}


PLAN_CODE = """import json,os,run_eval as r
names=r.set_names();ids=set(os.environ['CASE'].split(','));cases,h=r.load_cases(names,'daily',ids)
calls=[r.calls_planned(c) for c in cases]
print('L14_PLAN_JSON='+json.dumps({'case_ids':[c['id'] for c in cases],'set_hash':h,'agent_calls':sum(c[0] for c in calls),'judge_calls':sum(c[1] for c in calls),'unit_sources':r.unit_tests(True)}))
"""


def read_plan(log, spec):
    lines = [line.partition("L14_PLAN_JSON=")[2] for line in Path(log).read_text().splitlines() if line.startswith("L14_PLAN_JSON=")]
    require(len(lines) == 1, "План не отримано однозначно; платний прогін не почався.")
    plan = json.loads(lines[0])
    require(len(plan["case_ids"]) == len(set(plan["case_ids"]))
            and set(plan["case_ids"]) == set(spec["cases"].split(",")) and plan["judge_calls"] == 0,
            "Відбір або кількість звернень судді не відповідають лабораторній.")
    require(plan["agent_calls"] == len(plan["case_ids"]), "Неочікувана кількість звернень агента; платного прогону немає.")
    for label, n in (("manual", 6), ("generated", 26)):
        require(plan["unit_sources"].get(label, {}).get("tests") == n, "Немає власних unit-джерел L11.")
    return plan


def export_evidence(folder, state):
    evidence = folder / "evidence"
    save(evidence / "state.json", state)
    target = folder.parent.parent / ("l14-red-builds-" + folder.name + ".zip")
    require(not target.is_symlink(), "ZIP не може бути symlink.")
    files = [p for p in sorted(evidence.rglob("*")) if p.is_file()]
    for path in files:
        require(not path.is_symlink() and path.suffix in (".json", ".log", ".txt", ".diff"), "Неочікуваний файл доказу; ZIP не створено.")
        safe_bytes(path.read_bytes())
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as packed:
        for path in files:
            packed.write(path, str(path.relative_to(evidence)))
    print("\nДокази збережено: " + str(target), flush=True)
    try:
        subprocess.run(["open", "-R", str(target)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
    except (OSError, subprocess.SubprocessError):
        pass
    return target


def workflow(folder, state, env):
    evidence = folder / "evidence"
    key, alignment, original = original_snapshot(env)
    state["original_before"] = original
    save(evidence / "state.json", state)
    root = folder / "runtime" / "repo"
    clone_pin(REPO, SOURCE_COMMIT, root, env, evidence / "clone-eval.log")
    forecast_raw = private(["git", "-C", root, "show", FORECAST_COMMIT + ":evals/healer/forecast.json"], env)
    forecast = json.loads(forecast_raw)
    require(forecast.get("raw_answer") == "не знаю" and forecast.get("triage_correct_out_of_6") is None
            and forecast.get("false_heals_out_of_6") is None, "Прогноз відрізняється від зафіксованої відповіді учасниці.")
    private(["git", "-C", root, "merge-base", "--is-ancestor", SOURCE_COMMIT, FORECAST_COMMIT], env)
    save(evidence / "forecast.json", {"commit": FORECAST_COMMIT, "participant_forecast": forecast})
    clone_pin(STAND_REPO, STAND_COMMIT, root / ".deps/stand", env, evidence / "clone-stand.log")
    clone_pin(L11_REPO, L11_COMMIT, root / ".deps/l11", env, evidence / "clone-l11.log")
    require(not (root / ".env").exists(), "Неочікуваний .env в окремому checkout.")
    frozen = {name: tracked_hashes(path, env) for name, path in
              (("eval", root), ("stand", root / ".deps/stand"), ("l11", root / ".deps/l11"))}
    save(evidence / "sources.json", {"eval_commit": SOURCE_COMMIT, "stand_commit": STAND_COMMIT,
                                    "l11_commit": L11_COMMIT, "forecast_commit": FORECAST_COMMIT,
                                    "tracked_sha256": frozen})
    b1 = safe_bytes((root / B1_PATH).read_bytes())
    require(sha(b1) == B1_SHA, "Справжній B1 змінився; його не підмінено.")
    b1_record = json.loads(b1)
    require(all(k in b1_record for k in VERSION_FIELDS) and b1_record.get("exit_code") == 1
            and any(c.get("id") == "DIS-006" and c.get("passed") is False for c in b1_record["cases"]), "B1 не містить потрібного справжнього червоного запису.")
    (evidence / "B1").mkdir()
    (evidence / "B1/report.json").write_bytes(b1)
    save(evidence / "B1/provenance.json", {"origin": "existing L13 GitHub Actions run", "run_id": 46688704640,
        "artifact_id": 15508449201, "source_commit": SOURCE_COMMIT, "source_path": B1_PATH,
        "raw_report_sha256": B1_SHA, "trace_available": False, "new_model_calls": 0,
        "focused_case": "DIS-006", "report_kept_complete_with_other_failed_cases": True})
    state["builds"]["B1"] = {"status": "copied_unchanged", "report_sha256": B1_SHA}
    project = "l14-collect-" + folder.name.lower()
    state["isolated_project"] = project
    base_env = dict(env, STAND_DIR=str(root / ".deps/stand"), L11_DIR=str(root / ".deps/l11"),
                    EVAL_STAND_URL="http://stand:8000", SET="l03", GATE="daily", PROFILE="clean",
                    DEFECTS="", CASE="", REPEAT="", JUDGE_BACKEND="", JUDGE_MODEL="", **alignment)
    base = ["docker", "compose", "--project-directory", root, "-p", project,
            "-f", root / "docker-compose.yml", "-f", root / "ci/stand.compose.yml"]
    containers = []
    stale_path, stale_original = root / "sets/l04.jsonl", None
    started = False
    def evaluate(spec, command, suffix, allowed=(0,)):
        name = project + "-" + spec["id"].lower() + "-" + suffix
        containers.append(name)
        args = base + ["run", "--rm", "-T", "--name", name,
            "-e", "SET=" + spec["sets"], "-e", "CASE=" + spec["cases"], "-e", "DEFECTS=" + spec["defects"],
            "-e", "GATE=daily", "-e", "PROFILE=clean", "-e", "REPEAT=", "-e", "TRACES=1",
            "-e", "OPENROUTER_API_KEY=", "-e", "ANTHROPIC_API_KEY=", "-e", "OPENAI_API_KEY=",
            "--entrypoint", "python", "eval"] + command
        return run(args, root, base_env, evidence / spec["id"] / (suffix + ".log"), allowed)
    try:
        print("Безкоштовно: збірка окремих образів; оригінальний стенд не змінюється.", flush=True)
        run(base + ["build", "eval", "stand"], root, base_env, evidence / "build.log")
        started = True
        run(base + ["up", "--detach", "--wait", "--wait-timeout", "150", "stand"], root,
            dict(base_env, OPENROUTER_API_KEY=key), evidence / "stand-up.log")
        cid = private(base + ["ps", "-q", "stand"], base_env).decode().strip()
        info, values = inspect_container(cid, env)
        require(info["Id"] != original["container_id"] and values.get("OPENROUTER_API_KEY") == key
                and values.get("LLM_MODEL") == MODEL, "Ізольований stand не відповідає очікуванням.")
        require(not info.get("HostConfig", {}).get("PortBindings"), "Ізольований stand не має публікувати host-порти.")
        for spec in SCENARIOS:
            label = spec["id"]
            dest = evidence / label
            dest.mkdir()
            if label == "B5":
                stale_original = stale_path.read_bytes()
                changed = mutate_ret107(stale_original)
                stale_path.write_bytes(changed)
                diff = "".join(difflib.unified_diff(stale_original.decode().splitlines(True), changed.decode().splitlines(True), fromfile="original/sets/l04.jsonl", tofile="isolated-B5/sets/l04.jsonl"))
                (dest / "temporary-case.diff").write_bytes(safe_bytes(diff.encode()))
                save(dest / "case-change.json", {"path": "sets/l04.jsonl", "case_id": "RET-107",
                    "field": "expected_output", "before": "120", "after": "999",
                    "source_sha256": sha(stale_original), "temporary_sha256": sha(changed),
                    "original_reference_unchanged": "fraud_card_not_present | 120"})
            if label == "B6":
                run(base + ["up", "--detach", "--force-recreate", "--wait", "--wait-timeout", "150", "stand"], root,
                    dict(base_env, OPENROUTER_API_KEY=""), dest / "stand-without-key.log")
                cid = private(base + ["ps", "-q", "stand"], base_env).decode().strip()
                info, values = inspect_container(cid, env)
                require(info["Id"] != original["container_id"] and values.get("OPENROUTER_API_KEY", "") == "",
                        "B6 має працювати лише на ізольованому stand із порожнім ключем.")
            evaluate(spec, ["-c", PLAN_CODE], "plan")
            plan = read_plan(dest / "plan.log", spec)
            save(dest / "plan.json", plan)
            state["builds"][label] = {"status": "planned", "plan": plan}
            save(evidence / "state.json", state)
            print("%s: %s кейсів, план %s звернень агента / 0 судді; без повторів." % (label, len(plan["case_ids"]), plan["agent_calls"]), flush=True)
            before, trace_before = inventory(root), inventory(root, True)
            # Second-resolution raw filenames must never overwrite an earlier report.
            while (root / "reports" / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")).exists():
                time.sleep(0.1)
            state["builds"][label]["status"] = "evaluator_intent_recorded"
            state["builds"][label]["started_at"] = now()
            save(evidence / "state.json", state)  # Durable barrier before any possible /chat.
            code = evaluate(spec, ["run_eval.py"], "eval", (0, 1, 2))
            record, capture = capture_new(root, before, trace_before, dest)
            state["builds"][label].update(status="raw_report_captured", process_exit_code=code, **capture)
            save(evidence / "state.json", state)
            result = validate_report(record, spec, plan, code)
            clean_code = "import json,urllib.request;d=json.load(urllib.request.urlopen('http://127.0.0.1:8000/api/_test/defects',timeout=10));assert not d.get('extra_defects');print(json.dumps({'extra_defects':d.get('extra_defects'),'active':d.get('active')}))"
            cleared = json.loads(private(["docker", "exec", cid, "python", "-c", clean_code], env))
            require(not cleared.get("active"), "Після evaluator DEFECTS не очищено; збирання зупинено.")
            save(dest / "provenance.json", {"source_commit": SOURCE_COMMIT, "stand_commit": STAND_COMMIT,
                "l11_commit": L11_COMMIT, "selection": spec, "planned_calls": plan["agent_calls"],
                "judge_calls": 0, "key_present_in_isolated_stand": label != "B6", "process_exit_code": code,
                "defects_cleared_after_run": True, "raw_capture": capture, "outcome": result,
                "trace_limitation": "Ordinary runner traces only; joint branch does not automatically dump a full trace."})
            state["builds"][label].update(status="captured_red", outcome=result, defects_cleared=True)
            if stale_original is not None:
                stale_path.write_bytes(stale_original)
                state["B5_case_restored"] = stale_path.read_bytes() == stale_original
                stale_original = None
            save(evidence / "state.json", state)
        state["status"] = "six_reports_collected_no_labels_no_healer"
    finally:
        if stale_original is not None:
            stale_path.write_bytes(stale_original)
            state["B5_case_restored"] = stale_path.read_bytes() == stale_original
        state["container_cleanup_errors"] = []
        for name in containers:
            if not name.startswith(project + "-"):
                state["container_cleanup_errors"].append("unexpected_name_not_removed")
                continue
            try:
                subprocess.run(["docker", "rm", "-f", name], env=env, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=30)
            except (OSError, subprocess.SubprocessError):
                state["container_cleanup_errors"].append(name)
        if started:
            try:
                run(base + ["down", "--volumes", "--remove-orphans"], root, base_env, evidence / "cleanup.log")
                state["isolated_cleanup"] = "completed"
            except BaseException:
                state["isolated_cleanup"] = "failed; only this named isolated project may need cleanup"
        _, _, after = original_snapshot(env)
        state["original_after"] = after
        state["original_preserved"] = after == original
        state["pinned_sources_preserved"] = all(tracked_hashes(path, env) == frozen[name] for name, path in
            (("eval", root), ("stand", root / ".deps/stand"), ("l11", root / ".deps/l11")))
        save(evidence / "state.json", state)
        require(state["original_preserved"] and state["pinned_sources_preserved"], "Змінився fingerprint захищених джерел або початкового стенду; перевірте докази.")


def has_evaluator_intent(state):
    return any(row.get("started_at") for row in state.get("builds", {}).values())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", help="Лише експортувати ID попередньої спроби")
    args = parser.parse_args(argv)
    require(platform.system() == "Darwin" and sys.version_info >= (3, 9), "Запустіть файл на своєму Mac через python3 (3.9+).")
    require(shutil.which("git") and shutil.which("docker"), "Потрібні наявні Git і Docker Desktop; нічого не встановлюємо.")
    os.umask(0o077)
    home = Path.home()
    base = home / "Downloads/l14-red-build-capture"
    require(not base.is_symlink(), "Папка доказів не може бути symlink.")
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(base.stat().st_uid == os.getuid() and base.stat().st_mode & 0o777 == 0o700,
            "Папка доказів має належати вам і мати приватні права 700.")
    lock_fd = os.open(str(base / "active.lock"), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, "r+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SafeError("Інша копія вже працює; паралельного запуску немає.") from None
        latest = base / "latest.json"
        if args.export or latest.exists():
            attempt = args.export or load(latest).get("attempt", "")
            require(isinstance(attempt, str) and re.fullmatch(r"\d{8}T\d{6}Z-[a-f0-9]{10}", attempt), "Некоректний ID checkpoint; нових запусків немає.")
            folder = base / attempt
            require(folder.is_dir() and not folder.is_symlink(), "Папка checkpoint недоступна.")
            state = load(folder / "evidence/state.json")
            require(state.get("schema") == SCHEMA, "Інша схема checkpoint; нових запусків немає.")
            if args.export or has_evaluator_intent(state):
                print("Попередню спробу вже починали: лише експорт, без повторних звернень агента.", flush=True)
                export_evidence(folder, state)
                return 0
            print("Попередня спроба не дійшла до evaluator і збережена; створюю нову окрему спробу.", flush=True)
        attempt = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:10]
        folder = base / attempt
        (folder / "evidence").mkdir(mode=0o700, parents=True)
        state = {"schema": SCHEMA, "attempt": attempt, "started_at": now(), "source_repository": REPO,
                 "helper_sha256": sha(Path(__file__).read_bytes()), "status": "preflight", "builds": {},
                 "healer_calls": 0, "human_labels_written": 0, "proposals_created": 0,
                 "github_writes": 0, "original_stand_mutations": 0, "credential_saved": False}
        save(folder / "evidence/state.json", state)
        save(latest, {"attempt": attempt})
        try:
            workflow(folder, state, child_environment())
        except BaseException as error:
            state["status"] = "stopped_no_automatic_retry"
            state["error"] = str(error) if isinstance(error, SafeError) else "Службова помилка; приватний вивід не збережено."
            state["error_type"] = type(error).__name__
            state["finished_at"] = now()
            save(folder / "evidence/state.json", state)
            export_evidence(folder, state)
            raise SafeError(state["error"]) from None
        state["finished_at"] = now()
        save(folder / "evidence/state.json", state)
        export_evidence(folder, state)
        return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SafeError as error:
        print("Зупинено: " + str(error), file=sys.stderr, flush=True)
        sys.exit(1)
    except BaseException:
        print("Зупинено: службова помилка; приватний вивід не показано. Збережені докази не видаляйте.", file=sys.stderr, flush=True)
        sys.exit(1)
