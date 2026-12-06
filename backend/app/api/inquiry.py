"""询价单识别接口：上传 PDF/图片 → 解析 OE/数量/品名行。"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.uploads import validate_upload
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database import get_db
from app.models.finance import Setting
from app.models.user import User
from app.services.recognize import extract_pdf_text, ocr_image, parse_inquiry_lines

router = APIRouter(prefix="/api/inquiry", tags=["inquiry"])


@router.post("/recognize")
def recognize(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """识别询价单（PDF 文本解析 / 图片走 OCR 适配层）→ 返回 OE/数量/品名行。"""
    validate_upload(file)
    raw = file.file.read()
    name = (file.filename or "").lower()
    if name.endswith(".pdf"):
        text = extract_pdf_text(raw)
        if not text.strip():
            raise HTTPException(
                status_code=422,
                detail="PDF 无文本层（可能是扫描件）：请配置 OCR 服务后上传图片版，或改用 Excel/粘贴",
            )
    elif name.endswith((".png", ".jpg", ".jpeg", ".webp")):
        api_url = db.query(Setting).filter(Setting.key == "ocr_api_url").first()
        api_key = db.query(Setting).filter(Setting.key == "ocr_api_key").first()
        try:
            text = ocr_image(raw, api_url.value if api_url else "", api_key.value if api_key else "")
        except RuntimeError as e:
            raise HTTPException(status_code=400, detail=str(e))
    else:
        raise HTTPException(status_code=400, detail="仅支持 PDF 或图片（PNG/JPG）")

    rows = parse_inquiry_lines(text)
    if not rows:
        raise HTTPException(status_code=422, detail="未识别到 OE 号行，请检查文件内容或改用粘贴")
    return {"rows": rows, "text_preview": text[:500]}
