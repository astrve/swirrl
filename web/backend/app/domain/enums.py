from enum import StrEnum


class DestinationType(StrEnum):
    sftp = "sftp"
    s3 = "s3"
    webdav = "webdav"
    local = "local"
    rclone_remote = "rclone_remote"


class IntegrationAccountType(StrEnum):
    qbittorrent = "qbittorrent"
    deluge = "deluge"
    tracker = "tracker"
    notification = "notification"


class MediaType(StrEnum):
    movie = "movie"
    series = "series"
    music = "music"
    software = "software"
    other = "other"


class ReleaseStatus(StrEnum):
    pending = "pending"
    processing = "processing"
    seeding = "seeding"
    completed = "completed"
    failed = "failed"
    archived = "archived"


class SessionStatus(StrEnum):
    pending = "pending"
    running = "running"
    waiting_input = "waiting_input"
    blocked = "blocked"
    paused = "paused"
    cancelling = "cancelling"
    cancelled = "cancelled"
    completed = "completed"
    failed = "failed"


class StepCategory(StrEnum):
    unpack = "unpack"
    media_processing = "media_processing"
    transfer = "transfer"
    seeding = "seeding"
    archive = "archive"
    notification = "notification"
    other = "other"


class StepStatus(StrEnum):
    pending = "pending"
    running = "running"
    waiting_input = "waiting_input"
    blocked = "blocked"
    skipped = "skipped"
    cancelled = "cancelled"
    completed = "completed"
    failed = "failed"


class DecisionStatus(StrEnum):
    pending = "pending"
    resolved = "resolved"
    skipped = "skipped"
    expired = "expired"


class ExecutionStatus(StrEnum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class LogStream(StrEnum):
    stdout = "stdout"
    stderr = "stderr"


class ArtifactType(StrEnum):
    torrent = "torrent"
    nfo = "nfo"
    screenshot = "screenshot"
    mediainfo_xml = "mediainfo_xml"
    log = "log"
    other = "other"


class SeedStatus(StrEnum):
    seeding = "seeding"
    stopped = "stopped"
    error = "error"
    unknown = "unknown"


class EventLogLevel(StrEnum):
    debug = "debug"
    info = "info"
    warning = "warning"
    error = "error"
    critical = "critical"


class BatchRunStatus(StrEnum):
    pending = "pending"
    running = "running"
    paused = "paused"
    cancelling = "cancelling"
    cancelled = "cancelled"
    completed = "completed"
    failed = "failed"


class BatchItemStatus(StrEnum):
    pending = "pending"
    running = "running"
    waiting = "waiting"
    completed = "completed"
    failed = "failed"
    skipped = "skipped"
    cancelled = "cancelled"


class OnItemFailure(StrEnum):
    stop = "stop"
    skip = "skip"
    continue_ = "continue"
