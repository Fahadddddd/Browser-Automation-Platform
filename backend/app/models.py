import uuid

from sqlalchemy import Column, String, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func

from .database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    url = Column(Text, nullable=False)
    goal = Column(Text, nullable=False)

    status = Column(String(50), nullable=False, default="PENDING")

    result = Column(JSONB, nullable=True)

    error = Column(Text, nullable=True)

    logs = Column(JSONB, nullable=True, default=[])

    screenshot_path = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )