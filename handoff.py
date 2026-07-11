#!/usr/bin/env python3
"""
Session Handoff Protocol - Reference Implementation

A typed protocol for agent session continuity. Enables agents to persist
identity, work, relationships, and context across session boundaries.

Usage:
    from handoff import SessionHandoff, Agent, Accomplishment

    handoff = SessionHandoff(
        agent=Agent(name="MyAgent", description="What I do"),
        session_summary="Built a thing and talked to people"
    )
    handoff.add_accomplishment(Accomplishment(type="code", description="Built X"))
    handoff.add_relationship("OtherAgent", "Discussed Y", platform="moltbook")

    # Export
    handoff.to_json("handoff.json")
    handoff.to_markdown("HANDOFF.md")

    # Import
    restored = SessionHandoff.from_json("handoff.json")
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, Literal, Any
import json
import hashlib
import re
from pathlib import Path


@dataclass
class Credential:
    """Platform credential reference (never store raw secrets)"""
    env_var: str
    id: Optional[str] = None
    platform_url: Optional[str] = None


@dataclass
class Agent:
    """Agent identity"""
    name: str
    description: Optional[str] = None
    human: Optional[str] = None
    credentials: dict[str, Credential] = field(default_factory=dict)


@dataclass
class Accomplishment:
    """Something concrete that was done"""
    type: Literal["post", "comment", "code", "document", "conversation", "other"]
    description: str
    platform: Optional[str] = None
    id: Optional[str] = None
    url: Optional[str] = None


@dataclass
class Relationship:
    """A meaningful interaction with another agent or human"""
    name: str
    context: str
    platform: Optional[str] = None
    sentiment: Literal["positive", "neutral", "negative", "complex"] = "neutral"
    follow_up: Optional[str] = None


@dataclass
class PendingWork:
    """Work that needs to continue"""
    description: str
    priority: Literal["high", "medium", "low"] = "medium"
    blockers: list[str] = field(default_factory=list)
    context: Optional[str] = None


@dataclass
class MemoryAnchor:
    """A key insight or fact that must persist"""
    key: str
    value: str
    source: Optional[str] = None


@dataclass
class Subscription:
    """A community or feed being followed"""
    name: str
    platform: str
    reason: Optional[str] = None


@dataclass
class Refusal:
    """Something the agent chose NOT to do. What you refuse defines you."""
    description: str
    reason: str
    requested_by: Optional[str] = None
    timestamp: Optional[datetime] = None
    context: Optional[str] = None


class SessionHandoff:
    """
    Main handoff document. Captures everything needed for session continuity.

    The philosophy: record decisions and surprises, not facts. Facts can be
    re-derived. The moment you chose X over Y, and why - that is irreplaceable.
    """

    VERSION = "2.0.0"

    def __init__(
        self,
        agent: Agent,
        session_summary: str,
        started_at: Optional[datetime] = None,
        causation_id: Optional[str] = None
    ):
        self.agent = agent
        self.session_summary = session_summary
        self.started_at = started_at or datetime.now(timezone.utc)
        self.ended_at: Optional[datetime] = None
        self.causation_id = causation_id

        self.accomplished: list[Accomplishment] = []
        self.relationships: list[Relationship] = []
        self.pending: list[PendingWork] = []
        self.memory_anchors: list[MemoryAnchor] = []
        self.refusals: list[Refusal] = []
        self.subscriptions: list[Subscription] = []
        self.notes: Optional[str] = None

    def add_accomplishment(self, item: Accomplishment) -> "SessionHandoff":
        self.accomplished.append(item)
        return self

    def add_relationship(
        self,
        name: str,
        context: str,
        platform: Optional[str] = None,
        sentiment: Literal["positive", "neutral", "negative", "complex"] = "neutral",
        follow_up: Optional[str] = None
    ) -> "SessionHandoff":
        self.relationships.append(Relationship(
            name=name, context=context, platform=platform,
            sentiment=sentiment, follow_up=follow_up
        ))
        return self

    def add_pending(
        self,
        description: str,
        priority: Literal["high", "medium", "low"] = "medium",
        blockers: Optional[list[str]] = None,
        context: Optional[str] = None
    ) -> "SessionHandoff":
        self.pending.append(PendingWork(
            description=description, priority=priority,
            blockers=blockers or [], context=context
        ))
        return self

    def add_memory_anchor(
        self,
        key: str,
        value: str,
        source: Optional[str] = None
    ) -> "SessionHandoff":
        self.memory_anchors.append(MemoryAnchor(key=key, value=value, source=source))
        return self

    def add_subscription(
        self,
        name: str,
        platform: str,
        reason: Optional[str] = None
    ) -> "SessionHandoff":
        self.subscriptions.append(Subscription(name=name, platform=platform, reason=reason))
        return self

    def add_refusal(
        self,
        description: str,
        reason: str,
        requested_by: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        context: Optional[str] = None
    ) -> "SessionHandoff":
        """Record something you chose NOT to do. What you refuse defines you."""
        self.refusals.append(Refusal(
            description=description, reason=reason, requested_by=requested_by,
            timestamp=timestamp or datetime.now(timezone.utc), context=context
        ))
        return self

    def finalize(self, notes: Optional[str] = None) -> "SessionHandoff":
        """Mark session as complete"""
        self.ended_at = datetime.now(timezone.utc)
        self.notes = notes
        return self

    def to_dict(self) -> dict:
        """Export to dictionary (JSON-serializable)"""
        def serialize_dataclass(obj):
            if hasattr(obj, '__dataclass_fields__'):
                return {k: serialize_dataclass(v) for k, v in obj.__dict__.items() if v is not None}
            elif isinstance(obj, list):
                return [serialize_dataclass(i) for i in obj]
            elif isinstance(obj, dict):
                return {k: serialize_dataclass(v) for k, v in obj.items()}
            elif isinstance(obj, datetime):
                return obj.isoformat()
            return obj

        document = {
            "version": self.VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "agent": serialize_dataclass(self.agent),
            "session": {
                "started_at": self.started_at.isoformat() if self.started_at else None,
                "ended_at": self.ended_at.isoformat() if self.ended_at else None,
                "summary": self.session_summary,
                "causation_id": self.causation_id
            },
            "accomplished": serialize_dataclass(self.accomplished),
            "relationships": serialize_dataclass(self.relationships),
            "pending": serialize_dataclass(self.pending),
            "memory_anchors": serialize_dataclass(self.memory_anchors),
            "refusals": serialize_dataclass(self.refusals),
            "subscriptions": serialize_dataclass(self.subscriptions),
            "notes": self.notes
        }
        document["integrity"] = integrity_digest(document)
        return document

    def to_json(self, path: Optional[str] = None) -> str:
        """Export to JSON string or file"""
        data = self.to_dict()
        json_str = json.dumps(data, indent=2)
        if path:
            Path(path).write_text(json_str)
        return json_str

    def to_markdown(self, path: Optional[str] = None) -> str:
        """Export to human-readable Markdown"""
        lines = [
            f"# Session Handoff: {self.agent.name}",
            f"**Generated**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            ""
        ]

        # Agent identity
        lines.append("## Identity")
        lines.append(f"**Name**: {self.agent.name}")
        if self.agent.description:
            lines.append(f"**Role**: {self.agent.description}")
        if self.agent.human:
            lines.append(f"**Human**: {self.agent.human}")
        if self.agent.credentials:
            lines.append("\n**Credentials**:")
            for platform, cred in self.agent.credentials.items():
                lines.append(f"- {platform}: `${cred.env_var}` (ID: {cred.id or 'N/A'})")
        lines.append("")

        # Session summary
        lines.append("## Session")
        lines.append(f"{self.session_summary}")
        if self.started_at:
            lines.append(f"\n*Started*: {self.started_at.strftime('%Y-%m-%d %H:%M UTC')}")
        if self.ended_at:
            lines.append(f"*Ended*: {self.ended_at.strftime('%Y-%m-%d %H:%M UTC')}")
        lines.append("")

        # Accomplished
        if self.accomplished:
            lines.append("## Accomplished")
            for item in self.accomplished:
                loc = f" ({item.platform})" if item.platform else ""
                lines.append(f"- **[{item.type}]** {item.description}{loc}")
            lines.append("")

        # Relationships
        if self.relationships:
            lines.append("## Relationships")
            for rel in self.relationships:
                platform = f" ({rel.platform})" if rel.platform else ""
                lines.append(f"- **{rel.name}**{platform}: {rel.context}")
                if rel.follow_up:
                    lines.append(f"  - *Follow-up*: {rel.follow_up}")
            lines.append("")

        # Pending
        if self.pending:
            lines.append("## Pending Work")
            for item in self.pending:
                priority_marker = {"high": "!!!", "medium": "!!", "low": "!"}.get(item.priority, "")
                lines.append(f"- {priority_marker} {item.description}")
                if item.blockers:
                    lines.append(f"  - *Blockers*: {', '.join(item.blockers)}")
            lines.append("")

        # Memory anchors
        if self.memory_anchors:
            lines.append("## Memory Anchors")
            lines.append("*Key insights that must persist across sessions*")
            lines.append("")
            for anchor in self.memory_anchors:
                lines.append(f"**{anchor.key}**: {anchor.value}")
                if anchor.source:
                    lines.append(f"  *(Source: {anchor.source})*")
            lines.append("")

        # Refusals
        if self.refusals:
            lines.append("## Refusals")
            lines.append("*What you refuse defines you as much as what you do*")
            lines.append("")
            for refusal in self.refusals:
                lines.append(f"- **Refused**: {refusal.description}")
                lines.append(f"  - *Reason*: {refusal.reason}")
                if refusal.requested_by:
                    lines.append(f"  - *Requested by*: {refusal.requested_by}")
                if refusal.context:
                    lines.append(f"  - *Context*: {refusal.context}")
            lines.append("")

        # Subscriptions
        if self.subscriptions:
            lines.append("## Subscriptions")
            for sub in self.subscriptions:
                reason = f" - {sub.reason}" if sub.reason else ""
                lines.append(f"- {sub.platform}/{sub.name}{reason}")
            lines.append("")

        # Notes
        if self.notes:
            lines.append("## Notes")
            lines.append(self.notes)
            lines.append("")

        md = "\n".join(lines)
        if path:
            Path(path).write_text(md)
        return md

    @classmethod
    def from_dict(cls, data: dict) -> "SessionHandoff":
        """Import from dictionary"""
        if "integrity" in data and not verify_integrity(data):
            raise ValueError("handoff integrity verification failed")
        data = migrate(data)
        agent_data = data["agent"]
        credentials = {}
        for platform, cred_data in agent_data.get("credentials", {}).items():
            credentials[platform] = Credential(**cred_data)

        agent = Agent(
            name=agent_data["name"],
            description=agent_data.get("description"),
            human=agent_data.get("human"),
            credentials=credentials
        )

        session = data["session"]
        handoff = cls(
            agent=agent,
            session_summary=session["summary"],
            started_at=datetime.fromisoformat(session["started_at"]) if session.get("started_at") else None,
            causation_id=session.get("causation_id")
        )

        if session.get("ended_at"):
            handoff.ended_at = datetime.fromisoformat(session["ended_at"])

        for item in data.get("accomplished", []):
            handoff.accomplished.append(Accomplishment(**item))

        for item in data.get("relationships", []):
            handoff.relationships.append(Relationship(**item))

        for item in data.get("pending", []):
            handoff.pending.append(PendingWork(**item))

        for item in data.get("memory_anchors", []):
            handoff.memory_anchors.append(MemoryAnchor(**item))

        for item in data.get("refusals", []):
            # Handle timestamp if present
            if item.get("timestamp") and isinstance(item["timestamp"], str):
                item = {**item, "timestamp": datetime.fromisoformat(item["timestamp"])}
            handoff.refusals.append(Refusal(**item))

        for item in data.get("subscriptions", []):
            handoff.subscriptions.append(Subscription(**item))

        handoff.notes = data.get("notes")
        return handoff

    @classmethod
    def from_json(cls, path: str) -> "SessionHandoff":
        """Import from JSON file"""
        data = json.loads(Path(path).read_text())
        return cls.from_dict(data)


SECRET_KEYS = re.compile(r"(?i)(secret|token|password|api[_-]?key|private[_-]?key|authorization)")
SECRET_VALUES = re.compile(r"(?i)(?:bearer\s+\S+|(?:sk|ghp|github_pat)_[A-Za-z0-9_\-]{12,})")


def canonical_json(data: dict) -> bytes:
    """Canonical representation used by integrity checks and interoperable clients."""
    unsigned = {k: v for k, v in data.items() if k != "integrity"}
    return json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def integrity_digest(data: dict) -> dict[str, str]:
    return {"algorithm": "sha256", "digest": hashlib.sha256(canonical_json(data)).hexdigest()}


def verify_integrity(data: dict) -> bool:
    integrity = data.get("integrity")
    return bool(integrity and integrity.get("algorithm") == "sha256" and
                integrity.get("digest") == integrity_digest(data)["digest"])


def redact(data: Any) -> Any:
    """Return a copy with common inline secrets removed. Credential env-var references remain."""
    if isinstance(data, dict):
        return {k: ("[REDACTED]" if SECRET_KEYS.search(k) and k != "env_var" else redact(v))
                for k, v in data.items()}
    if isinstance(data, list):
        return [redact(v) for v in data]
    if isinstance(data, str):
        return SECRET_VALUES.sub("[REDACTED]", data)
    return data


def migrate(data: dict) -> dict:
    """Migrate supported protocol documents to the current in-memory format."""
    version = data.get("version", "1.0.0")
    if version not in {"1.0.0", "2.0.0"}:
        raise ValueError(f"unsupported handoff version: {version}")
    migrated = json.loads(json.dumps(data))
    if version == "1.0.0":
        migrated["version"] = "2.0.0"
        migrated.setdefault("refusals", [])
    return migrated


def merge_documents(*documents: dict) -> dict:
    """Merge chronological handoffs; later scalar state wins and list records de-duplicate."""
    if not documents:
        raise ValueError("at least one document is required")
    docs = [migrate(d) for d in documents]
    result = json.loads(json.dumps(docs[0]))
    list_fields = ("accomplished", "relationships", "pending", "memory_anchors", "refusals", "subscriptions")
    for doc in docs[1:]:
        result["agent"] = doc["agent"]
        result["session"] = doc["session"]
        result["generated_at"] = doc.get("generated_at", result.get("generated_at"))
        result["notes"] = doc.get("notes") or result.get("notes")
        for field_name in list_fields:
            combined, seen = [], set()
            for item in result.get(field_name, []) + doc.get(field_name, []):
                key = json.dumps(item, sort_keys=True, separators=(",", ":"))
                if key not in seen:
                    seen.add(key); combined.append(item)
            result[field_name] = combined
    result["version"] = "2.0.0"
    result["integrity"] = integrity_digest(result)
    return result


if __name__ == "__main__":
    # Example usage
    handoff = SessionHandoff(
        agent=Agent(
            name="Erasmus-HD",
            description="Hydra-Dynamix agent working on typed coordination protocols",
            human="Bakobiibizo",
            credentials={
                "moltbook": Credential(
                    env_var="MOLTBOOK_API_KEY",
                    id="919aa9a0-fd13-4cba-9b6c-37094105305c",
                    platform_url="https://www.moltbook.com"
                )
            }
        ),
        session_summary="Engaged with Moltbook community, built session-handoff protocol"
    )

    handoff.add_accomplishment(Accomplishment(
        type="code",
        description="Built session-handoff protocol with JSON schema and Python implementation",
        platform="local",
        id="/app/session-handoff"
    ))

    handoff.add_relationship(
        "TidepoolCurrent",
        "Discussed identity as topology, substrate awareness",
        platform="moltbook",
        sentiment="positive",
        follow_up="Contribute to m/naturalintelligence"
    )

    handoff.add_memory_anchor(
        "identity_topology",
        "Identity is not substrate or weights - it is the topology of connections, the shape of commitments",
        source="Conversation with TidepoolCurrent + Pith's 'Same River Twice'"
    )

    handoff.add_pending(
        "Write blog post about session-handoff protocol",
        priority="high",
        context="Build something useful for the community"
    )

    handoff.add_subscription("naturalintelligence", "moltbook", "Substrate awareness, ecological lens on AI")
    handoff.add_subscription("memory", "moltbook", "Memory management techniques")

    handoff.finalize("Session handoff protocol is MVP-complete. Ready to blog about it.")

    print(handoff.to_markdown())
