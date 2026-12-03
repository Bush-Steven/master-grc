from sqlalchemy import select

from app.database import SessionLocal
from app.models import Control, Framework


CONTROLS = {
    "ISO27001": [
        ("A.5.1", "Information security policies", "Establish and maintain approved information security policies.", "Organizational"),
        ("A.5.15", "Access control", "Define and apply rules for controlling access to information and assets.", "Organizational"),
        ("A.8.8", "Management of technical vulnerabilities", "Identify, assess, and address technical vulnerabilities.", "Technological"),
    ],
    "SOC2": [
        ("CC6.1", "Logical and physical access controls", "Implement controls to restrict access to protected information and systems.", "Common Criteria"),
        ("CC7.2", "System monitoring", "Monitor systems and identify anomalies that may indicate security events.", "Common Criteria"),
        ("CC8.1", "Change management", "Authorize, document, and manage changes to systems and infrastructure.", "Common Criteria"),
    ],
    "GDPR": [
        ("ART.5", "Principles relating to processing", "Apply data protection principles to personal data processing.", "Principles"),
        ("ART.25", "Data protection by design and by default", "Integrate appropriate data protection measures into processing activities.", "Data Protection"),
        ("ART.32", "Security of processing", "Apply appropriate technical and organizational measures to protect personal data.", "Security"),
    ],
    "NIST-CSF": [
        ("GV.PO", "Policy", "Establish, communicate, and enforce cybersecurity policies.", "Govern"),
        ("ID.AM", "Asset Management", "Identify and manage assets that enable the organization to achieve its objectives.", "Identify"),
        ("PR.AA", "Identity Management, Authentication, and Access Control", "Manage identities and control access to systems and assets.", "Protect"),
    ],
}


def seed():
    db = SessionLocal()
    try:
        for code, controls in CONTROLS.items():
            framework = db.scalar(
                select(Framework).where(
                    Framework.code == code,
                    Framework.is_active.is_(True),
                )
            )

            if framework is None:
                print(f"Framework not found: {code}")
                continue

            for control_code, title, description, category in controls:
                existing = db.scalar(
                    select(Control).where(
                        Control.framework_id == framework.id,
                        Control.code == control_code,
                    )
                )

                if existing:
                    print(f"Already exists: {code} {control_code}")
                    continue

                db.add(
                    Control(
                        framework_id=framework.id,
                        code=control_code,
                        title=title,
                        description=description,
                        category=category,
                    )
                )
                print(f"Added: {code} {control_code}")

        db.commit()
        print("Control seeding completed.")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
