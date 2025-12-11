from sqlalchemy import Column, String, Integer, Boolean, Table, ForeignKey
from db import Base
from sqlalchemy.orm import relationship


twit_react_tables = Table(
    'twit_react_tables',
    Base.metadata,
    Column("twit_id", Integer, ForeignKey("twits.id"), primary_key=True),
    Column("react_id", Integer, ForeignKey("reacts.id"), primary_key=True)
)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(250), nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)

    otp = Column(String(8), default=None)

    twits = relationship("Twit", back_populates='author')
    reacts = relationship("React", back_populates='reactor')



class React(Base):
    __tablename__ = 'reacts'

    id = Column(Integer, primary_key=True, index=True)
    emuji = Column(String(5), nullable=False)
    coment = Column(String(100))

    user_id = Column(Integer, ForeignKey('users.id'))
    reactor = relationship("User", back_populates='reacts')
    twits = relationship("Twit", secondary=twit_react_tables, back_populates='reacts')



class Twit(Base):
    __tablename__ = "twits"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(100), nullable = False)
    description = Column(String(3000), nullable=False)

    user_id = Column(Integer, ForeignKey('users.id'))
    author = relationship("User", back_populates='twits')

    reacts = relationship("React", secondary=twit_react_tables, back_populates='twits')

