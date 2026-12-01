from sqlalchemy import Column, String, Float, Boolean, ForeignKey, JSON, Text
from .database import Base
import datetime
import json


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String, default="")
    status = Column(String, default="Active")
    created_at = Column(String, default=_utc_now)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, index=True)
    title = Column(String, default="New Conversation")
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    assistant_id = Column(String, default="architect")
    created_at = Column(String, default=_utc_now)
    updated_at = Column(String, default=_utc_now)


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False, index=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    role = Column(String, default="user")  # 'user' | 'assistant' | 'system'
    content = Column(Text, default="")
    intent_type = Column(String, default="simple")  # 'simple' | 'plan' | 'deliverable'
    metadata_json = Column(JSON, default=dict)
    created_at = Column(String, default=_utc_now)


class Goal(Base):
    __tablename__ = "goals"

    id = Column(String, primary_key=True, index=True)
    title = Column(String, index=True)
    priority = Column(String, default="Medium")
    progress = Column(Float, default=0.0)
    status = Column(String, default="PLANNING")  # PLANNING | AWAITING_APPROVAL | EXECUTING | COMPLETED | REJECTED
    activity = Column(String, default="")
    next_step = Column(String, default="")
    current_step_index = Column(Float, default=0)
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=True, index=True)
    requires_approval = Column(Boolean, default=False)
    _plan_json = Column("plan", String)
    created_at = Column(String, default=_utc_now)

    @property
    def plan(self):
        return json.loads(self._plan_json) if self._plan_json else []

    @plan.setter
    def plan(self, value):
        self._plan_json = json.dumps(value)


class ApprovalRequest(Base):
    __tablename__ = "approval_requests"

    id = Column(String, primary_key=True, index=True)
    goal_id = Column(String, ForeignKey("goals.id"), nullable=True, index=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=True, index=True)
    action_type = Column(String, default="plan_execution")  # 'plan_execution' | 'file_write' | 'shell_command' | 'external_api'
    title = Column(String, default="Approval Required")
    description = Column(Text, default="")
    payload_json = Column(JSON, default=dict)
    status = Column(String, default="PENDING")  # PENDING | APPROVED | REJECTED
    created_at = Column(String, default=_utc_now)
    resolved_at = Column(String, nullable=True)


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, index=True)
    title = Column(String, index=True)
    content = Column(Text, default="")
    source_url = Column(String, default="")
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    created_at = Column(String, default=_utc_now)


class MountedFolder(Base):
    __tablename__ = "mounted_folders"

    id = Column(String, primary_key=True, index=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    folder_path = Column(String, nullable=False)
    permission = Column(String, default="read")  # 'read' | 'read_write'
    indexed_files_count = Column(Float, default=0)
    last_indexed_at = Column(String, default=_utc_now)


class Agent(Base):
    __tablename__ = "agents"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    role = Column(String)
    capabilities = Column(String)  # JSON list of skill IDs
    status = Column(String, default="Idle")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String)
    endpoint_mock = Column(String)


class MemoryFragment(Base):
    __tablename__ = "memory_fragments"

    id = Column(String, primary_key=True, index=True)
    content = Column(String)
    tier = Column(String)  # 'Working', 'Semantic', 'Episodic'
    confidence = Column(Float, default=1.0)
    source = Column(String, default="System")
    agent = Column(String, default="unknown")
    goal = Column(String, default="")
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    created_at = Column(String, default=_utc_now)
    operation_id = Column(String, default="", index=True)  # Used for idempotency


class Entity(Base):
    __tablename__ = "entities"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    type = Column(String)  # 'Person', 'Project', 'Technology'
    attributes = Column(String)  # JSON string of key-value pairs


class Relationship(Base):
    __tablename__ = "relationships"

    id = Column(String, primary_key=True, index=True)
    source_id = Column(String, ForeignKey("entities.id"))
    target_id = Column(String, ForeignKey("entities.id"))
    relation_type = Column(String)  # e.g. 'prioritizes', 'depends_on'


class MemoryEntry(Base):
    __tablename__ = "memories"

    id = Column(String, primary_key=True, index=True)
    tier = Column(String)  # WORKING, SEMANTIC, EPISODIC
    content = Column(String)
    metadata_json = Column(JSON, default=dict)


class ScheduledTask(Base):
    __tablename__ = "scheduled_tasks"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    prompt = Column(Text, nullable=False)
    interval_minutes = Column(Float, default=60)
    project_id = Column(String, ForeignKey("projects.id"), nullable=True, index=True)
    enabled = Column(Boolean, default=True)
    last_run_at = Column(String, nullable=True)
    last_status = Column(String, default="IDLE")
    last_output = Column(Text, default="")
    created_at = Column(String, default=_utc_now)
