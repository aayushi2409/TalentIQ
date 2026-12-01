import enum


class UserRole(str, enum.Enum):
    admin = "admin"
    recruiter = "recruiter"


class JobStatus(str, enum.Enum):
    open = "open"
    closed = "closed"
    draft = "draft"


class ApplicationStage(str, enum.Enum):
    received = "Received"
    under_review = "Under Review"
    interview = "Interview"
    selected = "Selected"
    rejected = "Rejected"
    on_hold = "On Hold"


class ProcessingStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    done = "done"
    failed = "failed"


class InterviewStatus(str, enum.Enum):
    scheduled = "scheduled"
    completed = "completed"
    cancelled = "cancelled"
