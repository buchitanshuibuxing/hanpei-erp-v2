"""客户与银行账户接口（MVP 简版；完整 CRM 随二期扩展）。"""
from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.uploads import validate_upload
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.deps import cost_masked, data_scoped, get_current_user
from app.database import get_db
from app.models.customer import BankAccount, Customer
from app.models.user import User
from app.schemas.quotation import BankAccountIn, BankAccountOut, CustomerIn, CustomerOut

router = APIRouter(prefix="/api", tags=["customers"])


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(
    keyword: str = "",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = db.query(Customer).filter(Customer.deleted_at.is_(None))
    if data_scoped(user):
        # 数据权限：业务员只看自己名下客户
        q = q.filter(Customer.owner_name == (user.name or user.username))
    if keyword:
        kw = f"%{keyword}%"
        q = q.filter(or_(Customer.name.ilike(kw), Customer.name_ar.ilike(kw), Customer.code.ilike(kw)))
    return q.order_by(Customer.id.desc()).limit(100).all()


@router.post("/customers", response_model=CustomerOut)
def create_customer(
    body: CustomerIn,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    from datetime import datetime

    data = body.model_dump()
    if not data.get("code"):
        code = f"C-{datetime.now().strftime('%y%m%d%H%M%S')}"
        if db.query(Customer).filter(Customer.code == code).first():
            code = f"{code}-{db.query(Customer).count() + 1}"
        data["code"] = code
    cust = Customer(**data)
    db.add(cust)
    db.commit()
    db.refresh(cust)
    return cust


@router.post("/customers/import")
def import_customers(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """客户期初导入：列支持 名称/阿语名/国家/城市/地址/联系人/电话/WhatsApp/邮箱/币种/业务员/信用额度。"""
    validate_upload(file)
    import re as _re

    from openpyxl import load_workbook

    if not (file.filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="仅支持 .xlsx 文件")
    wb = load_workbook(file.file, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows_iter = ws.iter_rows(values_only=True)
    header = next(rows_iter, None)
    if not header:
        raise HTTPException(status_code=400, detail="琛ㄦ牸涓虹┖")
    aliases = {
        "name": {"名称", "客户名称", "name", "公司名称"},
        "name_ar": {"阿语名", "阿拉伯语", "name_ar"},
        "country": {"国家", "country"},
        "city": {"鍩庡競", "city"},
        "address": {"鍦板潃", "address"},
        "contact_name": {"联系人", "contact"},
        "phone": {"电话", "手机", "phone", "tel"},
        "whatsapp": {"whatsapp", "whats app", "微信"},
        "email": {"邮箱", "email"},
        "currency": {"币种", "currency"},
        "owner_name": {"业务员", "归属", "owner"},
        "credit_limit": {"信用额度", "credit"},
        "credit_days": {"账期", "账期天数", "credit days", "credit_days"},
    }
    colmap = {}
    for idx, h in enumerate(header):
        key = str(h or "").strip().lower().replace("\n", " ")
        for target, names in aliases.items():
            if key in names and target not in colmap:
                colmap[target] = idx
    if "name" not in colmap:
        raise HTTPException(status_code=400, detail="未识别到『名称』列")
    created = skipped = 0
    for row_no, row in enumerate(rows_iter, start=2):
        def cell(k):
            i = colmap.get(k)
            if i is None or i >= len(row):
                return None
            v = row[i]
            return v.strip() if isinstance(v, str) else v

        name = cell("name")
        if not name:
            skipped += 1
            continue
        code = f"C-{datetime.now().strftime('%y%m%d%H%M%S')}-{row_no}"
        cust = Customer(
            code=code,
            name=str(name),
            name_ar=str(cell("name_ar") or ""),
            country=str(cell("country") or ""),
            city=str(cell("city") or ""),
            address=str(cell("address") or ""),
            contact_name=str(cell("contact_name") or ""),
            phone=str(cell("phone") or ""),
            whatsapp=str(cell("whatsapp") or ""),
            email=str(cell("email") or ""),
            currency=str(cell("currency") or "USD"),
            owner_name=str(cell("owner_name") or ""),
            credit_limit=float(cell("credit_limit") or 0),
            credit_days=int(float(cell("credit_days") or 0)),
        )
        db.add(cust)
        created += 1
    from app.services.notify import audit

    audit(db, user.username, "客户期初导入", "CUSTOMER", file.filename, f"新增 {created} 跳过 {skipped}")
    db.commit()
    return {"created": created, "skipped": skipped}


@router.post("/customers/{customer_id}/portal")
def create_portal_account(
    customer_id: int,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """为客户开通门户账号（客户自助查单）。已存在则重置密码。"""
    from app.core.security import hash_password
    from app.models.portal import PortalAccount

    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(status_code=404, detail="客户不存在")
    username = (body.get("username") or "").strip()
    acc = db.query(PortalAccount).filter(PortalAccount.customer_id == customer_id).first()
    if not acc:
        username = username or f"cust{customer_id}"
        acc = PortalAccount(customer_id=customer_id, username=username, password_hash=hash_password(body.get("password") or "123456"))
        db.add(acc)
    else:
        if username:
            acc.username = username
        else:
            username = acc.username
        acc.password_hash = hash_password(body.get("password") or "123456")
        acc.is_active = True
    from app.services.notify import audit

    audit(db, user.username, "开通门户账号", "PORTAL", c.name, username)
    db.commit()
    return {"username": acc.username, "password": body.get("password") or "123456"}


@router.put("/customers/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    body: CustomerIn,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    cust = db.get(Customer, customer_id)
    if not cust:
        raise HTTPException(status_code=404, detail="客户不存在")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(cust, k, v)
    db.commit()
    db.refresh(cust)
    return cust


@router.get("/bank-accounts", response_model=list[BankAccountOut])
def list_banks(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(BankAccount).filter(BankAccount.is_active.is_(True)).all()


@router.post("/bank-accounts", response_model=BankAccountOut)
def create_bank(
    body: BankAccountIn,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    bank = BankAccount(**body.model_dump())
    db.add(bank)
    db.commit()
    db.refresh(bank)
    return bank
