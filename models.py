from sqlalchemy import Column, Integer, String, Text

from database import Base


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    user_query = Column(Text, nullable=False)
    status = Column(String(50), default="open", nullable=False)
