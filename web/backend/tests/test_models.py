"""Test SQLAlchemy model creation and basic DB constraints."""

import sqlite3
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

import app.models  # noqa: F401 — registers all models with Base.metadata
from app.db import Base
from app.domain.enums import (
    BatchItemStatus,
    BatchRunStatus,
    DecisionStatus,
    DestinationType,
    EventLogLevel,
    ExecutionStatus,
    IntegrationAccountType,
    LogStream,
    MediaType,
    OnItemFailure,
    ReleaseStatus,
    SessionStatus,
    StepCategory,
    StepStatus,
)
from app.models import (
    AuditLog,
    BatchItem,
    BatchRun,
    Decision,
    Destination,
    EventLog,
    Execution,
    ExecutionLog,
    IntegrationAccount,
    Profile,
    Release,
    Step,
    User,
    WorkflowSession,
)


@pytest.fixture
async def engine():
    e = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)

    @event.listens_for(e.sync_engine, "connect")
    def set_pragmas(conn: sqlite3.Connection, _: object) -> None:
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    async with e.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield e
    await e.dispose()


@pytest.fixture
async def session(engine):
    async with AsyncSession(engine, expire_on_commit=False) as s:
        yield s


# --- Helpers ---


def make_user(**kw) -> User:
    return User(
        username=kw.get("username", f"user_{uuid.uuid4().hex[:8]}"),
        hashed_password="$2b$12$fakehash",
        **{k: v for k, v in kw.items() if k != "username"},
    )


def make_release(user: User, **kw) -> Release:
    return Release(
        created_by=user.id,
        name="Test Release",
        source_path="/data/test",
        media_type=MediaType.movie,
        **kw,
    )


def make_session(release: Release, user: User, **kw) -> WorkflowSession:
    return WorkflowSession(
        release_id=release.id,
        created_by=user.id,
        profile_snapshot={"steps": []},
        **kw,
    )


# --- User ---


async def test_user_create(session: AsyncSession) -> None:
    user = make_user(username="alice")
    session.add(user)
    await session.commit()
    result = await session.get(User, user.id)
    assert result is not None
    assert result.username == "alice"
    assert result.is_active is True
    assert result.is_admin is False


async def test_user_username_unique(session: AsyncSession) -> None:
    session.add(make_user(username="bob"))
    await session.commit()
    session.add(make_user(username="bob"))
    with pytest.raises(IntegrityError):
        await session.commit()


# --- Profile ---


async def test_profile_create(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()

    profile = Profile(
        owner_id=user.id,
        name="HD Pipeline",
        steps_config={"steps": []},
        is_default=True,
    )
    session.add(profile)
    await session.commit()

    result = await session.get(Profile, profile.id)
    assert result is not None
    assert result.name == "HD Pipeline"
    assert result.is_default is True


async def test_profile_owner_name_unique(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()

    session.add(Profile(owner_id=user.id, name="Dupe", steps_config={}))
    await session.flush()
    session.add(Profile(owner_id=user.id, name="Dupe", steps_config={}))
    with pytest.raises(IntegrityError):
        await session.commit()


# --- Destination ---


async def test_destination_create(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()

    dest = Destination(
        owner_id=user.id,
        name="Seedbox",
        type=DestinationType.sftp,
        base_path="/data/complete",
    )
    session.add(dest)
    await session.commit()
    result = await session.get(Destination, dest.id)
    assert result is not None
    assert result.type == DestinationType.sftp


# --- IntegrationAccount ---


async def test_integration_account_create(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()

    account = IntegrationAccount(
        owner_id=user.id,
        name="qBit local",
        type=IntegrationAccountType.qbittorrent,
        config_encrypted=b"\x00" * 44,  # nonce(12) + tag(16) + empty ciphertext(16)
    )
    session.add(account)
    await session.commit()
    result = await session.get(IntegrationAccount, account.id)
    assert result is not None
    assert result.type == IntegrationAccountType.qbittorrent
    assert isinstance(result.config_encrypted, bytes)


# --- Release ---


async def test_release_create(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()

    release = make_release(user)
    session.add(release)
    await session.commit()
    result = await session.get(Release, release.id)
    assert result is not None
    assert result.status == ReleaseStatus.pending
    assert result.media_type == MediaType.movie


# --- WorkflowSession ---


async def test_workflow_session_create(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()

    release = make_release(user)
    session.add(release)
    await session.flush()

    ws = make_session(release, user)
    session.add(ws)
    await session.commit()
    result = await session.get(WorkflowSession, ws.id)
    assert result is not None
    assert result.status == SessionStatus.pending
    assert result.prefect_flow_run_id is None


# --- Step ---


async def test_step_create(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    release = make_release(user)
    session.add(release)
    await session.flush()
    ws = make_session(release, user)
    session.add(ws)
    await session.flush()

    step = Step(
        session_id=ws.id,
        module_key="hash",
        category=StepCategory.unpack,
        order=1,
        config_snapshot={},
    )
    session.add(step)
    await session.commit()
    result = await session.get(Step, step.id)
    assert result is not None
    assert result.status == StepStatus.pending
    assert result.attempt_count == 0


async def test_step_order_unique_per_session(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    release = make_release(user)
    session.add(release)
    await session.flush()
    ws = make_session(release, user)
    session.add(ws)
    await session.flush()

    step_a = Step(
        session_id=ws.id, module_key="a", category=StepCategory.other, order=1, config_snapshot={}
    )
    session.add(step_a)
    await session.flush()
    step_b = Step(
        session_id=ws.id, module_key="b", category=StepCategory.other, order=1, config_snapshot={}
    )
    session.add(step_b)
    with pytest.raises(IntegrityError):
        await session.commit()


# --- Decision ---


async def test_decision_create(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    release = make_release(user)
    session.add(release)
    await session.flush()
    ws = make_session(release, user)
    session.add(ws)
    await session.flush()

    decision = Decision(
        session_id=ws.id,
        type="format_choice",
        prompt="Choose output format",
        options=["mkv", "mp4"],
    )
    session.add(decision)
    await session.commit()
    result = await session.get(Decision, decision.id)
    assert result is not None
    assert result.status == DecisionStatus.pending
    assert result.required is True


# --- Execution + ExecutionLog ---


async def test_execution_and_log(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    release = make_release(user)
    session.add(release)
    await session.flush()
    ws = make_session(release, user)
    session.add(ws)
    await session.flush()
    step = Step(
        session_id=ws.id,
        module_key="hash",
        category=StepCategory.other,
        order=1,
        config_snapshot={},
    )
    session.add(step)
    await session.flush()

    execution = Execution(
        session_id=ws.id,
        step_id=step.id,
        tool="md5sum",
        command="md5sum /data/file.mkv",
    )
    session.add(execution)
    await session.flush()

    log = ExecutionLog(
        execution_id=execution.id,
        stream=LogStream.stdout,
        line="abc123  /data/file.mkv",
        timestamp=datetime.now(UTC),
    )
    session.add(log)
    await session.commit()

    result = await session.get(Execution, execution.id)
    assert result is not None
    assert result.status == ExecutionStatus.pending
    assert result.internal_run_id is None


# --- BatchRun + BatchItem ---


async def test_batch_run_and_item(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    release = make_release(user)
    session.add(release)
    await session.flush()

    batch = BatchRun(created_by=user.id, name="Week 22")
    session.add(batch)
    await session.flush()

    item = BatchItem(batch_run_id=batch.id, release_id=release.id, order=1)
    session.add(item)
    await session.commit()

    result = await session.get(BatchRun, batch.id)
    assert result is not None
    assert result.status == BatchRunStatus.pending
    assert result.on_item_failure == OnItemFailure.continue_

    item_result = await session.get(BatchItem, item.id)
    assert item_result is not None
    assert item_result.status == BatchItemStatus.pending


# --- EventLog + AuditLog ---


async def test_event_log(session: AsyncSession) -> None:
    log = EventLog(level=EventLogLevel.info, source="api", message="Test event")
    session.add(log)
    await session.commit()
    result = await session.get(EventLog, log.id)
    assert result is not None
    assert result.level == EventLogLevel.info


async def test_audit_log(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()

    audit = AuditLog(
        user_id=user.id,
        action="session_created",
        entity_type="WorkflowSession",
        entity_id=uuid.uuid4(),
    )
    session.add(audit)
    await session.commit()
    result = await session.get(AuditLog, audit.id)
    assert result is not None
    assert result.action == "session_created"


# --- ON DELETE CASCADE: WorkflowSession cascades from Release ---


async def test_cascade_session_on_release_delete(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    release = make_release(user)
    session.add(release)
    await session.flush()
    ws = make_session(release, user)
    session.add(ws)
    await session.flush()
    ws_id = ws.id

    await session.delete(release)
    await session.commit()
    session.expunge_all()  # clear identity map so next get hits DB

    result = await session.get(WorkflowSession, ws_id)
    assert result is None


# --- ON DELETE RESTRICT: can't delete User with Release ---


async def test_restrict_user_with_release(session: AsyncSession) -> None:
    user = make_user()
    session.add(user)
    await session.flush()
    release = make_release(user)
    session.add(release)
    await session.commit()

    await session.delete(user)
    with pytest.raises(IntegrityError):
        await session.commit()
