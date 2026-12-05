"""初始化种子数据：管理员账号 + 示例产品（真实 OE 数据）。用法：python seed.py"""
import os

from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.core.normalize import normalize_oe
from app.models import BankAccount, Customer, Product, ProductOENumber, User

SAMPLE_PRODUCTS = [
    ("HP-0001", "冷却水泵总成", "Water pump", "25100-03011", "标准盒装", "pcs", 18.60),
    ("HP-0002", "气门室盖垫", "Valve cover gasket", "22441-03050", "标准盒装", "pcs", 3.90),
    ("HP-0003", "活塞环", "Piston ring", "23040-03AA0", "标准盒装", "pcs", 12.80),
    ("HP-0004", "发电机皮带（V带）", "Generator belt", "25212-03980", "吊卡", "pcs", 8.90),
    ("HP-0005", "节温器", "Thermostat", "25500-23010", "标准盒装", "pcs", 4.80),
    ("HP-0006", "氧传感器", "Oxygen sensor", "39210-03720", "彩盒", "pcs", 21.50),
    ("HP-0007", "前轮轴承", "Front wheel bearing", "51720-1C000", "标准盒装", "pcs", 10.60),
    ("HP-0008", "前稳定杆连杆", "Front sway bar link", "54830-0U000", "标准盒装", "pcs", 4.15),
]


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    admin_user = os.getenv("BOOTSTRAP_ADMIN", "admin")
    admin_pass = os.getenv("BOOTSTRAP_PASSWORD", "admin123")
    try:
        if not db.query(User).filter(User.username == admin_user).first():
            db.add(
                User(
                    username=admin_user,
                    password_hash=hash_password(admin_pass),
                    name="管理员",
                    role="管理员",
                )
            )
            print(f"已创建管理员账号 {admin_user}（密码来自 BOOTSTRAP_PASSWORD 或开发默认值，请尽快修改）")
        if not db.query(Product).first():
            for code, cn, en, oe, pkg, unit, price in SAMPLE_PRODUCTS:
                p = Product(
                    code=code,
                    name_cn=cn,
                    name_en=en,
                    package_type=pkg,
                    unit=unit,
                    standard_price=price,
                    currency="USD",
                )
                db.add(p)
                db.flush()
                db.add(
                    ProductOENumber(
                        product_id=p.id,
                        oe_no=oe,
                        oe_norm=normalize_oe(oe),
                        oe_type="OE",
                        is_primary=True,
                    )
                )
            print(f"已写入 {len(SAMPLE_PRODUCTS)} 条示例产品")
        if not db.query(Customer).first():
            db.add(
                Customer(
                    code="CUST-001",
                    name="Alhamdulillah",
                    name_ar="الحمد لله",
                    country="Saudi Arabia",
                    city="Riyadh",
                    address="Al-Aziziyah - Arafat Street",
                    contact_name="",
                    phone="+966 55 263 0078",
                    currency="SAR",
                )
            )
            print("已写入示例客户 Alhamdulillah（利雅得）")
        if not db.query(BankAccount).first():
            db.add(
                BankAccount(
                    name="Banking Circle（丹麦）",
                    beneficiary="Beijing Hanpei International Trade Limited",
                    bank_name="Banking Circle Denmark",
                    bank_address="Lautrupsgade 13-15, 2100 Copenhagen",
                    swift="SXPYDKKK",
                    account_no="DK0989000047635128",
                    account_type="Business Account",
                    memo_requirements="[Buyer Name] [Invoice/Contract Number] [Product]",
                )
            )
            print("已写入示例收款账户 Banking Circle")
        db.commit()
        print("种子数据完成")
    finally:
        db.close()


if __name__ == "__main__":
    main()
