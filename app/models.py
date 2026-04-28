from app.database import Base
# Added 'Date' to the imports below
from sqlalchemy import Column, Integer, String, SmallInteger, ForeignKey, Float, DateTime, Date, text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
class User(Base):
    __tablename__ = "User"

    ID = Column(Integer, primary_key=True, index=True)
    Gender = Column(String(50))
    Email = Column(String(255), unique=True)
    PhoneNumber = Column(String(50))
    ISAdmin = Column(SmallInteger, default=0)
    IsGroupAdmin = Column(SmallInteger, default=0)
    Username = Column(String(255), unique=True)
    hashed_password = Column(String(255))

class Badge(Base):
    __tablename__ = "Badge"

    BadgeID = Column(Integer, primary_key=True, index=True)
    Name = Column(String(255))
    Description = Column(String(255))

class Earns(Base):
    __tablename__ = "Earns"

    ID = Column(Integer, ForeignKey("User.ID"), primary_key=True)
    BadgeID = Column(Integer, ForeignKey("Badge.BadgeID"), primary_key=True)
    TravelScore = Column(Integer)

class Group(Base):
    __tablename__ = "Group" 

    GroupID = Column(Integer, primary_key=True, index=True)
    GroupName = Column(String(255))
    MemberCount = Column(Integer)
    GroupAdminID = Column(Integer, ForeignKey("User.ID"))

# Kept only ONE definition of GroupMember
class GroupMember(Base):
    __tablename__ = "GroupMember"

    UserID = Column(Integer, ForeignKey("User.ID"), primary_key=True)
    GroupID = Column(Integer, ForeignKey("Group.GroupID"), primary_key=True)
    Paid_amount = Column(Float, default=0.0)
    Role = Column(Enum('Admin', 'Member', name='group_role_enum'), default='Member')

class TravelRecord(Base):
    __tablename__ = "TravelRecord"

    RecordID = Column(Integer, primary_key=True, index=True)
    Description = Column(String(255))
    TimeStamp = Column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    UserID = Column(Integer, ForeignKey("User.ID"))
    DestinationID = Column(Integer, ForeignKey("Destination.DestinationID"))

class Destination(Base):
    __tablename__ = "Destination"

    DestinationID = Column(Integer, primary_key=True, index=True)
    Name = Column(String(255))
    Region = Column(String(255))

class Trip(Base):
    __tablename__ = "TRIP"

    TripID = Column(Integer, primary_key=True, index=True)
    Status = Column(String(50))
    Arival = Column(String(100)) 
    Estimated_cost = Column(Float)
    Total_expences = Column(Float) 
    RecordID = Column(Integer, ForeignKey("TravelRecord.RecordID"))
    GroupID = Column(Integer, ForeignKey("Group.GroupID"))

class WishdFor(Base):
    __tablename__ = "WishdFor"

    UserID = Column(Integer, ForeignKey("User.ID"), primary_key=True)
    DestinationID = Column(Integer, ForeignKey("Destination.DestinationID"), primary_key=True)
    
    # New columns for date range logic
    PreferredStartDate = Column(Date, nullable=True)
    PreferredEndDate = Column(Date, nullable=True)
class AddDrop(Base):
    __tablename__ = "ADD/DROP" 

    AdminID = Column(Integer, ForeignKey("User.ID"), primary_key=True)
    TripID = Column(Integer, ForeignKey("TRIP.TripID"), primary_key=True)

class GroupInvitation(Base):
    __tablename__ = "GroupInvitation"

    InvitationID = Column(Integer, primary_key=True, autoincrement=True, index=True)
    GroupID = Column(Integer, ForeignKey("Group.GroupID"), nullable=False)
    SenderID = Column(Integer, ForeignKey("User.ID"), nullable=False)
    ReceiverID = Column(Integer, ForeignKey("User.ID"), nullable=False)
    Status = Column(
        Enum('Pending', 'Accepted', 'Declined', name='invitation_status'), 
        default='Pending',
        nullable=False
    )
    CreatedAt = Column(DateTime, server_default=func.now())