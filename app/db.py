from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import DeclarativeBase, sessionmaker, relationship
from pgvector.sqlalchemy import Vector
from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Session(Base):
    __tablename__ = "sessions"
    id = Column(String(64), primary_key=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    user_metadata = Column(JSON, default=dict, nullable=False)
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan", order_by="Message.created_at")


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True)
    session_id = Column(String(64), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    session = relationship("Session", back_populates="messages")


class Document(Base):
    __tablename__ = "documents"
    id = Column(String(128), primary_key=True)
    title = Column(String(500), nullable=False)
    source_type = Column(String(50), nullable=False)
    source_url = Column(Text)
    published_at = Column(String(100))
    metadata_json = Column(JSON, default=dict, nullable=False)
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"
    id = Column(Integer, primary_key=True)
    document_id = Column(String(128), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    embedding = Column(Vector(768), nullable=False)
    document = relationship("Document", back_populates="chunks")


def init_db() -> None:
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
    Base.metadata.create_all(engine)
