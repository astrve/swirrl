# Import all models so Alembic autodiscovers them via Base.metadata.
# Order matters for FK resolution on table creation.
from app.models.artifact import Artifact
from app.models.audit_log import AuditLog
from app.models.batch_item import BatchItem
from app.models.batch_run import BatchRun
from app.models.decision import Decision
from app.models.destination import Destination
from app.models.event_log import EventLog
from app.models.execution import Execution
from app.models.execution_log import ExecutionLog
from app.models.integration_account import IntegrationAccount
from app.models.profile import Profile
from app.models.release import Release
from app.models.seed_activity import SeedActivity
from app.models.step import Step
from app.models.user import User
from app.models.workflow_event import WorkflowEvent
from app.models.workflow_session import WorkflowSession

__all__ = [
    "User",
    "Profile",
    "Destination",
    "IntegrationAccount",
    "Release",
    "WorkflowSession",
    "Step",
    "Decision",
    "Execution",
    "ExecutionLog",
    "Artifact",
    "WorkflowEvent",
    "EventLog",
    "AuditLog",
    "BatchRun",
    "BatchItem",
    "SeedActivity",
]
