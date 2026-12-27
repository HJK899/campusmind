from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..schemas import KnowledgeIn
from ..services import knowledge_service

router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


@router.get("")
def list_docs(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return knowledge_service.list_docs(db, user.id)


@router.post("")
def create_doc(data: KnowledgeIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return knowledge_service.create_doc(db, user, data)


@router.delete("/{doc_id}")
def delete_doc(doc_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return knowledge_service.delete_doc(db, user, doc_id)