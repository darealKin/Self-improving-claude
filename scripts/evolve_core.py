#!/usr/bin/env python3
"""self-evolve core: storage, friction detection, proposals, snapshots.

Pure Python 3 stdlib so hooks start fast and need no install.

Ideas credited (rewritten, not copied) in CREDITS.md:
- friction signal categories: netresearch/claude-coach-plugin, Hainrixz/aprende-skill
- snapshot/rollback that is itself undoable: UniM0cha/self-improving-skills
- promotion ladder memory -> rule -> skill: alirezarezvani/claude-skills
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import time
from pathlib import Path

VERSION = "2.11.1"
MAX_SNAPSHOTS = 50

# ---------------------------------------------------------------- storage


def _migrate(new: Path) -> Path:
    """One-time move from the pre-2.1 folder name (kin-evolve)."""
    old = new.parent / "kin-evolve"
    if not new.exists() and old.is_dir():
        try:
            old.rename(new)
        except OSError:
            return old
    return new


def global_home() -> Path:
    env = os.environ.get("SELF_EVOLVE_HOME")
    return Path(env) if env else _migrate(Path.home() / ".claude" / "self-evolve")


def project_home(cwd: str | None) -> Path | None:
    """Per-project store. None when cwd is missing or is the home dir."""
    if not cwd:
        return None
    p = Path(cwd).resolve()
    if p == Path.home().resolve() or p == Path("/"):
        return None
    return _migrate(p / ".claude" / "self-evolve")


def store_for(scope: str, cwd: str | None) -> Path:
    if scope == "project":
        ph = project_home(cwd)
        if ph:
            return ph
    return global_home()


_HELD: dict[str, int] = {}


class locked:
    """Cross-process lock around a read-modify-write of `path` (re-entrant in-process).

    Uses an O_EXCL lock file, works on Windows/Mac/Linux. A lock older than
    `stale` seconds is treated as left over from a crash and taken over.
    """

    def __init__(self, path: Path, timeout: float = 5.0, stale: float = 30.0):
        self.lock = Path(str(path) + ".lock")
        self.timeout, self.stale = timeout, stale

    def __enter__(self):
        key = str(self.lock)
        if _HELD.get(key):
            _HELD[key] += 1
            return self
        self.lock.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.time() + self.timeout
        while True:
            try:
                fd = os.open(key, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                break
            except FileExistsError:
                try:
                    if time.time() - self.lock.stat().st_mtime > self.stale:
                        self.lock.unlink()
                        continue
                except FileNotFoundError:
                    continue
                if time.time() > deadline:
                    raise TimeoutError(f"could not lock {self.lock.name} (another session busy?)")
                time.sleep(0.02)
        _HELD[key] = 1
        return self

    def __exit__(self, *exc):
        key = str(self.lock)
        _HELD[key] -= 1
        if not _HELD[key]:
            del _HELD[key]
            try:
                self.lock.unlink()
            except FileNotFoundError:
                pass
        return False


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def now() -> float:
    return time.time()


def stamp() -> str:
    return (time.strftime("%Y%m%dT%H%M%S", time.gmtime())
            + f"-{int(time.time_ns() % 1_000_000):06d}-{os.getpid() % 100000:05d}")


# ---------------------------------------------------------------- detection

# Each: (category, weight, regex). Weight sums to a score; >= 2 = friction.
# Polite/neutral phrases that start like a correction but aren't one.
NOT_FRICTION = re.compile(
    r"^\s*(no (worries|problem|prob|rush|need|biggie|stress)|never ?mind|nvm)\b", re.I)

CORRECTION_PATTERNS = [
    ("negation", 2, r"^\s*(no+|nope|nah|wrong)\b"),
    ("negation", 2, r"^\s*stop\s*([.!]|$|(it|that|doing|using|making|deleting|adding|changing)\b)"),
    ("negation", 2, r"\b(that'?s|thats|this is|it'?s|its) (not right|wrong|incorrect|not what)\b"),
    ("negation", 1, r"\b(not that|incorrect|wrong)\b"),
    ("prior_instruction", 2, r"\b(i (said|told you|asked|already said)|you didn'?t|u didn'?t|i meant)\b"),
    ("questioning", 2, r"\b(why (did|would|is|are) (you|u)\b|you should have|u should have|what are (you|u) doing)"),
    ("questioning", 2, r"\bwhy (is|are) (the|my) .{0,30}\b(gone|missing|broken|deleted|reset)\b"),
    ("blame", 2, r"\b(you|u) (ignored|forgot|deleted|removed|broke|skipped|missed)\b"),
    ("blame", 2, r"\bwithout asking\b"),
    ("prior_instruction", 2, r"\bdidn'?t i (tell|say|ask)\b|\bdidnt i (tell|say|ask)\b"),
    ("negation", 2, r"^\s*not (that|this) one\b|\b(that|this) is (incorrect|wrong|not right)\b"),
    ("not_working", 2, r"\bstill (lagging|crashing|failing|buggy|glitching|resetting)\b"),
    ("explicit_fix", 2, r"\b(undo (that|it)|revert (that|it|this|the last|back|pls|please)|^\s*revert\b|roll ?back)\b"),
    ("explicit_fix", 1, r"\bfix (that|it)\b"),
    ("repetition", 2, r"\b(for the last time|how many times|still (not|doesn'?t|broken|wrong))\b"),
    ("repetition", 1, r"\bagain\b"),
    ("frustration", 1, r"\b(seriously|come on|bruh|wtf|ugh|smh)\b"),
    ("frustration", 2, r"^\s*(come on|bruh|seriously)\b[\s,.!]"),
    ("negation", 2, r"^\s*(don'?t|dont|do not) (put|use|add|make|touch|change|delete|move|rename|call)\b"),
    ("preference", 2, r"\b(from now on|don'?t ever|do not ever|stop using|never use|i prefer)\b"),
    ("preference", 1, r"\b(always|never)\b"),
    ("preference", 2, r"\bi want (you|u) to (always|never)\b"),
    ("not_working", 2, r"\b(doesn'?t work|dont work|not working|broke|broken|still broken|it errors?|error again)\b"),
]
_COMPILED = [(c, w, re.compile(p, re.I)) for c, w, p in CORRECTION_PATTERNS]
_CAPS = re.compile(r"\b[A-Z]{3,}\b")
_PUNCT = re.compile(r"[!?]{2,}")
_CAPS_OK = {"API", "URL", "JSON", "HTTP", "HTTPS", "UI", "CSS", "HTML", "SQL", "PR", "CLI",
            "MCP", "GUI", "NPC", "ID", "IDS", "OK", "LUA", "LUAU", "UTF", "XML", "OBJ", "TODO"}

# Domain tags: learnings tagged with a domain are routed to
# ~/.claude/skills/<domain>-learned/SKILL.md. Extend via SELF_EVOLVE_DOMAINS
# (JSON {"name": "regex"}) without touching code.
DOMAINS = {
    "roblox": r"\b(roblox|luau|rbxm?x?|datastore(service)?|remote ?(event|function)|screengui|"
              r"replicatedstorage|serverscriptservice|starterplayer|localscript|modulescript|"
              r"tweenservice|roblox studio)\b",
    "unity": r"\b(unity|monobehaviour|prefab|\.unity|scriptableobject|urp|hdrp)\b",
    "godot": r"\b(godot|gdscript|\.tscn|\.gd\b)",
    "unreal": r"\b(unreal|blueprints?|uproperty|uclass|\.uasset)\b",
    "web": r"\b(react|next\.?js|vue|svelte|tailwind|css|html|vite|webpack|npm|tsx|jsx)\b",
    "python": r"\b(python|pip|pytest|django|flask|fastapi|venv|\.py\b)",
    "rust": r"\b(rust|cargo|crate|rustc|\.rs\b)",
    "go": r"\b(golang|go mod|go build|\.go\b)",
    "data": r"\b(sql|postgres|mysql|sqlite|pandas|bigquery|dataframe)\b",
    "devops": r"\b(docker|kubernetes|kubectl|terraform|helm|github actions|ci/cd|nginx)\b",
}


def _domain_res() -> list:
    d = dict(DOMAINS)
    extra = os.environ.get("SELF_EVOLVE_DOMAINS")
    if extra:
        try:
            d.update(json.loads(extra))
        except json.JSONDecodeError:
            pass
    return [(k, re.compile(v, re.I)) for k, v in d.items()]


_DOMAIN_RES = _domain_res()


def detect_domain(text: str) -> str | None:
    """First matching domain tag for text, or None."""
    for name, rx in _DOMAIN_RES:
        if rx.search(text or ""):
            return name
    return None


def detect_friction(text: str) -> dict | None:
    """Return {score, categories, domain} if the prompt looks like a correction."""
    if not text or len(text) > 4000:
        text = (text or "")[:4000]
    if NOT_FRICTION.search(text):
        return None
    # Quoted text is an example, not the user talking ("log moments like 'no that's wrong'").
    text = re.sub(r"(['\"\u201c\u2018`]).{2,80}?(['\"\u201d\u2019`])", " ", text)
    # Long messages are specs/tasks: a correction shows up at the start, not deep inside.
    if len(text) > 200:
        text = text[:80]
    score = 0
    cats: list[str] = []
    for cat, weight, rx in _COMPILED:
        if rx.search(text):
            score += weight
            if cat not in cats:
                cats.append(cat)
    caps = [w for w in _CAPS.findall(text) if w not in _CAPS_OK]
    if caps:
        score += 1
        cats.append("caps")
    if _PUNCT.search(text):
        score += 1
        cats.append("punctuation")
    if score < 2:
        return None
    return {"score": score, "categories": cats, "domain": detect_domain(text)}


def fingerprint(text: str) -> str:
    """Stable id for 'the same' error: strip numbers, paths, quotes."""
    t = (text or "").lower()
    t = re.sub(r"(/[\w.\-]+)+", "<path>", t)
    t = re.sub(r"0x[0-9a-f]+|\d+", "<n>", t)
    t = re.sub(r"(['\"]).*?\1", "<s>", t)
    t = re.sub(r"\s+", " ", t).strip()[:300]
    return hashlib.sha1(t.encode()).hexdigest()[:12]


# ---------------------------------------------------------------- events

FRICTION_KINDS = ("correction", "interrupt", "tool_error", "repeated_error")
INTERRUPT_MARK = "[Request interrupted by user"


def events_path(cwd: str | None) -> Path:
    return store_for("project", cwd) / "events.jsonl"


LOG_GITIGNORE = "# self-evolve: raw logs stay local (may contain prompt text)\nevents.jsonl\nstate.json\n"


# Redact before anything touches disk (idea from johantor/brain, Apache-2.0).
_SCRUB = [
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", "<secret>"),
    (r"_\|WARNING:-DO-NOT-SHARE-THIS\S*", "<secret>"),
    (r"\b(?:gh[pousr]|github_pat)_[A-Za-z0-9_]{20,}", "<secret>"),
    (r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}", "<secret>"),
    (r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", "<secret>"),
    (r"\bxox[abprs]-[A-Za-z0-9-]{10,}", "<secret>"),
    (r"\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}", "<secret>"),
    (r"(?i)\b(password|passwd|secret|token|api[_-]?key|access[_-]?key|x-api-key)(\s*[:=]\s*)\S+", r"\1\2<secret>"),
    (r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "<email>"),
]
_SCRUB_RES = [(re.compile(p), r) for p, r in _SCRUB]


def scrub(text):
    """Strip secrets and e-mail addresses from captured text."""
    if not isinstance(text, str):
        return text
    for rx, rep in _SCRUB_RES:
        text = rx.sub(rep, text)
    return text


_LAST_TS = 0.0


def event_ts() -> float:
    """now(), but never the same twice in one process.

    An event's ts is its id (label_events looks events up by it). Windows' clock
    can return the same time.time() for two calls in a row, which made two
    events share one id."""
    global _LAST_TS
    t = now()
    if t <= _LAST_TS:
        t = _LAST_TS + 1e-6
    _LAST_TS = t
    return t


def log_event(cwd: str | None, kind: str, **data) -> dict:
    data = {k: scrub(v) for k, v in data.items()}
    rec = {"ts": event_ts(), "kind": kind, **data}
    path = events_path(cwd)
    append_jsonl(path, rec)
    gi = path.parent / ".gitignore"
    if not gi.exists():  # never let raw logs get committed by accident
        gi.write_text(LOG_GITIGNORE, encoding="utf-8")
    return rec


def pending_events(cwd: str | None) -> list[dict]:
    store = store_for("project", cwd)
    state = load_json(store / "state.json", {})
    since = state.get("last_learn_ts", 0)
    return [e for e in read_jsonl(store / "events.jsonl") if e.get("ts", 0) > since]


def mark_learned(cwd: str | None) -> None:
    store = store_for("project", cwd)
    state = load_json(store / "state.json", {})
    state["last_learn_ts"] = now()
    save_json(store / "state.json", state)


# ---------------------------------------------------------------- proposals


def proposals_path() -> Path:
    # One queue in the global store; each proposal carries its absolute target.
    return global_home() / "proposals.json"


def add_proposal(target: str, content: str, kind: str, scope: str, reason: str,
                 mode: str = "write", source: str = "learner") -> dict:
    """mode: write (replace file) | append (add to end of file).
    source: learner (made from your own sessions) | import (someone else's pack/team)."""
    if kind not in {"preference", "rule", "skill", "claude_md", "critic"}:
        raise ValueError(f"bad kind {kind}")
    if mode not in {"write", "append"}:
        raise ValueError(f"bad mode {mode}")
    pid = hashlib.sha1(f"{target}{content}{time.time_ns()}{os.getpid()}{os.urandom(4).hex()}"
                       .encode()).hexdigest()[:8]
    rec = {"id": pid, "target": str(Path(target).expanduser().resolve()), "content": content,
           "kind": kind, "scope": scope, "reason": reason, "mode": mode,
           "status": "pending", "created": now(), "source": source, "base_sha": _file_sha(Path(target).expanduser())}
    with locked(proposals_path()):
        props = load_json(proposals_path(), [])
        props.append(rec)
        save_json(proposals_path(), props)
    return rec


def _file_sha(path: Path) -> str:
    try:
        return hashlib.sha1(path.read_bytes()).hexdigest()
    except OSError:
        return ""  # file doesn't exist yet


class StaleProposal(Exception):
    """Target file changed after the proposal was made; a write would wipe those edits."""


def is_stale(p: dict) -> bool:
    """True if the target changed since proposing AND applying would overwrite it (write mode)."""
    return (p.get("mode") == "write" and "base_sha" in p
            and _file_sha(Path(p["target"])) != p["base_sha"])


def list_proposals(status: str | None = "pending") -> list[dict]:
    props = load_json(proposals_path(), [])
    return [p for p in props if status is None or p["status"] == status]


def _new_text(p: dict) -> str:
    target = Path(p["target"])
    old = target.read_text(encoding="utf-8") if target.exists() else ""
    if p["mode"] == "append":
        sep = "" if not old or old.endswith("\n") else "\n"
        return old + sep + p["content"].rstrip("\n") + "\n"
    return p["content"] if p["content"].endswith("\n") else p["content"] + "\n"


def proposal_diff(p: dict) -> str:
    target = Path(p["target"])
    old = target.read_text(encoding="utf-8") if target.exists() else ""
    return "".join(difflib.unified_diff(
        old.splitlines(True), _new_text(p).splitlines(True),
        fromfile=f"a/{target.name}" if old else "/dev/null", tofile=f"b/{target.name}"))


def _set_status(pid: str, status: str, **extra) -> dict:
    with locked(proposals_path()):
        props = load_json(proposals_path(), [])
        for p in props:
            if p["id"] == pid:
                p["status"] = status
                p.update(extra)
                save_json(proposals_path(), props)
                return p
    raise KeyError(pid)


def apply_proposal(pid: str, force: bool = False) -> dict:
    """Snapshot target, write it, record in ledger. Only call after user said yes.

    Refuses (StaleProposal) when the target was edited after the proposal was made
    and this write would wipe those edits, unless force=True (user re-approved the
    diff against the CURRENT file)."""
    with locked(proposals_path()):
        p = next((x for x in list_proposals("pending") if x["id"] == pid), None)
        if not p:
            raise KeyError(f"no pending proposal {pid}")
        if is_stale(p) and not force:
            raise StaleProposal(f"{Path(p['target']).name} changed after proposal {pid} was made; "
                                "applying would overwrite those edits. Re-check the diff, then use --force.")
        snap = snapshot([p["target"]], label=f"apply {pid} ({p['kind']})")
        target = Path(p["target"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(_new_text(p), encoding="utf-8")
        append_jsonl(global_home() / "ledger.jsonl",
                     {"ts": now(), "action": "apply", "id": pid, "target": p["target"],
                      "kind": p["kind"], "snapshot": snap})
        if p["kind"] == "skill":
            register_skill(target)
        return _set_status(pid, "applied", snapshot=snap, applied=now())


def reject_proposal(pid: str, why: str = "") -> dict:
    append_jsonl(global_home() / "ledger.jsonl",
                 {"ts": now(), "action": "reject", "id": pid, "why": why})
    return _set_status(pid, "rejected", why=why)


# ---------------------------------------------------------------- snapshots


def snapshots_dir() -> Path:
    return global_home() / "snapshots"


def snapshot(paths: list[str], label: str = "", protect: set[str] | None = None) -> str:
    """Save current content (or absence) of each path. Returns snapshot id."""
    sid = stamp()
    d = snapshots_dir() / sid
    d.mkdir(parents=True, exist_ok=True)
    files = []
    for i, raw in enumerate(paths):
        path = Path(raw).expanduser().resolve()
        entry = {"path": str(path), "existed": path.is_file()}
        if path.is_file():
            blob = f"{i}.blob"
            (d / blob).write_bytes(path.read_bytes())
            entry["blob"] = blob
        files.append(entry)
    save_json(d / "manifest.json", {"id": sid, "ts": now(), "label": label, "files": files})
    _prune((protect or set()) | {sid})
    return sid


def list_snapshots() -> list[dict]:
    d = snapshots_dir()
    if not d.exists():
        return []
    out = [load_json(m, {}) for m in sorted(d.glob("*/manifest.json"))]
    return [m for m in out if m]


def _prune(protect: set[str]) -> None:
    snaps = list_snapshots()
    extra = len(snaps) - MAX_SNAPSHOTS
    for m in snaps:
        if extra <= 0:
            break
        if m["id"] in protect:
            continue
        d = snapshots_dir() / m["id"]
        for f in d.iterdir():
            f.unlink()
        d.rmdir()
        extra -= 1


def undo(sid: str | None = None) -> dict:
    """Restore snapshot (default: newest). The restore itself is snapshotted first."""
    snaps = list_snapshots()
    if not snaps:
        raise LookupError("no snapshots")
    m = next((s for s in snaps if s["id"] == sid), None) if sid else snaps[-1]
    if not m:
        raise LookupError(f"no snapshot {sid}")
    before = snapshot([f["path"] for f in m["files"]], label=f"before undo of {m['id']}",
                      protect={m["id"]})
    d = snapshots_dir() / m["id"]
    for f in m["files"]:
        path = Path(f["path"])
        if f["existed"]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((d / f["blob"]).read_bytes())
        elif path.exists():
            path.unlink()
    append_jsonl(global_home() / "ledger.jsonl",
                 {"ts": now(), "action": "undo", "snapshot": m["id"], "redo_snapshot": before})
    return {"restored": m["id"], "label": m.get("label", ""), "redo_snapshot": before,
            "files": [f["path"] for f in m["files"]]}


# ---------------------------------------------------------------- skills / usage


def skills_registry() -> Path:
    return global_home() / "skills.json"


def register_skill(path: Path) -> None:
    with locked(skills_registry()):
        reg = load_json(skills_registry(), {})
        key = str(path.resolve())
        reg.setdefault(key, {"created": now(), "uses": 0, "helped": 0, "last_used": None,
                             "state": "active"})
        save_json(skills_registry(), reg)


def record_skill_use(path: str, helped: bool | None = None) -> None:
    with locked(skills_registry()):
        reg = load_json(skills_registry(), {})
        key = str(Path(path).resolve())
        r = reg.setdefault(key, {"created": now(), "uses": 0, "helped": 0, "last_used": None,
                                 "state": "active"})
        r["uses"] += 1
        r["last_used"] = now()
        if helped:
            r["helped"] += 1
        save_json(skills_registry(), reg)


def find_skill(name: str, cwd: str | None = None) -> Path | None:
    """Resolve a skill name (e.g. 'roblox-learned' or 'plugin:skill') to its SKILL.md."""
    short = name.split(":")[-1].strip()
    if not re.fullmatch(r"[\w.\-]+", short or ""):
        return None
    roots = []
    if cwd:
        roots.append(Path(cwd) / ".claude" / "skills")
    roots.append(Path.home() / ".claude" / "skills")
    for r in roots:
        f = r / short / "SKILL.md"
        if f.is_file():
            return f
    return None


def skill_uses_path() -> Path:
    return global_home() / "skill-uses.jsonl"


def log_skill_use(skill: Path, session: str | None, how: str) -> None:
    """Count a use now; whether it helped is decided later (see attribute_skill_uses)."""
    record_skill_use(str(skill))
    append_jsonl(skill_uses_path(), {"ts": now(), "skill": str(skill.resolve()),
                                     "session": session, "how": how, "outcome": None})


def attribute_skill_uses(session: str | None, outcome: str, window: float = 1200) -> int:
    """Settle open skill uses of a session.

    outcome 'hurt'   -> the user corrected Claude: uses in the last `window` s didn't help.
    outcome 'helped' -> session ended: remaining open uses get credit.
    Returns how many uses were settled."""
    path = skill_uses_path()
    with locked(path):
        rows = read_jsonl(path)
        t, settled = now(), []
        for r in rows:
            if r.get("outcome") is None and r.get("session") == session and \
                    (outcome == "helped" or t - r.get("ts", 0) <= window):
                r["outcome"] = outcome
                settled.append(r["skill"])
        if settled:
            rows = rows[-2000:]
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                            encoding="utf-8")
    if settled:
        with locked(skills_registry()):
            reg = load_json(skills_registry(), {})
            for sk in settled:
                rec = reg.setdefault(sk, {"created": t, "uses": 0, "helped": 0, "last_used": None,
                                          "state": "active"})
                rec[outcome] = rec.get(outcome, 0) + 1
            save_json(skills_registry(), reg)
    return len(settled)


def skill_scores(stale_days: int = 30) -> list[dict]:
    """score = helped/uses (Laplace-smoothed) with recency decay; flags stale."""
    reg = load_json(skills_registry(), {})
    out = []
    t = now()
    for path, r in reg.items():
        last = r.get("last_used") or r.get("created", t)
        age_days = (t - last) / 86400
        # helped vs hurt when we have outcomes, else helped/uses (Laplace-smoothed)
        settled = r.get("helped", 0) + r.get("hurt", 0)
        rate = ((r.get("helped", 0) + 1) / (settled + 2)) if settled else \
            (r.get("helped", 0) + 1) / (r.get("uses", 0) + 2)
        decay = 0.5 ** (age_days / stale_days)
        out.append({"path": path, "uses": r.get("uses", 0), "helped": r.get("helped", 0),
                    "hurt": r.get("hurt", 0),
                    "score": round(rate * decay * 100), "age_days": round(age_days, 1),
                    "stale": age_days > stale_days, "state": r.get("state", "active"),
                    "exists": Path(path).exists()})
    return sorted(out, key=lambda x: -x["score"])


def set_skill_state(path: str, state: str) -> None:
    with locked(skills_registry()):
        reg = load_json(skills_registry(), {})
        key = str(Path(path).resolve())
        if key in reg:
            reg[key]["state"] = state
            save_json(skills_registry(), reg)


# ---------------------------------------------------------------- stats


def _count_domains(ev: list[dict]) -> dict:
    out: dict[str, int] = {}
    for e in ev:
        if e.get("domain"):
            out[e["domain"]] = out.get(e["domain"], 0) + 1
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def stats(cwd: str | None, days: int = 7) -> dict:
    t = now() - days * 86400
    ev = [e for e in read_jsonl(events_path(cwd)) if e.get("ts", 0) >= t]
    if project_home(cwd):
        ev += [e for e in read_jsonl(global_home() / "events.jsonl") if e.get("ts", 0) >= t]
    by_kind: dict[str, int] = {}
    fps: dict[str, int] = {}
    for e in ev:
        by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + 1
        if e.get("fingerprint"):
            fps[e["fingerprint"]] = fps.get(e["fingerprint"], 0) + 1
    props = load_json(proposals_path(), [])
    recent = [p for p in props if p.get("created", 0) >= t]
    ledger = [l for l in read_jsonl(global_home() / "ledger.jsonl") if l.get("ts", 0) >= t]
    return {
        "days": days,
        "events": by_kind,
        "domains": _count_domains(ev),
        "repeated_errors": sum(1 for v in fps.values() if v > 1),
        "proposals": {s: sum(1 for p in recent if p["status"] == s)
                      for s in ("pending", "applied", "rejected")},
        "undos": sum(1 for l in ledger if l["action"] == "undo"),
        "pending_total": len([p for p in props if p["status"] == "pending"]),
        "skills": len(load_json(skills_registry(), {})),
        "snapshots": len(list_snapshots()),
        "critic": [e for e in read_jsonl(global_home() / "critic.jsonl") if e.get("ts", 0) >= t],
    }


# ---------------------------------------------------------------- backfill (past chats)


def transcripts_root() -> Path:
    env = os.environ.get("SELF_EVOLVE_TRANSCRIPTS")
    return Path(env) if env else Path.home() / ".claude" / "projects"


def _user_text(rec: dict) -> str:
    msg = rec.get("message") or {}
    c = msg.get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):  # skip tool_result blocks, keep typed text
        return "\n".join(b.get("text", "") for b in c
                         if isinstance(b, dict) and b.get("type") == "text")
    return ""


def backfill(days: int = 30, cwd_filter: str | None = None) -> dict:
    """Scan past Claude Code transcripts (~/.claude/projects/*/*.jsonl) for
    corrections and tool errors, so learning from chats before install carries over.
    Idempotent: remembers which (session, uuid) pairs were already imported."""
    root = transcripts_root()
    seen_p = global_home() / "backfill_seen.json"
    seen = set(load_json(seen_p, []))
    cutoff = now() - days * 86400
    added = {"correction": 0, "tool_error": 0, "files": 0}
    for f in sorted(root.glob("*/*.jsonl")) if root.exists() else []:
        if f.stat().st_mtime < cutoff:
            continue
        added["files"] += 1
        for rec in read_jsonl(f):
            if rec.get("type") != "user" or rec.get("isSidechain") or rec.get("isMeta"):
                continue
            key = f"{rec.get('sessionId')}:{rec.get('uuid')}"
            if key in seen:
                continue
            cwd = rec.get("cwd")
            if cwd_filter and cwd != cwd_filter:
                continue
            text = _user_text(rec)
            content = (rec.get("message") or {}).get("content")
            if text.startswith(INTERRUPT_MARK):
                log_event(cwd, "interrupt", session=rec.get("sessionId"), source="backfill")
                added["interrupt"] = added.get("interrupt", 0) + 1
                seen.add(key)
                continue
            if text and not text.lstrip().startswith(("/", "<")):
                core_hit = detect_friction(text)
                if core_hit:
                    log_event(cwd, "correction", session=rec.get("sessionId"),
                              text=text[:1000], source="backfill", **core_hit)
                    added["correction"] += 1
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                        err = b.get("content")
                        err = err if isinstance(err, str) else json.dumps(err)[:800]
                        log_event(cwd, "tool_error", session=rec.get("sessionId"),
                                  error=err[:800], fingerprint=fingerprint(err),
                                  domain=detect_domain(err), source="backfill")
                        added["tool_error"] += 1
            seen.add(key)
    save_json(seen_p, sorted(seen))
    return added


# ---------------------------------------------------------------- insights ("what to improve next")


def insights(cwd: str | None, days: int = 14) -> dict:
    """Cheap, deterministic signals the advisor agent reasons over."""
    t = now() - days * 86400
    ev = [e for e in read_jsonl(events_path(cwd)) if e.get("ts", 0) >= t]
    # repeated errors that still happen = no rule fixed them yet
    fp: dict[str, dict] = {}
    for e in ev:
        if e.get("fingerprint"):
            r = fp.setdefault(e["fingerprint"], {"count": 0, "sample": "", "tool": e.get("tool"),
                                                 "last": 0, "domain": None})
            r["count"] += 1
            r["sample"] = (e.get("error") or "")[:200]
            r["last"] = max(r["last"], e["ts"])
            r["domain"] = r["domain"] or e.get("domain")
    applied_ts = max([p.get("applied", 0) for p in load_json(proposals_path(), [])
                      if p["status"] == "applied"] or [0])
    still_failing = sorted(
        [{"fingerprint": k, **v, "after_last_apply": v["last"] > applied_ts}
         for k, v in fp.items() if v["count"] >= 2], key=lambda x: -x["count"])[:10]
    # correction categories trend
    cats: dict[str, int] = {}
    for e in ev:
        if e["kind"] == "correction":
            for c in e.get("categories", []):
                cats[c] = cats.get(c, 0) + 1
    # critic: weakest dimensions
    crit = [c for c in read_jsonl(global_home() / "critic.jsonl") if c.get("ts", 0) >= t]
    dims: dict[str, list] = {}
    for c in crit:
        try:
            sc = json.loads(c.get("details") or "{}").get("scores", {})
        except (json.JSONDecodeError, AttributeError):
            sc = {}
        for k, v in sc.items():
            if isinstance(v, (int, float)):
                dims.setdefault(k, []).append(v)
    weakest = sorted(({"dimension": k, "avg": round(sum(v) / len(v), 1), "n": len(v)}
                      for k, v in dims.items()), key=lambda x: x["avg"])[:3]
    rejected = [{"kind": p["kind"], "why": p.get("why", ""), "reason": p["reason"][:120]}
                for p in load_json(proposals_path(), [])
                if p["status"] == "rejected" and p.get("created", 0) >= t]
    forgotten = [p["reason"][len("forget:"):].strip()[:120] for p in load_json(proposals_path(), [])
                 if p["status"] == "applied" and p["reason"].startswith("forget:")]
    scores = skill_scores()
    return {
        "days": days,
        "friction_total": sum(1 for e in ev if e["kind"] in FRICTION_KINDS),
        "domains": _count_domains(ev),
        "still_failing": still_failing,
        "correction_categories": dict(sorted(cats.items(), key=lambda x: -x[1])),
        "critic_avg": round(sum(c["score"] for c in crit) / len(crit), 1) if crit else None,
        "critic_weakest": weakest,
        "detector_on_your_messages": personal_accuracy(),
        "critic_lessons": [c["lesson"] for c in crit[-5:] if c.get("lesson")],
        "rejected_recently": rejected[-10:],
        "forgotten": forgotten[-30:],
        "unused_skills": [s["path"] for s in scores if s["uses"] == 0 and s["age_days"] > 7][:10],
        "pending_proposals": len(list_proposals("pending")),
        "unprocessed_events": len(pending_events(cwd)),
        "last_next": (global_home() / "next.md").read_text(encoding="utf-8")[:1500]
        if (global_home() / "next.md").exists() else "",
    }


# ---------------------------------------------------------------- doctor


def doctor(cwd: str | None, plugin_root: str | None = None) -> list[dict]:
    """Health checks. Each: {check, ok, detail}."""
    import sys
    import tempfile
    out = []

    def add(check: str, ok: bool, detail: str = "") -> None:
        out.append({"check": check, "ok": bool(ok), "detail": detail})

    add("python >= 3.8", sys.version_info >= (3, 8), sys.version.split()[0])
    if os.name == "nt":
        import shutil
        add("Git Bash (Windows hooks need it)", bool(shutil.which("bash") or shutil.which("sh")),
            "found" if (shutil.which("bash") or shutil.which("sh")) else
            "not found: hooks would run in PowerShell and can't start. Install Git for Windows")
    for label, d in (("global store writable", global_home()),
                     ("project store writable", project_home(cwd))):
        if d is None:
            add(label, True, "no project (home or root dir)")
            continue
        try:
            d.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=d):
                pass
            add(label, True, str(d))
        except OSError as e:
            add(label, False, f"{d}: {e}")
    root = Path(plugin_root or Path(__file__).resolve().parents[1])
    hj = root / "hooks" / "hooks.json"
    try:
        events = sorted(json.loads(hj.read_text(encoding="utf-8"))["hooks"])
        add("hooks.json valid", True, ", ".join(events))
    except (OSError, json.JSONDecodeError, KeyError) as e:
        add("hooks.json valid", False, str(e))
    bad = []
    for name in ("proposals.json", "skills.json"):
        p = global_home() / name
        if p.exists():
            try:
                json.loads(p.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                bad.append(name)
    add("data files readable", not bad, ", ".join(bad) or "ok")
    ev = read_jsonl(events_path(cwd))
    last = max((e.get("ts", 0) for e in ev), default=0)
    add("hooks capturing", True,
        f"{len(ev)} events, last {round((now() - last) / 3600, 1)} h ago" if last else
        "no events yet (normal right after install)")
    add("capture enabled", not os.environ.get("SELF_EVOLVE_DISABLE"),
        "SELF_EVOLVE_DISABLE is set" if os.environ.get("SELF_EVOLVE_DISABLE") else "on")
    return out


# ---------------------------------------------------------------- crash reports (opt-in, to the plugin creator)

REPORT_REPO = "darealKin/Self-improving-claude"


def errors_path() -> Path:
    return global_home() / "plugin-errors.jsonl"


def _scrub(text: str) -> str:
    """Remove anything personal: home paths, user names, emails, long tokens."""
    t = str(text)
    home = str(Path.home())
    if home and home != "/":
        t = t.replace(home, "~")
    t = re.sub(r"(/Users/|/home/|C:\\\\Users\\\\|C:\\Users\\)[^/\\\s]+", r"\1<user>", t)
    t = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", t)
    t = re.sub(r"\b[A-Za-z0-9_\-]{32,}\b", "<redacted>", t)
    return t[:600]


def record_plugin_error(where: str, exc: BaseException) -> None:
    """Log a crash INSIDE the plugin. Only the plugin's own stack frames are kept."""
    import platform
    import traceback
    frames = [f"{Path(f.filename).name}:{f.lineno} in {f.name}"
              for f in traceback.extract_tb(exc.__traceback__)
              if Path(f.filename).resolve().parent == Path(__file__).resolve().parent]
    rec = {"ts": now(), "where": where, "error": type(exc).__name__,
           "message": _scrub(exc), "frames": frames[-6:], "version": VERSION,
           "os": platform.system(), "python": platform.python_version()}
    rec["fingerprint"] = fingerprint(f"{where}:{rec['error']}:{'|'.join(frames[-2:])}")
    append_jsonl(errors_path(), rec)


def unreported_errors() -> list[dict]:
    state = load_json(global_home() / "state.json", {})
    since = state.get("last_report_ts", 0)
    return [e for e in read_jsonl(errors_path()) if e.get("ts", 0) > since]


def build_report() -> dict:
    """Group unreported errors into one GitHub issue. Nothing is sent from here."""
    from urllib.parse import quote
    errs = unreported_errors()
    groups: dict[str, dict] = {}
    for e in errs:
        g = groups.setdefault(e["fingerprint"], {**e, "count": 0})
        g["count"] += 1
    body = ["<!-- auto-generated by /evolve:report; contains no prompts, code or file contents -->",
            f"**Version:** {VERSION}", ""]
    for g in groups.values():
        body += [f"### `{g['error']}` in `{g['where']}` ×{g['count']}",
                 f"- message: `{g['message']}`",
                 f"- frames: {' → '.join(g['frames']) or '(none)'}",
                 f"- os/python: {g['os']} / {g['python']}",
                 f"- fingerprint: `{g['fingerprint']}`", ""]
    body_s = "\n".join(body)
    first = next(iter(groups.values()), None)
    title = (f"[auto-report] {first['error']} in {first['where']}" +
             (f" (+{len(groups) - 1} more)" if len(groups) > 1 else "")) if first else ""
    url = (f"https://github.com/{REPORT_REPO}/issues/new?labels=auto-report"
           f"&title={quote(title)}&body={quote(body_s[:6000])}") if first else ""
    return {"count": len(errs), "groups": len(groups), "title": title, "body": body_s, "url": url}


def mark_reported() -> None:
    p = global_home() / "state.json"
    state = load_json(p, {})
    state["last_report_ts"] = now()
    save_json(p, state)


# ---------------------------------------------------------------- update check (once a day, in background)

UPDATE_URL = f"https://raw.githubusercontent.com/{REPORT_REPO}/main/.claude-plugin/plugin.json"
CHANGELOG_URL = f"https://raw.githubusercontent.com/{REPORT_REPO}/main/CHANGELOG.md"
UPDATE_EVERY = 86400


def _vtuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:3])


def update_file() -> Path:
    return global_home() / "update.json"


def update_check_due() -> bool:
    if os.environ.get("SELF_EVOLVE_NO_UPDATE_CHECK"):
        return False
    return now() - load_json(update_file(), {}).get("checked", 0) > UPDATE_EVERY


def check_for_update(timeout: float = 5.0) -> dict:
    """Fetch latest version + its changelog section. Only sends a plain GET to GitHub."""
    from urllib.request import Request, urlopen
    info = load_json(update_file(), {})
    info["checked"] = now()
    try:
        req = Request(UPDATE_URL, headers={"User-Agent": "self-evolve-update-check"})
        with urlopen(req, timeout=timeout) as r:
            latest = json.loads(r.read().decode("utf-8")).get("version", "")
        notes = ""
        if _vtuple(latest) > _vtuple(VERSION):
            req = Request(CHANGELOG_URL, headers={"User-Agent": "self-evolve-update-check"})
            with urlopen(req, timeout=timeout) as r:
                notes = changelog_since(r.read().decode("utf-8"), VERSION)
        info.update(latest=latest, notes=notes[:1500], error=None)
    except Exception as e:  # offline etc: try again next day
        info["error"] = type(e).__name__
    save_json(update_file(), info)
    return info


def changelog_since(text: str, current: str) -> str:
    """Bullet lines from changelog sections newer than current version."""
    out, keep = [], False
    for line in text.splitlines():
        m = re.match(r"##\s*\[(\d+\.\d+\.\d+)\]", line)
        if m:
            keep = _vtuple(m.group(1)) > _vtuple(current)
            if keep:
                out.append(f"v{m.group(1)}:")
            continue
        if keep and line.strip().startswith("- "):
            out.append("  " + line.strip()[:160])
    return "\n".join(out[:15])


def update_notice() -> str:
    """Message for SessionStart if a newer version is known, else ''."""
    info = load_json(update_file(), {})
    latest = info.get("latest", "")
    if not latest or _vtuple(latest) <= _vtuple(VERSION):
        return ""
    if info.get("dismissed") == latest:
        return ""
    msg = (f"self-evolve update available: v{VERSION} → v{latest}. Tell the user once, briefly: "
           f"update with `/plugin marketplace update evolve` then restart (or turn on auto-update in /plugin → Marketplaces).")
    if info.get("notes"):
        msg += f"\nWhat's new:\n{info['notes']}"
    return msg


# ---------------------------------------------------------------- export / import skill packs


def exportable_files(cwd: str | None, include_global: bool = True) -> list[tuple[Path, str]]:
    """(source, path-inside-pack) for learned skills, rules and learnings."""
    out: list[tuple[Path, str]] = []
    bases = []
    if include_global:
        bases.append(("global", Path.home() / ".claude", global_home()))
    ph = project_home(cwd)
    if ph:
        bases.append(("project", Path(cwd) / ".claude", ph))
    for scope, claude_dir, store in bases:
        for f in sorted((claude_dir / "skills").glob("*-learned/**/*.md")):
            if f.is_file():
                out.append((f, f"{scope}/skills/{f.relative_to(claude_dir / 'skills').as_posix()}"))
        for f in sorted((claude_dir / "rules").glob("*.md")):
            out.append((f, f"{scope}/rules/{f.name}"))
        if (store / "learnings.md").is_file():
            out.append((store / "learnings.md", f"{scope}/learnings.md"))
    return out


SECRET_PATTERNS = [
    ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("GitHub token", r"\b(ghp|gho|ghu|ghs|github_pat)_[A-Za-z0-9_]{20,}"),
    ("Anthropic/OpenAI key", r"\bsk-(ant-)?[A-Za-z0-9_\-]{20,}"),
    ("AWS key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("Roblox cookie", r"_\|WARNING:-DO-NOT-SHARE-THIS"),
    ("Roblox Open Cloud key", r"\b(x-api-key|ROBLOX_API_KEY|OPEN_CLOUD_KEY)\s*[:=]\s*\S{20,}"),
    ("generic secret", r"(?i)\b(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-/+=]{16,}"),
]
_SECRET_RES = [(n, re.compile(p)) for n, p in SECRET_PATTERNS]


def scan_secrets(text: str) -> list[str]:
    """Names of secret kinds found in text (empty = clean)."""
    return [name for name, rx in _SECRET_RES if rx.search(text)]


class SecretFound(Exception):
    pass


def export_pack(dest: str, cwd: str | None, name: str = "evolve-pack",
                include_global: bool = True) -> dict:
    """Write <dest>/<name>.zip with learned skills/rules/learnings + manifest.json.
    Refuses (SecretFound) if any file looks like it contains a secret."""
    import zipfile
    files = exportable_files(cwd, include_global)
    problems = []
    for src, arc in files:
        hits = scan_secrets(src.read_text(encoding="utf-8", errors="replace"))
        if hits:
            problems.append(f"{arc}: {', '.join(hits)}")
    if problems:
        raise SecretFound("refusing to export, possible secrets in: " + "; ".join(problems))
    out = Path(dest).expanduser().resolve() / f"{name}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    manifest = {"format": "self-evolve-pack/1", "name": name, "version": VERSION,
                "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "files": [arc for _, arc in files]}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, indent=2))
        for src, arc in files:
            z.write(src, arc)
    return {"zip": str(out), "files": len(files), "manifest": manifest}


class _DirPack:
    """Read an unpacked pack folder (e.g. a team git repo) like a ZipFile."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def read(self, arc: str) -> bytes:
        p = (self.root / arc).resolve()
        if self.root not in p.parents or not p.is_file():
            raise KeyError(arc)
        return p.read_bytes()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def import_pack(zip_path: str, cwd: str | None, scope: str = "project") -> dict:
    """Queue every file of a pack as a PROPOSAL (nothing is written until approved).

    scope: where the pack lands — 'project' (this repo's .claude) or 'global' (~/.claude).
    Rejects packs with unsafe paths (zip-slip), non-text files or secrets."""
    import zipfile
    if scope == "project" and not project_home(cwd):
        raise ValueError("no project here; use scope=global")
    base = (Path(cwd) / ".claude") if scope == "project" else Path.home() / ".claude"
    store = store_for(scope, cwd)
    queued, skipped = [], []
    src = Path(zip_path)
    z = zipfile.ZipFile(src) if src.is_file() else _DirPack(src)
    with z:
        try:
            manifest = json.loads(z.read("manifest.json"))
        except KeyError:
            raise ValueError("not a self-evolve pack (no manifest.json)")
        if not str(manifest.get("format", "")).startswith("self-evolve-pack/"):
            raise ValueError("unknown pack format")
        for arc in manifest.get("files", []):
            parts = arc.split("/")
            if ".." in parts or arc.startswith("/") or "\\" in arc or len(parts) < 2 \
                    or parts[0] not in ("global", "project"):
                skipped.append(f"{arc}: unsafe path")
                continue
            if not arc.endswith(".md"):
                skipped.append(f"{arc}: only .md files are imported (no scripts or binaries)")
                continue
            try:
                text = z.read(arc).decode("utf-8").replace("\r\n", "\n")  # Windows line endings
            except (KeyError, UnicodeDecodeError):
                skipped.append(f"{arc}: missing or not text")
                continue
            if scan_secrets(text):
                skipped.append(f"{arc}: looks like it contains a secret")
                continue
            rest = parts[1:]
            reason = f"import pack '{manifest.get('name', '?')}' ({arc})"
            if rest == ["learnings.md"]:
                target = store / "learnings.md"
                have = target.read_text(encoding="utf-8") if target.exists() else ""
                new = [l for l in text.splitlines() if l.strip() and l not in have]
                if not new:
                    skipped.append(f"{arc}: nothing new")
                    continue
                p = add_proposal(str(target), "\n".join(new), "preference", scope, reason, mode="append",
                                 source="import")
            elif rest[0] in ("skills", "rules") and len(rest) >= 2:
                target = base.joinpath(*rest)
                if target.exists() and target.read_text(encoding="utf-8") == text:
                    skipped.append(f"{arc}: already identical")
                    continue
                kind = "skill" if rest[0] == "skills" else "rule"
                p = add_proposal(str(target), text, kind, scope, reason, source="import")
            else:
                skipped.append(f"{arc}: unknown location")
                continue
            queued.append(p["id"])
    return {"queued": queued, "skipped": skipped, "pack": manifest.get("name")}


# ---------------------------------------------------------------- dashboard data


def dashboard_data(cwd: str | None, days: int = 14) -> dict:
    """Everything the HTML dashboard shows. Pure data, no rendering."""
    t0 = now() - days * 86400
    ev = [e for e in read_jsonl(events_path(cwd)) if e.get("ts", 0) >= t0]
    friction = [e for e in ev if e["kind"] in FRICTION_KINDS]
    per_day: dict[str, int] = {}
    for i in range(days):
        per_day[time.strftime("%Y-%m-%d", time.localtime(now() - (days - 1 - i) * 86400))] = 0
    for e in friction:
        d = time.strftime("%Y-%m-%d", time.localtime(e["ts"]))
        if d in per_day:
            per_day[d] += 1
    by_kind: dict[str, int] = {}
    for e in friction:
        by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + 1
    props = load_json(proposals_path(), [])
    crit = [c for c in read_jsonl(global_home() / "critic.jsonl") if c.get("ts", 0) >= t0]
    return {
        "days": days,
        "generated": time.strftime("%Y-%m-%d %H:%M"),
        "version": VERSION,
        "friction_total": len(friction),
        "per_day": [{"day": k, "count": v} for k, v in per_day.items()],
        "by_kind": sorted(({"kind": k, "count": v} for k, v in by_kind.items()), key=lambda x: -x["count"]),
        "domains": _count_domains(ev),
        "proposals": {s: sum(1 for p in props if p["status"] == s) for s in ("pending", "applied", "rejected")},
        "skills": [{"name": Path(s["path"]).parent.name, **{k: s[k] for k in ("uses", "helped", "hurt", "score", "stale")}}
                   for s in skill_scores()][:12],
        "critic_avg": round(sum(c["score"] for c in crit) / len(crit), 1) if crit else None,
        "critic_n": len(crit),
        "lessons": [{k: x[k] for k in ("id", "text", "cites", "repeats")} for x in lesson_usage(cwd)][:30],
        "similar": len(similar_lessons(cwd)),
    }


# ---------------------------------------------------------------- data flywheel: your own labels


def personal_eval_path() -> Path:
    return global_home() / "friction_personal.jsonl"


def label_events(cwd: str | None, verdicts: dict[str, bool]) -> int:
    """Store the learner's verdict on captured corrections as labeled examples.

    verdicts: {str(event ts): True (real correction) | False (false alarm)}.
    The text stays on this machine; it measures the detector on YOUR messages."""
    by_ts = {str(e.get("ts")): e for e in read_jsonl(events_path(cwd)) if e.get("kind") == "correction"}
    have = {r["text"] for r in read_jsonl(personal_eval_path())}
    n = 0
    for ts, ok in verdicts.items():
        e = by_ts.get(str(ts))
        if e and e.get("text") and e["text"] not in have:
            append_jsonl(personal_eval_path(), {"text": e["text"], "friction": bool(ok), "ts": now()})
            have.add(e["text"])
            n += 1
    return n


def personal_accuracy() -> dict | None:
    """Precision of the detector on messages it flagged (we only see flagged ones)."""
    rows = read_jsonl(personal_eval_path())
    if not rows:
        return None
    real = sum(1 for r in rows if r["friction"])
    return {"labeled": len(rows), "real": real, "false_alarms": len(rows) - real,
            "precision": round(real / len(rows), 3)}


# ---------------------------------------------------------------- team mode (shared folder / git repo)


def _member_slug(member: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", member.lower()).strip("-")[:40]
    if not slug:
        raise ValueError("member name needed (letters/numbers)")
    return slug


def team_publish(team_dir: str, cwd: str | None, member: str) -> dict:
    """Write this project's learnings into <team_dir>/members/<member>/ as a pack folder.
    Project learnings only: personal global preferences are never shared by team mode."""
    files = exportable_files(cwd, include_global=False)
    bad = [f"{arc}: {', '.join(h)}" for src, arc in files
           if (h := scan_secrets(src.read_text(encoding="utf-8", errors="replace")))]
    if bad:
        raise SecretFound("refusing to publish, possible secrets in: " + "; ".join(bad))
    dest = Path(team_dir).expanduser().resolve() / "members" / _member_slug(member)
    if dest.exists():
        for old in sorted(dest.rglob("*"), reverse=True):
            old.unlink() if old.is_file() else old.rmdir()
    dest.mkdir(parents=True, exist_ok=True)
    for src, arc in files:
        out = dest / arc
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(src.read_bytes())
    manifest = {"format": "self-evolve-pack/1", "name": f"team:{_member_slug(member)}",
                "version": VERSION, "files": [arc for _, arc in files]}
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {"published": len(files), "to": str(dest)}


def team_pull(team_dir: str, cwd: str | None, member: str) -> dict:
    """Queue every OTHER member's learnings as proposals for this project (approval needed)."""
    me = _member_slug(member)
    root = Path(team_dir).expanduser().resolve() / "members"
    out = {"queued": [], "skipped": [], "members": []}
    if not root.is_dir():
        return out
    for d in sorted(p for p in root.iterdir() if p.is_dir() and p.name != me):
        try:
            r = import_pack(str(d), cwd, "project")
        except ValueError as e:
            out["skipped"].append(f"{d.name}: {e}")
            continue
        out["members"].append(d.name)
        out["queued"] += r["queued"]
        out["skipped"] += [f"{d.name}/{s}" for s in r["skipped"]]
    return out


# ---------- settings ----------
SETTINGS_DEFAULTS = {"auto": False}


def get_settings() -> dict:
    return {**SETTINGS_DEFAULTS, **load_json(global_home() / "settings.json", {})}


def set_setting(key: str, value) -> dict:
    if key not in SETTINGS_DEFAULTS:
        raise ValueError(f"unknown setting: {key}")
    with locked(global_home() / "settings.json"):
        s = load_json(global_home() / "settings.json", {})
        s[key] = value
        save_json(global_home() / "settings.json", s)
    return get_settings()


AUTO_GUIDE = """[self-evolve auto mode is ON]
The user lets you run self-evolve commands on your own judgement, without asking first:
- /evolve:learn after a correction streak or when friction piles up (it only writes PROPOSALS).
- /evolve:critic after finishing a big or risky task.
- /evolve:review about once a week, or when skills look bloated or conflicting.
- /evolve:next after a session that had a lot of friction.
Your own learnings are applied automatically at the end of each turn (the user turned that on);
imported/team ones still need their yes. Never reject or undo without asking. Keep it short: say in one line what you ran and why. Don't interrupt urgent work for it."""


# ---------- lesson IDs + citations (idea from johantor/brain, Apache-2.0) ----------
# Bullets in learnings.md get stable IDs: G<n> global, P<n> project. Claude cites
# "(G3)" when a lesson changes what it does; citations show which lessons earn their keep.
_BULLET = re.compile(r"^(\s*[-*]\s+)(\[([GP])(\d+)\]\s*)?(.*\S)\s*$")
CITE_RE = re.compile(r"\(([GP]\d+)\)")


def ensure_lesson_ids(path: Path, scope: str) -> str:
    """Give every top-level bullet an ID (in place). Returns the new text."""
    if not path.exists():
        return ""
    pre = "G" if scope == "global" else "P"
    with locked(path):
        text = path.read_text(encoding="utf-8")
        lines = text.split("\n")
        ids = [int(m.group(4)) for m in map(_BULLET.match, lines) if m and m.group(3) == pre]
        nxt = max(ids, default=0) + 1
        changed = False
        for i, ln in enumerate(lines):
            m = _BULLET.match(ln)
            if m and not m.group(2) and not ln.startswith((" ", "\t")):
                lines[i] = f"{m.group(1)}[{pre}{nxt}] {m.group(5)}"
                nxt += 1
                changed = True
        if changed:
            text = "\n".join(lines)
            path.write_text(text, encoding="utf-8")
    return text


def lessons(cwd: str | None) -> list[dict]:
    out = []
    for scope in ("global", "project"):
        if scope == "project" and not project_home(cwd):
            continue
        f = store_for(scope, cwd) / "learnings.md"
        if f.exists():
            for ln in f.read_text(encoding="utf-8").split("\n"):
                m = _BULLET.match(ln)
                if m and m.group(2):
                    out.append({"id": m.group(3) + m.group(4), "scope": scope, "text": m.group(5)})
    return out


def log_citations(text: str, session: str | None) -> list[str]:
    """Record lesson IDs cited in an assistant message (once per session per ID)."""
    ids = sorted(set(CITE_RE.findall(text or "")))
    if not ids:
        return []
    p = global_home() / "lesson-cites.jsonl"
    seen = {(r.get("id"), r.get("session")) for r in read_jsonl(p)} if session else set()
    new = [i for i in ids if (i, session) not in seen]
    for i in new:
        append_jsonl(p, {"ts": now(), "id": i, "session": session})
    return new


def lesson_usage(cwd: str | None) -> list[dict]:
    cites: dict[str, list] = {}
    for r in read_jsonl(global_home() / "lesson-cites.jsonl"):
        cites.setdefault(r.get("id"), []).append(r.get("ts", 0))
    reps: dict[str, int] = {}
    for r in read_jsonl(global_home() / "lesson-repeats.jsonl"):
        reps[r.get("id")] = reps.get(r.get("id"), 0) + 1
    out = []
    for les in lessons(cwd):
        ts = cites.get(les["id"], [])
        out.append({**les, "cites": len(ts), "last_cited": max(ts) if ts else None,
                    "repeats": reps.get(les["id"], 0)})
    return sorted(out, key=lambda x: -x["cites"])


def _words(t: str) -> set:
    return {w for w in re.findall(r"[a-z0-9_.]{3,}", t.lower())} - {"the", "and", "use", "for", "not", "with", "when", "don't", "dont"}


def similar_lessons(cwd: str | None, threshold: float = 0.5) -> list[dict]:
    """Pairs of lessons that probably say the same thing (word Jaccard)."""
    ls = lessons(cwd)
    out = []
    for i, a in enumerate(ls):
        wa = _words(a["text"])
        for b in ls[i + 1:]:
            wb = _words(b["text"])
            if wa and wb:
                j = len(wa & wb) / len(wa | wb)
                if j >= threshold:
                    out.append({"a": a["id"], "b": b["id"], "score": round(j, 2),
                                "a_text": a["text"], "b_text": b["text"]})
    return sorted(out, key=lambda x: -x["score"])


_STOPW = {"no", "nope", "wrong", "you", "i", "said", "told", "why", "did", "this", "that", "it", "again",
          "please", "pls", "just", "should", "have", "are", "was", "but", "its", "it's", "what"}


def match_lessons(text: str, cwd: str | None, min_shared: int = 2, min_cover: float = 0.5) -> list[str]:
    """IDs of lessons a correction seems to be about (the lesson already existed: a repeat)."""
    cw = _words(text) - _STOPW
    out = []
    for les in lessons(cwd):
        lw = _words(les["text"]) - _STOPW
        shared = cw & lw
        if lw and len(shared) >= min_shared and len(shared) / len(lw) >= min_cover:
            out.append(les["id"])
    return out


def log_repeats(text: str, cwd: str | None, session: str | None) -> list[str]:
    ids = match_lessons(text, cwd)
    for i in ids:
        append_jsonl(global_home() / "lesson-repeats.jsonl", {"ts": now(), "id": i, "session": session})
    return ids


def auto_apply() -> dict:
    """Auto mode: apply the user's OWN pending learnings. Imported/team proposals still need
    a manual yes (other people's text), and so do stale ones or ones that look like secrets.
    Everything applied is snapshotted, so /evolve:undo reverts it."""
    done, held = [], []
    for p in list_proposals("pending"):
        if p.get("source", "learner") != "learner":
            held.append({"id": p["id"], "why": "from someone else"})
        elif scan_secrets(p["content"]):
            held.append({"id": p["id"], "why": "looks like a secret"})
        else:
            try:
                apply_proposal(p["id"])
                done.append({"id": p["id"], "target": p["target"], "reason": p["reason"]})
            except StaleProposal:
                held.append({"id": p["id"], "why": "file changed since"})
            except (OSError, ValueError, KeyError) as e:
                held.append({"id": p["id"], "why": str(e)[:80]})
    return {"applied": done, "held": held}
