"""Check local Codex turn metadata for one known thread. No server attestation."""

import argparse
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import UUID


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def session_turns(home, thread, parent, agent_path):
    files = list((home / "sessions").glob(f"*/*/*/*-{thread}.jsonl"))
    require(len(files) == 1, "missing or ambiguous session")
    file = files[0]
    require(file.resolve() == file, "unexpected session link")
    turns = []
    own = False
    with file.open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            kind, data = record["type"], record["payload"]
            if kind == "session_meta":
                require(not own, "multiple session headers")
                if data["id"] != thread:
                    continue
                source = data.get("source")
                spawn = source.get("subagent", {}).get("thread_spawn") if isinstance(source, dict) else None
                if parent:
                    require(spawn and spawn.get("parent_thread_id") == parent
                            and spawn.get("agent_path") == agent_path, "worker lineage mismatch")
                else:
                    require(not spawn, "worker requires parent and agent path")
                own = True
            if not own:
                continue
            event = data["type"] if kind == "event_msg" else kind
            if event == "task_started":
                require(isinstance(data["turn_id"], str) and data["turn_id"], "invalid turn ID")
                turns.append({"turn": data["turn_id"], "root": data.get("root_turn_id")})
            elif turns and kind == "turn_context":
                turn = turns[-1]
                if data["turn_id"] != turn["turn"]:
                    turn["conflict"] = True
                    continue
                root = data.get("root_turn_id")
                if parent and (not isinstance(root, str) or not root or root == turn["turn"]
                               or root != turn["root"]):
                    turn["conflict"] = True
                    continue
                model, effort = data["model"], data.get("effort")
                require(isinstance(model, str) and model.strip(), "invalid model")
                require(effort is None or isinstance(effort, str), "invalid effort")
                if "model" in turn and turn["model"] != model:
                    turn["conflict"] = True
                if "effort" in turn and turn["effort"] != effort:
                    turn["effort_conflict"] = True
                turn.update(model=model, effort=effort)
            elif turns and "rerout" in event.lower():
                turns[-1]["reroute"] = True
    require(own and turns, "no own task start")
    return turns


def check_state(home, thread, parent, agent_path, turn):
    """Use optional SQLite state only to cross-check the latest session observation."""
    sources = []
    for path in home.glob("state_*.sqlite"):
        if path.is_symlink():
            continue
        try:
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
                db.row_factory = sqlite3.Row
                columns = {r[1] for r in db.execute("PRAGMA table_info(threads)")}
                if not {"id", "model"} <= columns:
                    continue
                fields = ["model"] + [k for k in ("agent_path", "reasoning_effort") if k in columns]
                rows = db.execute(f"SELECT {','.join(fields)} FROM threads WHERE id=?", (thread,)).fetchall()
                if not rows:
                    continue
                require(len(rows) == 1, "ambiguous thread state")
                state = dict(rows[0])
                require(state["model"] in (None, turn["model"]), "session/state model conflict")
                if parent:
                    require(state.get("agent_path") in (None, agent_path), "state path conflict")
                    edges = {r[1] for r in db.execute("PRAGMA table_info(thread_spawn_edges)")}
                    if {"parent_thread_id", "child_thread_id"} <= edges:
                        parents = db.execute("SELECT parent_thread_id FROM thread_spawn_edges "
                                             "WHERE child_thread_id=?", (thread,))
                        require(all(row[0] == parent for row in parents), "state parent conflict")
                effort = state.get("reasoning_effort")
                if effort and turn["effort"] and effort != turn["effort"]:
                    turn["effort_conflict"] = True
                sources.append(path.name)
        except sqlite3.Error:
            continue
    return sources


def verify(home, thread, requested=None, parent=None, agent_path=None, from_turn=None):
    result = {"thread": thread, "requested": requested, "observed": None, "effort": None,
              "status": "NOT_REQUESTED" if requested is None else "UNVERIFIED"}
    try:
        require(requested is None or requested.strip(), "empty request")
        require(str(UUID(thread)) == thread, "expected canonical thread UUID")
        require(bool(parent) == bool(agent_path), "supply both parent and agent path")
        turns = session_turns(home, thread, parent, agent_path)
        if from_turn is not None:
            ids = [t["turn"] for t in turns]
            require(ids.count(from_turn) == 1, "missing or ambiguous initial turn")
            turns = turns[ids.index(from_turn):]
        else:
            turns = turns[-1:]
        latest = turns[-1]
        result.update(turn=latest["turn"], source="session turn_context")
        require(all("model" in t for t in turns), "missing own turn context")
        require(not any(t.get("conflict") for t in turns), "conflicting turn contexts")
        result["models"] = [t["model"] for t in turns]
        require(not any(t.get("reroute") for t in turns), "reroute event requires review")
        result["state_sources"] = check_state(home, thread, parent, agent_path, latest)
        result["efforts"] = [t["effort"] for t in turns]
        if any(t.get("effort_conflict") for t in turns):
            result["effort_issue"] = "conflicting effort evidence"
        if not latest.get("effort_conflict"):
            result["effort"] = latest["effort"]
        result["observed"] = latest["model"]
        if requested:
            result["status"] = "MATCH" if all(m == requested for m in result["models"]) else "MISMATCH"
    except ValueError as error:
        result["reason"] = "invalid session JSON" if isinstance(error, json.JSONDecodeError) else str(error)
    except (OSError, KeyError, TypeError, AttributeError):
        result["reason"] = "inaccessible metadata or unsupported schema"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("thread")
    parser.add_argument("--requested")
    parser.add_argument("--parent")
    parser.add_argument("--agent-path")
    parser.add_argument("--from-turn")
    home = Path(os.environ.get("CODEX_HOME") or "~/.codex").expanduser().resolve()
    print(json.dumps(verify(home, **vars(parser.parse_args()))))
