from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
from .config import DB_PATH

Base = declarative_base()
engine = create_engine(f"sqlite:///{DB_PATH}")
SessionLocal = sessionmaker(bind=engine)

class ImportJob(Base):
    __tablename__ = "imports"
    id = Column(Integer, primary_key=True)
    filename = Column(String, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    total_rows = Column(Integer, default=0)
    clean_rows = Column(Integer, default=0)
    flagged_rows = Column(Integer, default=0)
    expenses = relationship("Expense", back_populates="import_job")
    anomalies = relationship("Anomaly", back_populates="import_job")

class Expense(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True)
    import_id = Column(Integer, ForeignKey("imports.id"))
    expense_date = Column(String)
    description = Column(String)
    paid_by = Column(String)
    amount = Column(Float)
    currency = Column(String)
    split_type = Column(String)
    notes = Column(Text)
    status = Column(String, default="clean")
    import_job = relationship("ImportJob", back_populates="expenses")

class Anomaly(Base):
    __tablename__ = "anomalies"
    id = Column(Integer, primary_key=True)
    import_id = Column(Integer, ForeignKey("imports.id"))
    row_number = Column(Integer)
    field_name = Column(String)
    anomaly_type = Column(String)
    severity = Column(String)
    message = Column(Text)
    action_taken = Column(String)
    import_job = relationship("ImportJob", back_populates="anomalies")

def init_db():
    Base.metadata.create_all(engine)