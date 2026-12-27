"""知识库服务（阶段 3）：资料入库与轻量检索，答疑时作为参考上下文。"""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models import KnowledgeDoc
from ..schemas import KnowledgeIn


def doc_dict(row: KnowledgeDoc) -> dict:
    return {
        "id": row.id,
        "title": row.title,
        "content": row.content,
        "created_at": row.created_at,
    }


def list_docs(db: Session, user_id: int) -> list:
    rows = (
        db.query(KnowledgeDoc)
        .filter(KnowledgeDoc.user_id == user_id)
        .order_by(KnowledgeDoc.id.desc())
        .all()
    )
    return [doc_dict(r) for r in rows]


def create_doc(db: Session, user, data: KnowledgeIn) -> dict:
    title = (data.title or "").strip()[:120] or "未命名资料"
    content = (data.content or "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="资料正文不能为空")
    row = KnowledgeDoc(user_id=user.id, title=title, content=content)
    db.add(row)
    db.commit()
    db.refresh(row)
    return doc_dict(row)


def delete_doc(db: Session, user, doc_id: int) -> dict:
    row = db.get(KnowledgeDoc, doc_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="资料不存在")
    db.delete(row)
    db.commit()
    return {"id": doc_id, "deleted": True}


def _bigrams(text: str):
    t = "".join((text or "").split())
    return {t[i : i + 2] for i in range(len(t) - 1)}


def retrieve(db: Session, user_id: int, query: str, top_k: int = 2) -> list:
    """按字符二元组重合度做轻量检索；没有相关资料时返回空列表。"""
    docs = db.query(KnowledgeDoc).filter(KnowledgeDoc.user_id == user_id).all()
    if not docs:
        return []
    q = _bigrams(query)
    if not q:
        return []
    scored = []
    for doc in docs:
        content = doc.content or ""
        for start in range(0, max(1, len(content) - 150), 180):
            chunk = content[start : start + 200].strip()
            if not chunk:
                continue
            overlap = len(q & _bigrams(chunk))
            if overlap >= 2:
                scored.append((overlap, doc.title, chunk))
    scored.sort(key=lambda item: -item[0])
    seen, out = set(), []
    for _, title, chunk in scored:
        if title in seen:
            continue
        seen.add(title)
        out.append({"title": title, "snippet": chunk[:160]})
        if len(out) >= top_k:
            break
    return out