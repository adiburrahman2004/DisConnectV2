from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from env.Disconnect_API.app.database import SessionLocal
from .auth import get_current_user
from env.Disconnect_API.app.models import Group, GroupMember, Destination

router = APIRouter(
    prefix="/wishlist",
    tags=["Wishlist"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


# Show wishlist entries for the logged-in user.
@router.get("/", status_code=status.HTTP_200_OK)
def list_wishlist(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    sql = text(
        "SELECT d.DestinationID, d.Name, d.Region "
        "FROM WishdFor w "
        "JOIN Destination d ON w.DestinationID = d.DestinationID "
        "WHERE w.UserID = :user_id "
        "ORDER BY d.Name"
    )
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {"wishlist": [dict(row) for row in rows]}


# Add one destination to the logged-in user's wishlist.
@router.post("/{destination_id}", status_code=status.HTTP_201_CREATED)
def add_wishlist(destination_id: int, user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    # Simple insert into WishdFor table.
    sql = text(
        "INSERT INTO WishdFor (UserID, DestinationID) VALUES (:user_id, :destination_id)"
    )
    db.execute(sql, {"user_id": user["id"], "destination_id": destination_id})
    db.commit()
    return {"message": "Added to wishlist", "destination_id": destination_id}

@router.get("/matches", status_code=status.HTTP_200_OK)
def get_wishlist_matches(user: user_dependency, db: db_dependency):
    """See how many other people wished for your destinations."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    # This query finds destinations the current user wished for, 
    # then joins other users who wished for the EXACT same destination.
    sql = text("""
        SELECT 
            d.DestinationID, 
            d.Name AS DestinationName, 
            COUNT(w2.UserID) AS TotalOtherUsers,
            GROUP_CONCAT(u.Username) AS MatchedUsernames,
            GROUP_CONCAT(u.ID) AS MatchedUserIDs
        FROM WishdFor w1
        JOIN Destination d ON w1.DestinationID = d.DestinationID
        JOIN WishdFor w2 ON w1.DestinationID = w2.DestinationID AND w1.UserID != w2.UserID
        JOIN User u ON w2.UserID = u.ID
        WHERE w1.UserID = :user_id
        GROUP BY d.DestinationID, d.Name
    """)
    
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()

    matches = []
    for row in rows:
        # Convert the comma-separated strings back into lists
        usernames = row["MatchedUsernames"].split(",") if row["MatchedUsernames"] else []
        user_ids = [int(id) for id in row["MatchedUserIDs"].split(",")] if row["MatchedUserIDs"] else []
        
        matches.append({
            "DestinationID": row["DestinationID"],
            "DestinationName": row["DestinationName"],
            "MatchedCount": row["TotalOtherUsers"],
            "MatchedUsers": [{"ID": uid, "Username": uname} for uid, uname in zip(user_ids, usernames)]
        })

    return {"matches": matches}


@router.post("/{destination_id}/create-match-group", status_code=status.HTTP_201_CREATED)
def create_group_from_wishlist(destination_id: int, user: user_dependency, db: db_dependency):
    """Automatically create a group with everyone who wished for this destination."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    current_user_id = user["id"]

    # 1. Verify the current user actually wished for this destination
    check_sql = text("SELECT 1 FROM WishdFor WHERE UserID = :uid AND DestinationID = :did")
    has_wished = db.execute(check_sql, {"uid": current_user_id, "did": destination_id}).fetchone()
    
    if not has_wished:
        raise HTTPException(status_code=400, detail="You must add this destination to your wishlist first.")

    # 2. Get the destination name for the Group Name
    dest_sql = text("SELECT Name FROM Destination WHERE DestinationID = :did")
    dest = db.execute(dest_sql, {"did": destination_id}).mappings().first()
    
    # 3. Find all users who wished for this (including the current user)
    wishers_sql = text("SELECT UserID FROM WishdFor WHERE DestinationID = :did")
    wishers = db.execute(wishers_sql, {"did": destination_id}).mappings().all()
    
    if len(wishers) < 2:
        raise HTTPException(status_code=400, detail="Not enough people to form a group. Need at least 1 other person.")

    # 4. Create the new Group
    new_group = Group(
        GroupName=f"Expedition to {dest['Name']}",
        MemberCount=len(wishers),
        GroupAdminID=current_user_id # The person who clicks "Create" becomes the admin
    )
    
    db.add(new_group)
    db.flush() # Flush to get the new GroupID

    # 5. Add everyone to the GroupMember table
    for wisher in wishers:
        new_member = GroupMember(
            UserID=wisher["UserID"],
            GroupID=new_group.GroupID,
            Paid_amount=0.0
        )
        db.add(new_member)

    # Commit all changes to the database
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create match group: {str(e)}")

    return {
        "message": f"Successfully formed a group for {dest['Name']}!",
        "group_id": new_group.GroupID,
        "group_name": new_group.GroupName,
        "members_added": len(wishers)
    }
# Remove one destination from the logged-in user's wishlist.
@router.delete("/{destination_id}", status_code=status.HTTP_200_OK)
def remove_wishlist(destination_id: int, user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    sql = text(
        "DELETE FROM WishdFor WHERE UserID = :user_id AND DestinationID = :destination_id"
    )
    db.execute(sql, {"user_id": user["id"], "destination_id": destination_id})
    db.commit()
    return {"message": "Removed from wishlist", "destination_id": destination_id}
