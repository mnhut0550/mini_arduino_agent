import os
from sqlalchemy import (
    create_engine, Column, String, Integer, DateTime, ForeignKey, Index,
    Text, Boolean, Enum, BigInteger
)
from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.pool import QueuePool
from sqlalchemy.orm import scoped_session
import uuid
from backend.Server.core.enum_models import BuildStatus, ArtifactType


Base = declarative_base()



# ==========================================
# MAIN MODELS
# ==========================================


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    user_id = Column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid.uuid4)

    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=True)

    is_verified = Column(Boolean, default=False)
    token_version = Column(Integer, default=0)

    plan_type = Column(String(10), default="FREE")

    vip_quota_used = Column(Integer, default=0)
    total_quota_used = Column(Integer, default=0)
    subscription_start_date = Column(DateTime(timezone=True), nullable=True)
    subscription_end_date = Column(DateTime(timezone=True), nullable=True)

    last_active = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    sessions = relationship(
        "Session",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin"
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)

    action = Column(String(100))
    detail = Column(String(255))

    timestamp = Column(DateTime(timezone=True), server_default=func.now())


class EmailOTP(Base):
    __tablename__ = "email_otp"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, index=True)

    code = Column(String(6), nullable=False)
    expire = Column(DateTime(timezone=True))

    purpose = Column(String(20), nullable=False, default="register")


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True)
    session_id = Column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid.uuid4)

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )
    

    title = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")
    user = relationship("User", back_populates="sessions")
    revisions = relationship(
        "Revision",
        back_populates="session",
        cascade="all, delete-orphan",
        lazy="selectin"
    )
 
    __table_args__ = (
        Index("idx_sessions_user_id", "user_id"),
        Index("idx_sessions_user_created", "user_id", "created_at"),
    )

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sessions.session_id", ondelete="CASCADE"),
        nullable=False
    )

    role = Column(String, nullable=False)

    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("Session", back_populates="messages")
    
    __table_args__ = (
        Index("idx_messages_session_id", "session_id"),
        Index("idx_messages_session_created", "session_id", "created_at"),
        Index("idx_messages_role", "role"),
        Index("idx_messages_session_id_desc", "session_id", "id"),
    )


class Revision(Base):
    __tablename__ = "revisions"

    id = Column(Integer, primary_key=True)

    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sessions.session_id", ondelete="CASCADE"),
        nullable=False
    )

    revision_number = Column(Integer, nullable=False)

    created_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    prompt = Column(Text)
    code_source = Column(Text, nullable=False)
    code_hash = Column(String(64), nullable=False)
    readme = Column(Text)

    build_status = Column(
        Enum(BuildStatus, name="build_status", create_type=False),
        nullable=False,
        server_default=BuildStatus.pending.value
    )

    build_log = Column(Text)
    binary_size = Column(Integer)
    compile_time = Column(Integer)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    parent_revision_id = Column(
        Integer,
        ForeignKey("revisions.id", ondelete="SET NULL"),
        nullable=True
    )

    creator = relationship(
        "User",
        foreign_keys=[created_by]
    )

    session = relationship(
        "Session",
        back_populates="revisions"
    )

    parent_revision = relationship(
        "Revision",
        remote_side=[id]
    )

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "revision_number",
            name="uq_revision_session_number"
        ),
        Index(
            "idx_revisions_session_number",
            "session_id",
            "revision_number"
        ),
        Index(
            "idx_revisions_created_by",
            "created_by"
        ),
        Index(
            "idx_revisions_code_hash",
            "code_hash"
        ),
        Index(
            "idx_revisions_build_status",
            "build_status"
        ),
        Index(
            "idx_revisions_created_at",
            "created_at"
        ),
    )
    
    #// To Dict
    def to_dict(self):
        return {
            "id": self.id,
            "revision_number": self.revision_number,
            "session_id": self.session_id,
            "build_status": self.build_status,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class BuildArtifact(Base):
    """
    Build artifacts generated from code revisions.
    Stores compiled binaries, hex files, logs, and other build outputs.
    """
    __tablename__ = "build_artifacts"
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # Foreign keys - linking to parent entities
    revision_id = Column(
        Integer, 
        ForeignKey('revisions.id', ondelete='CASCADE'), 
        nullable=False,
        index=True
    )
    
    # Artifact metadata
    artifact_type = Column(
        Enum(ArtifactType, name="artifact_type", create_type=False),
        nullable=False
    )
    filename = Column(String(255), nullable=False)
    file_path = Column(Text, nullable=True)  # S3 path or local path
    
    # File information
    file_size = Column(BigInteger, nullable=True)  # Size in bytes
    file_hash = Column(String(64), nullable=False)  # SHA256 hash
    signature = Column(String(512), nullable=True)  # Ed25519 or RSA signature
    
    # Tracking and analytics
    download_count = Column(Integer, default=0, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_downloaded_at = Column(DateTime(timezone=True), nullable=True)
    
    # Soft delete support (optional)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    revision = relationship("Revision", foreign_keys=[revision_id], backref="artifacts")
    
    # Composite indexes for common queries
    __table_args__ = (
        Index("idx_artifacts_revision_type", "revision_id", "artifact_type"),
        Index("idx_artifacts_file_hash", "file_hash"),
        Index("idx_artifacts_type_created", "artifact_type", "created_at"),
        Index("idx_artifacts_deleted_at", "deleted_at"),
    )
 
    
    #// Repr
    def __repr__(self):
        return f"<BuildArtifact(id={self.id}, type={self.artifact_type}, file={self.filename})>"
    
    @property
    #// Check if artifact is soft-deleted
    def is_deleted(self):
        return self.deleted_at is not None
    
    @property
    #// Return file size in MB
    def file_size_mb(self):
        if self.file_size:
            return round(self.file_size / (1024 * 1024), 2)
        return 0


# ==========================================
# HELPER FUNCTIONS
# ==========================================


# Engine & Session - PRODUCTION SETTINGS
DATABASE_URL = os.environ.get("DATABASE_URL", "")

engine = create_engine(
    DATABASE_URL,
    future=True,
    poolclass=QueuePool,
    pool_size=20,               # Realistic for 1000+ users
    max_overflow=30,            # Total 50 connections max
    pool_pre_ping=True,         # Health check before use
    pool_recycle=1800,          # Recycle after 30 min
    pool_timeout=10,            # Fail fast instead of hanging
    echo=False,
    connect_args={
        "options": "-c statement_timeout=30000",
        "connect_timeout": 10,
        "keepalives": 1,
        "keepalives_idle": 30,
        "keepalives_interval": 10,
        "keepalives_count": 5,
    }
)

SessionLocal = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, bind=engine)
)

# FastAPI dependency
#// FastAPI dependency injection for database sessions.
#// Auto cleanup after request completes.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()