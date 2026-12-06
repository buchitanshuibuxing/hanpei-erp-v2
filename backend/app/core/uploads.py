"""上传校验：大小上限 + 扩展名白名单（单端口直跑时不再只靠 Nginx 50m）。"""
import os

from fastapi import HTTPException, UploadFile

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(20 * 1024 * 1024)))

ALLOWED_EXT = {
    ".xlsx", ".xls", ".xlsm", ".csv", ".pdf", ".txt", ".json",
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp",
    ".doc", ".docx", ".zip", ".eml", ".msg",
}


def validate_upload(file: UploadFile) -> UploadFile:
    name = (file.filename or "").lower()
    ext = os.path.splitext(name)[1]
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=415, detail=f"不支持的文件类型：{ext or '未知'}")
    size = getattr(file, "size", None)
    if size and size > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="上传文件过大")
    return file
