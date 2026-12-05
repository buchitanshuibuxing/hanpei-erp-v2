import fastapi
from fastapi import Depends, UploadFile, File
from sqlalchemy.orm import Session
@router.post("/customers/import")
def import_customers(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """客户期初导入：列支持 名称/阿语名/国家/城市/地址/联系人/电话/WhatsApp/邮箱/币种/业务员/信用额度。"""
    import re as _re
