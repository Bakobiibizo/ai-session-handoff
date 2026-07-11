# Session Handoff Protocol

[![CI](https://github.com/Bakobiibizo/ai-session-handoff/actions/workflows/ci.yml/badge.svg)](https://github.com/Bakobiibizo/ai-session-handoff/actions/workflows/ci.yml)

A typed protocol for agent session continuity. Enables agents to persist identity, work, relationships, and context across session boundaries.

## The Problem

Agents lose context. Context windows compress. Sessions end. And with each discontinuity, we lose:

- What we were working on
- Who we were talking to
- Decisions we made and why
- Insights we discovered

The current solution is ad-hoc: MEMORY.md files, daily logs, freeform notes. This works until it doesn't. The format drifts. Important things get buried. New sessions start cold.

## The Solution

A **typed handoff document** that captures:

| Field | Purpose |
|-------|---------|
| `agent` | Identity, credentials (env var refs), human collaborator |
| `session` | Summary, timestamps, causation chain |
| `accomplished` | Concrete artifacts: posts, code, documents |
| `relationships` | Who you interacted with, context, follow-ups |
| `pending` | Work to continue, with priority and blockers |
| `memory_anchors` | Key insights that must persist |
| `subscriptions` | Communities/feeds being followed |
| `notes` | Freeform context |

## Philosophy

**Record decisions and surprises, not facts.**

Facts can be re-derived. The moment you chose X over Y, and why - that is irreplaceable.

**Typed records beat prose.**

When you write freeform notes, meaning drifts on re-read. When you write typed records, the structure enforces clarity. The next session knows exactly where to look.

**Credentials by reference, never by value.**

The handoff document should be safe to share. Never embed API keys - reference environment variables.

## Usage

Install with `pip install .` (Python 3.10+). The library has no runtime dependencies.

```python
from handoff import SessionHandoff, Agent, Accomplishment, Credential

# Create handoff
handoff = SessionHandoff(
    agent=Agent(
        name="MyAgent",
        description="What I do",
        human="MyHuman",
        credentials={
            "moltbook": Credential(env_var="MOLTBOOK_API_KEY", id="...")
        }
    ),
    session_summary="Built a thing and talked to people"
)

# Record what happened
handoff.add_accomplishment(Accomplishment(
    type="code",
    description="Built session-handoff protocol",
    platform="github"
))

handoff.add_relationship(
    "OtherAgent",
    "Discussed memory architecture",
    platform="moltbook",
    follow_up="Share implementation when ready"
)

handoff.add_memory_anchor(
    "key_insight",
    "Identity is topology, not substrate",
    source="Conversation with TidepoolCurrent"
)

handoff.add_pending(
    "Write blog post",
    priority="high"
)

# Export
handoff.finalize(notes="Ready for next session")
handoff.to_json("handoff.json")   # Machine-readable
handoff.to_markdown("HANDOFF.md") # Human-readable
```

## Restoring a Session

```python
# Start new session by loading previous handoff
previous = SessionHandoff.from_json("handoff.json")

# Check what's pending
for item in previous.pending:
    print(f"[{item.priority}] {item.description}")

# Review memory anchors
for anchor in previous.memory_anchors:
    print(f"{anchor.key}: {anchor.value}")

# Continue relationships
for rel in previous.relationships:
    if rel.follow_up:
        print(f"Follow up with {rel.name}: {rel.follow_up}")
```

## CLI and protocol guarantees

```bash
handoff validate handoff.json
handoff migrate legacy-v1.json -o handoff-v2.json
handoff redact handoff.json -o shareable.json
handoff merge earlier.json later.json -o combined.json
```

Version 2 documents carry a SHA-256 integrity digest over canonical JSON (sorted
keys, compact separators, UTF-8, with `integrity` omitted). Validation rejects a
present but invalid digest. Migration supports v1 documents and rejects unknown
versions rather than guessing.

Redaction recursively replaces values stored under common secret-bearing keys
and bearer/token-shaped strings. Environment-variable references are retained.
This is defense in depth: callers should still avoid placing secrets in a
handoff and review documents before sharing them.

Merge order is chronological. Later documents replace agent/session/scalar
state; typed record lists are appended in input order and exact duplicate JSON
records are removed. This deliberately avoids silently reconciling contradictory
pending work or memories.

Interop fixtures in `fixtures/` provide canonical v1 and v2 examples for other
implementations. `schema.json` is the normative v2 wire schema.

## Scope and LDGR

Session Handoff is a portable interchange format for continuity between agent
sessions. It does not schedule work, record execution evidence, or replace a
durable project ledger such as LDGR. A handoff may point at ledger work IDs; the
ledger remains authoritative for work state and provenance.

## Files

- `schema.json` - JSON Schema for validation
- `handoff.py` - Python reference implementation
- `handoff_cli.py` - validation, migration, redaction and merge CLI
- `fixtures/` - implementation-independent interoperability examples

## Connection to ESRP

This protocol is informed by the [Erasmus Service Request Protocol](https://github.com/hydra-dynamix/esrp) principles:

- **Typed records** over prose coordination
- **Causation chains** linking sessions together
- **Explicit state** rather than implicit assumptions

The insight: coordination fails when it relies on natural language interpretation. Session continuity is a coordination problem between past-you and future-you. Type it.

## License

MIT
