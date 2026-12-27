from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..schemas import ChatIn
from ..services import chat_service

router = APIRouter(prefix="/api/chat", tags=["对话"])


@router.post("")
async def chat(payload: ChatIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return await chat_service.chat(db, user, payload)


@router.get("/conversations")
def conversations(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return chat_service.list_conversations(db, user.id)


@router.get("/history")
def history(conversation_id: int = Query(...), db: Session = Depends(get_db), user=Depends(get_current_user)):
    return chat_service.history(db, user, conversation_id)