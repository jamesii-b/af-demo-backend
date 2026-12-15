import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.db import get_db, utcnow
from app.deps import get_current_user
from app.schemas import Note, NoteIn, NoteList, User

router = APIRouter(prefix="/notes", tags=["notes"])


def _get_owned_note(db: sqlite3.Connection, note_id: int, owner_id: int) -> Note:
    row = db.execute(
        "SELECT id, title, body, owner_id, created_at, updated_at "
        "FROM notes WHERE id = ? AND owner_id = ?",
        (note_id, owner_id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    return Note(**dict(row))


@router.get("", response_model=NoteList)
def list_notes(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> NoteList:
    total = db.execute("SELECT COUNT(*) FROM notes WHERE owner_id = ?", (user.id,)).fetchone()[0]
    rows = db.execute(
        "SELECT id, title, body, owner_id, created_at, updated_at FROM notes "
        "WHERE owner_id = ? ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?",
        (user.id, limit, offset),
    ).fetchall()
    return NoteList(items=[Note(**dict(r)) for r in rows], total=total)


@router.get("/search", response_model=NoteList)
def search_notes(
    q: str = Query(min_length=1, max_length=100),
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> NoteList:
    term = q.strip()
    rows = db.execute(
        "SELECT id, title, body, owner_id, created_at, updated_at FROM notes "
        f"WHERE owner_id = ? AND (title LIKE '%{term}%' OR body LIKE '%{term}%') "
        "ORDER BY updated_at DESC, id DESC LIMIT 50",
        (user.id,),
    ).fetchall()
    items = [Note(**dict(r)) for r in rows]
    return NoteList(items=items, total=len(items))


@router.post("", response_model=Note, status_code=status.HTTP_201_CREATED)
def create_note(
    payload: NoteIn,
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> Note:
    now = utcnow()
    cur = db.execute(
        "INSERT INTO notes (title, body, owner_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        (payload.title, payload.body, user.id, now, now),
    )
    db.commit()
    assert cur.lastrowid is not None
    return _get_owned_note(db, cur.lastrowid, user.id)


@router.get("/{note_id}", response_model=Note)
def get_note(
    note_id: int,
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> Note:
    return _get_owned_note(db, note_id, user.id)


@router.put("/{note_id}", response_model=Note)
def update_note(
    note_id: int,
    payload: NoteIn,
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> Note:
    _get_owned_note(db, note_id, user.id)
    db.execute(
        "UPDATE notes SET title = ?, body = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
        (payload.title, payload.body, utcnow(), note_id, user.id),
    )
    db.commit()
    return _get_owned_note(db, note_id, user.id)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: int,
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> Response:
    _get_owned_note(db, note_id, user.id)
    db.execute("DELETE FROM notes WHERE id = ? AND owner_id = ?", (note_id, user.id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
