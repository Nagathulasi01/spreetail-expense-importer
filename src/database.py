from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text, text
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

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

class Group(Base):
    __tablename__ = "groups"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

class Membership(Base):
    __tablename__ = "memberships"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    group_id = Column(Integer, ForeignKey("groups.id"))
    active_from = Column(String)
    active_to = Column(String)
    note = Column(Text)
    user = relationship("User")
    group = relationship("Group")

class Expense(Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True)
    import_id = Column(Integer, ForeignKey("imports.id"))
    group_id = Column(Integer, ForeignKey("groups.id"))
    paid_by_user_id = Column(Integer, ForeignKey("users.id"))
    expense_date = Column(String)
    description = Column(String)
    paid_by = Column(String)
    amount = Column(Float)
    currency = Column(String)
    split_type = Column(String)
    notes = Column(Text)
    status = Column(String, default="clean")
    import_job = relationship("ImportJob", back_populates="expenses")
    group = relationship("Group")
    paid_by_user = relationship("User")
    splits = relationship("ExpenseSplit", back_populates="expense")

class ExpenseSplit(Base):
    __tablename__ = "expense_splits"
    id = Column(Integer, primary_key=True)
    expense_id = Column(Integer, ForeignKey("expenses.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    amount = Column(Float, default=0)
    note = Column(Text)
    expense = relationship("Expense", back_populates="splits")
    user = relationship("User")

class Settlement(Base):
    __tablename__ = "settlements"
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("groups.id"))
    payer_user_id = Column(Integer, ForeignKey("users.id"))
    receiver_user_id = Column(Integer, ForeignKey("users.id"))
    amount = Column(Float, default=0)
    currency = Column(String, default="INR")
    settled_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text)
    group = relationship("Group")
    payer = relationship("User", foreign_keys=[payer_user_id])
    receiver = relationship("User", foreign_keys=[receiver_user_id])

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
    ensure_expense_columns()

def ensure_expense_columns():
    with engine.begin() as conn:
        columns = conn.execute(text("PRAGMA table_info(expenses)")).fetchall()
        column_names = {column[1] for column in columns}

        if "group_id" not in column_names:
            conn.execute(text("ALTER TABLE expenses ADD COLUMN group_id INTEGER"))

        if "paid_by_user_id" not in column_names:
            conn.execute(text("ALTER TABLE expenses ADD COLUMN paid_by_user_id INTEGER"))
