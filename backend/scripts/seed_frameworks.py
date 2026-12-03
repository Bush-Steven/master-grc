from sqlalchemy import select

from app.database import SessionLocal
from app.models import Framework


FRAMEWORKS = [
    {
        "code": "ISO27001",
        "name": "ISO/IEC 27001",
        "version": "2022",
        "description": "Information security management systems requirements.",
    },
    {
        "code": "SOC2",
        "name": "SOC 2",
        "version": "2017",
        "description": "Trust Services Criteria for service organization controls.",
    },
    {
        "code": "GDPR",
        "name": "General Data Protection Regulation",
        "version": "2016/679",
        "description": "European Union regulation on personal data protection.",
    },
    {
        "code": "NIST-CSF",
        "name": "NIST Cybersecurity Framework",
        "version": "2.0",
        "description": "Framework for managing and reducing cybersecurity risk.",
    },
]


def seed():
    db = SessionLocal()

    try:
        for item in FRAMEWORKS:
            existing = db.scalar(
                select(Framework).where(
                    Framework.code == item["code"],
                    Framework.version == item["version"],
                )
            )

            if existing:
                print(f"Already exists: {item['code']} {item['version']}")
                continue

            db.add(Framework(**item))
            print(f"Added: {item['code']} {item['version']}")

        db.commit()
        print("Framework seeding completed.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed()
