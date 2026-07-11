import json
import pytest
from datetime import datetime, timezone
from handoff import Agent, SessionHandoff, integrity_digest, merge_documents, migrate, redact, verify_integrity
from handoff_cli import main


def document(summary="one"):
    h = SessionHandoff(Agent("agent"), summary, datetime(2025, 1, 1, tzinfo=timezone.utc))
    h.add_pending("ship", priority="high")
    return h.to_dict()


def test_round_trip_and_integrity(tmp_path):
    data = document(); assert verify_integrity(data)
    path = tmp_path / "handoff.json"; path.write_text(json.dumps(data))
    assert SessionHandoff.from_json(str(path)).session_summary == "one"
    data["notes"] = "tampered"; assert not verify_integrity(data)
    with pytest.raises(ValueError, match="integrity"):
        SessionHandoff.from_dict(data)


def test_migrate_v1():
    old = document(); old.pop("integrity"); old["version"] = "1.0.0"; old.pop("refusals")
    assert migrate(old)["version"] == "2.0.0"


def test_redaction_keeps_references():
    value = {"password": "bad", "credentials": {"x": {"env_var": "API_KEY"}}, "notes": "Bearer abcdef"}
    cleaned = redact(value)
    assert cleaned["password"] == "[REDACTED]" and cleaned["credentials"]["x"]["env_var"] == "API_KEY"
    assert "abcdef" not in cleaned["notes"]


def test_merge_is_ordered_and_deduplicated():
    first, second = document("first"), document("second")
    second["pending"].append({"description": "next", "priority": "low", "blockers": []})
    merged = merge_documents(first, second)
    assert merged["session"]["summary"] == "second" and len(merged["pending"]) == 2
    assert verify_integrity(merged)


def test_cli_validate(tmp_path, capsys):
    path = tmp_path / "in.json"; path.write_text(json.dumps(document()))
    assert main(["validate", str(path)]) == 0
    assert capsys.readouterr().out == "valid\n"
