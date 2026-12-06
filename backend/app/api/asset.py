"""素材接口：水印模板 CRUD / 发帖记录 / 图片批量上传（文件名 OE 匹配）。"""
import os

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.uploads import validate_upload
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.normalize import normalize_oe
from app.database import get_db
from app.models.asset import (
    SocialPost,
    WatermarkTemplate,
    parse_oe_from_filename,
    save_upload,
)
from app.models.product import Product, ProductImage, ProductOENumber
from app.models.user import User

router = APIRouter(prefix="/api/assets", tags=["assets"])


# ---------------- 水印模板（非破坏性：仅导出副本合成，原图不动） ----------------
@router.get("/watermark-templates")
def list_templates(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": t.id,
            "name": t.name,
            "owner_name": t.owner_name,
            "content_text": t.content_text,
            "position": t.position,
            "opacity": t.opacity,
            "font_size": t.font_size,
            "color": t.color,
            "is_active": t.is_active,
        }
        for t in db.query(WatermarkTemplate).order_by(WatermarkTemplate.id).all()
    ]


@router.post("/watermark-templates")
def create_template(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    t = WatermarkTemplate(
        name=body.get("name", "新模板"),
        owner_name=body.get("owner_name", ""),
        content_text=body.get("content_text", ""),
        position=body.get("position", "TILED"),
        opacity=int(body.get("opacity", 85)),
        font_size=int(body.get("font_size", 12)),
        color=body.get("color", "#FFFFFF"),
    )
    db.add(t)
    db.commit()
    return {"id": t.id}


@router.put("/watermark-templates/{tid}")
def update_template(tid: int, body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    t = db.get(WatermarkTemplate, tid)
    if not t:
        raise HTTPException(status_code=404, detail="模板不存在")
    for k in ("name", "content_text", "position", "color", "owner_name"):
        if k in body:
            setattr(t, k, body[k])
    for k in ("opacity", "font_size"):
        if k in body:
            setattr(t, k, int(body[k]))
    if "is_active" in body:
        t.is_active = bool(body["is_active"])
    db.commit()
    return {"id": t.id}


@router.delete("/watermark-templates/{tid}")
def delete_template(tid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    t = db.get(WatermarkTemplate, tid)
    if t:
        db.delete(t)
        db.commit()
    return {"ok": True}


# ---------------- 发帖记录（素材→发帖→线索归因闭环） ----------------
@router.get("/posts")
def list_posts(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": p.id,
            "channel": p.channel,
            "post_url": p.post_url,
            "content": p.content,
            "image_refs": p.image_refs,
            "user_name": p.user_name,
            "posted_at": p.posted_at.isoformat() if p.posted_at else "",
            "created_at": p.created_at.isoformat() if p.created_at else "",
        }
        for p in db.query(SocialPost).order_by(SocialPost.id.desc()).limit(100).all()
    ]


@router.post("/posts")
def create_post(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from datetime import datetime

    p = SocialPost(
        channel=body.get("channel", "FACEBOOK"),
        post_url=body.get("post_url", ""),
        content=body.get("content", ""),
        image_refs=body.get("image_refs", ""),
        user_name=user.name or user.username,
        posted_at=datetime.fromisoformat(body["posted_at"]) if body.get("posted_at") else datetime.utcnow(),
    )
    db.add(p)
    db.commit()
    return {"id": p.id}


# ---------------- 图片批量上传（文件名含 OE 号自动匹配） ----------------
@router.post("/images/upload")
def upload_images(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """批量上传图片：文件名解析 OE 号自动挂到产品；未匹配进待处理。"""
    for _up in files:
        validate_upload(_up)
    matched = []
    unmatched = []
    for f in files:
        filename = f.filename or ""
        oe_raw = parse_oe_from_filename(filename)
        product = None
        if oe_raw:
            link = (
                db.query(ProductOENumber)
                .filter(ProductOENumber.oe_norm == normalize_oe(oe_raw))
                .first()
            )
            if link:
                product = db.get(Product, link.product_id)
        path = save_upload(f.file.read(), filename)
        if product:
            img = ProductImage(
                product_id=product.id,
                source="LOCAL",
                file_path=path,
                thumb_path=path,
                is_main=not any(i.is_main for i in product.images),
                filename=filename,
            )
            db.add(img)
            matched.append({"filename": filename, "oe": oe_raw, "product": product.code})
        else:
            unmatched.append({"filename": filename, "oe": oe_raw})
    db.commit()
    return {"matched": matched, "unmatched": unmatched}


@router.get("/images/{product_id}")
def list_images(product_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    imgs = db.query(ProductImage).filter(ProductImage.product_id == product_id).all()
    return [
        {
            "id": i.id,
            "filename": i.filename,
            "file_path": i.file_path,
            "is_main": i.is_main,
            "source": i.source,
        }
        for i in imgs
    ]


@router.get("/images/{product_id}/file/{image_id}")
def get_image_file(
    product_id: int,
    image_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    from fastapi.responses import FileResponse

    img = db.get(ProductImage, image_id)
    if not img or not os.path.exists(img.file_path):
        raise HTTPException(status_code=404, detail="图片不存在")
    return FileResponse(img.file_path)
