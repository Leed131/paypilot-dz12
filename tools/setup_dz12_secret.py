#!/usr/bin/env python3
"""macOS / Python 3.9+: copy one native stand key to one homework secret.

No package installation, model call, repository checkout or stand mutation.
Run without arguments. After a recorded transfer intent, reruns only export proof.
"""

import argparse
import fcntl
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path


OWNER = "Leed131"
REPO = "Leed131/paypilot-dz12"
PARENT = "sergeytkachenko/paypilot-l13-eval"
MAIN_SHA = "1ac75e9f9c823f20e9e967eca9c4645a9e9687df"
CONTAINER = "l08-stand-stand-1"
SECRET = "OPENROUTER_API_KEY"
GH_VERSION = "2.106.0"
GH_SHA256 = {
    "arm64": "22b2b723dfbc69b6022b1b08604ff51c0db5aa8b6774b4ced1a47b8413a995d6",
    "amd64": "f43a04a5ffe0717e2e39d7591cbc50db24c6c38d09d0ea4998be27cd197758e3",
}
SCHEMA = "ci-dz12-secret-proof.v1"
TIMEOUT = 90


class SafeError(RuntimeError):
    """Only deliberately safe messages may reach the console or proof."""


def require(condition, message):
    if not condition:
        raise SafeError(message)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def child_environment(inherited=None):
    # Native auth uses gh's saved account, never an inherited token/config/debug.
    source = os.environ if inherited is None else inherited
    allowed = {"HOME", "PATH", "LANG", "LC_ALL", "LC_CTYPE", "TERM", "TMPDIR",
               "USER", "LOGNAME", "SHELL", "__CF_USER_TEXT_ENCODING"}
    result = {key: value for key, value in source.items() if key in allowed}
    result.update(GH_HOST="github.com", GH_PROMPT_DISABLED="1",
                  GIT_TERMINAL_PROMPT="0", GH_NO_UPDATE_NOTIFIER="1")
    return result


def private_run(args, env, input_data=None):
    """Never print subprocess output; inspect/key/CLI output stays in RAM."""
    try:
        return subprocess.run([str(x) for x in args], env=env, input=input_data,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=TIMEOUT, check=False)
    except (OSError, subprocess.SubprocessError):
        raise SafeError("Не вдалося завершити службову команду; її вивід не збережено.") from None


def safe_http_metadata(output, stderr):
    """Bounded fields only: never copy headers, raw output, URLs or credentials."""
    match = re.search(rb"\bHTTP\s+(\d{3})\b", stderr[:8192])
    detail = {"http_status": int(match.group(1)) if match else None}
    try:
        body = json.loads(output[:16384])
    except (ValueError, UnicodeError):
        return detail
    if not isinstance(body, dict):
        return detail
    # GitHub's free text may quote caller input. Retain only fixed error codes.
    allowed = {"missing", "missing_field", "invalid", "already_exists", "unprocessable",
               "custom", "forbidden", "unauthorized", "not_found"}
    errors = []
    entries = body.get("errors")
    for item in (entries[:5] if isinstance(entries, list) else []):
        if isinstance(item, dict) and item.get("code") in allowed:
            errors.append({"code": item["code"]})
    if errors:
        detail["errors"] = errors
    return detail


class GitHub:
    def __init__(self, binary, env):
        self.binary, self.env = binary, env

    def get(self, path):
        allowed = {"user", "repos/" + REPO, "repos/" + REPO + "/git/ref/heads/main"}
        require(path in allowed, "Непогоджений GitHub endpoint; запит зупинено.")
        result = private_run([self.binary, "api", "--hostname", "github.com", "--method", "GET", path], self.env)
        if result.returncode:
            metadata = safe_http_metadata(result.stdout, result.stderr)
            raise SafeError("GitHub GET не виконано: " + json.dumps(metadata, ensure_ascii=False))
        try:
            value = json.loads(result.stdout)
        except (ValueError, UnicodeError):
            raise SafeError("GitHub повернув неочікуваний JSON; запис не розпочато.") from None
        require(isinstance(value, dict), "Неочікуваний формат GitHub; запис не розпочато.")
        return value


def verified_gh(home, env):
    arch = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "amd64"}.get(platform.machine())
    require(arch in GH_SHA256, "Цю архітектуру Mac не перевірено.")
    folder = home / "Downloads" / "ci-gate-tools" / "gh" / ("v" + GH_VERSION) / arch
    archive = folder / ("gh_" + GH_VERSION + "_macOS_" + arch + ".zip")
    binary = folder / "bin" / "gh"
    require(archive.is_file() and not archive.is_symlink() and binary.is_file() and not binary.is_symlink(),
            "Не знайдено раніше перевірений gh і кеш ZIP. Нічого не встановлюємо.")
    require(sha256(archive.read_bytes()) == GH_SHA256[arch], "SHA-256 кешованого офіційного gh ZIP не збігається.")
    with zipfile.ZipFile(archive) as packed:
        members = [item for item in packed.infolist() if re.fullmatch(r"gh_[^/]+/bin/gh", item.filename)]
        require(len(members) == 1, "Неочікуваний склад офіційного gh ZIP.")
        mode = members[0].external_attr >> 16
        require(stat.S_IFMT(mode) in (0, stat.S_IFREG), "gh у ZIP не є звичайним файлом.")
        require(packed.read(members[0]) == binary.read_bytes(), "Встановлений gh відрізняється від перевіреного ZIP.")
    result = private_run([binary, "--version"], env)
    require(result.returncode == 0 and result.stdout.startswith(("gh version " + GH_VERSION + " ").encode()),
            "Версія наявного gh не збігається.")
    return binary


def validate_destination(api):
    user = api.get("user")
    require(user.get("login") == OWNER, "Потрібен уже збережений вхід GitHub саме Leed131; ключ не передано.")
    repo = api.get("repos/" + REPO)
    require(repo.get("full_name") == REPO and repo.get("private") is False
            and repo.get("fork") is True and (repo.get("parent") or {}).get("full_name") == PARENT
            and (repo.get("permissions") or {}).get("admin") is True,
            "Потрібен погоджений публічний homework-форк і права admin; ключ не передано.")
    head = api.get("repos/" + REPO + "/git/ref/heads/main")
    require(head.get("ref") == "refs/heads/main" and (head.get("object") or {}).get("sha") == MAIN_SHA,
            "main homework-форка змінився; ключ не передано.")
    return {"login": OWNER, "repository": REPO, "public": True, "fork": True,
            "parent": PARENT, "admin": True, "main_sha": MAIN_SHA}


def native_key(env):
    result = private_run(["docker", "inspect", CONTAINER], env)
    require(result.returncode == 0, "Не вдалося прочитати початковий контейнер; ключ не передано.")
    try:
        records = json.loads(result.stdout)
        require(isinstance(records, list) and len(records) == 1, "Початковий контейнер не визначено однозначно.")
        record = records[0]
        require(record.get("Name") == "/" + CONTAINER and (record.get("State") or {}).get("Running") is True,
                "Потрібен запущений початковий контейнер l08-stand-stand-1.")
        entries = (record.get("Config") or {}).get("Env") or []
        pairs = [item.split("=", 1) for item in entries if isinstance(item, str) and "=" in item]
        values = dict(pairs)
        require(sum(name == SECRET for name, _ in pairs) == 1, "Ключ у контейнері відсутній або неоднозначний.")
        require(values.get("LLM_PROVIDER") == "openrouter", "Провайдер початкового стенду має бути openrouter.")
        key = values.get(SECRET, "")
        require(key.strip() and "\n" not in key and "\r" not in key and "\0" not in key,
                "Ключ OpenRouter у контейнері порожній або має неочікуваний формат.")
        return key
    except (ValueError, UnicodeError, AttributeError, TypeError):
        raise SafeError("Неочікуваний формат Docker inspect; його вміст не збережено.") from None


def write_json(path, value, exclusive=False):
    encoded = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if exclusive:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
    else:
        temporary = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
        write_json(temporary, value, exclusive=True)
        temporary.replace(path)
    # Keep the intent durable before starting its one external mutation.
    fd = os.open(str(path.parent), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def load_json(path):
    require(path.is_file() and not path.is_symlink(), "Файл локального доказу недоступний.")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError):
        raise SafeError("Локальний доказ пошкоджений; повторний запис секрету заборонено.") from None
    require(isinstance(value, dict), "Неправильний формат локального доказу.")
    return value


def export_evidence(folder, downloads):
    require(folder.is_dir() and not folder.is_symlink(), "Неправильна папка спроби.")
    proof = load_json(folder / "proof.json")
    require(proof.get("schema") == SCHEMA and proof.get("target_repository") == REPO,
            "Цей доказ належить іншій операції.")
    target = downloads / ("ci-dz12-secret-evidence-" + folder.name + ".zip")
    require(not target.is_symlink(), "ZIP не може бути символічним посиланням.")
    # Safe whitelist: no subprocess output, source files, inspect, key or .env.
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as packed:
        for name in ("proof.json", "intent.json"):
            path = folder / name
            if path.exists():
                require(path.is_file() and not path.is_symlink(), "Неправильний файл доказу.")
                packed.write(path, name)
    print("Доказ збережено: " + str(target), flush=True)
    try:
        subprocess.run(["open", "-R", str(target)], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=15, check=False)
    except (OSError, subprocess.SubprocessError):
        pass
    return target


def transfer_once(root, folder, proof, binary, env, key):
    intent = {"schema": SCHEMA, "attempt": folder.name, "at": now(),
              "target_repository": REPO, "secret_name": SECRET, "stdin_only": True}
    # Global exclusive intent is the replay barrier, also if the process is killed.
    write_json(folder / "intent.json", intent, exclusive=True)
    write_json(root / "secret-intent.json", intent, exclusive=True)
    proof["status"] = "transfer_intent_recorded"
    proof["secret_installed"] = None
    write_json(folder / "proof.json", proof)
    result = private_run([binary, "secret", "set", SECRET, "--repo", REPO], env, (key + "\n").encode("utf-8"))
    # A nonzero status can follow a successful server write: do not infer safety to retry.
    proof["transfer_cli_exit_code"] = result.returncode
    proof["status"] = "installed" if result.returncode == 0 else "ambiguous_do_not_retry"
    proof["secret_installed"] = True if result.returncode == 0 else None
    proof["finished_at"] = now()
    write_json(folder / "proof.json", proof)
    if result.returncode:
        raise SafeError("Запис секрету не підтверджено. Повторний запис заблоковано; збережено лише метадані.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Один секрет лише у Leed131/paypilot-dz12; без платних прогонів.")
    parser.add_argument("--export", metavar="ATTEMPT", help="Лише експортувати збережений ID спроби")
    args = parser.parse_args(argv)
    require(sys.platform == "darwin" and sys.version_info >= (3, 9), "Запустіть файл на своєму Mac через python3 (3.9+).")
    os.umask(0o077)
    home = Path.home()
    downloads = home / "Downloads"
    root = downloads / "ci-dz12-secret-capture"
    require(downloads.is_dir() and not root.is_symlink(), "Неправильна папка Downloads або доказів.")
    root.mkdir(mode=0o700, exist_ok=True)
    require(root.stat().st_uid == os.getuid() and stat.S_IMODE(root.stat().st_mode) == 0o700,
            "Папка доказів має належати вам і мати приватні права 700.")
    lock_fd = os.open(str(root / "operation.lock"), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, "r+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SafeError("Інша копія вже працює. Не запускайте перенесення паралельно.") from None
        if args.export:
            require(re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{10}", args.export) is not None, "Неправильний ID спроби.")
            export_evidence(root / args.export, downloads)
            return 0
        marker = root / "secret-intent.json"
        if marker.exists() or marker.is_symlink():
            intent = load_json(marker)
            require(intent.get("schema") == SCHEMA and intent.get("target_repository") == REPO
                    and intent.get("secret_name") == SECRET,
                    "Збережений intent належить іншій операції; повторний запис заблоковано.")
            attempt = intent.get("attempt", "")
            require(isinstance(attempt, str) and re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{10}", attempt),
                    "Збережений intent пошкоджений; повторний запис заблоковано.")
            print("Попередній запис уже починався: лише експорт доказу, без повторного перенесення.", flush=True)
            export_evidence(root / attempt, downloads)
            return 0
        attempt = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:10]
        folder = root / attempt
        folder.mkdir(mode=0o700)
        proof = {"schema": SCHEMA, "attempt": attempt, "started_at": now(),
                 "target_repository": REPO, "secret_name": SECRET, "secret_installed": False,
                 "native_helper_sha256": sha256(Path(__file__).read_bytes()),
                 "credentials_stored": False, "model_calls": 0,
                 "stand_files_or_settings_changed": False, "other_secrets_changed": False,
                 "source": {"container": CONTAINER, "provider": "openrouter", "key_present": False,
                            "credential_stored_in_evidence": False},
                 "status": "preflight", "repository_files_changed": False}
        write_json(folder / "proof.json", proof)
        try:
            print("Перевіряю gh, Leed131 і новий homework-форк. Викликів моделі немає.", flush=True)
            env = child_environment()
            binary = verified_gh(home, env)
            proof["destination_verified"] = validate_destination(GitHub(binary, env))
            key = native_key(env)
            proof["source"]["key_present"] = True
            write_json(folder / "proof.json", proof)
            transfer_once(root, folder, proof, binary, env, key)
            print("OPENROUTER_API_KEY передано лише в Actions secret Leed131/paypilot-dz12.", flush=True)
        except (Exception, KeyboardInterrupt) as error:
            proof["status"] = "ambiguous_do_not_retry" if marker.exists() else "failed_before_transfer"
            if marker.exists() and proof.get("secret_installed") is not True:
                proof["secret_installed"] = None
            proof["error"] = str(error) if isinstance(error, SafeError) else "Службова помилка; приватний вивід не збережено."
            proof["finished_at"] = now()
            write_json(folder / "proof.json", proof)
            export_evidence(folder, downloads)
            raise SafeError(proof["error"]) from None
        export_evidence(folder, downloads)
        return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SafeError as error:
        print("Зупинено: " + str(error), file=sys.stderr, flush=True)
        sys.exit(1)
    except Exception:
        print("Зупинено: службова помилка. Приватний вивід не показано; не видаляйте збережені докази.", file=sys.stderr, flush=True)
        sys.exit(1)
