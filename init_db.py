# init_db.py
from sqlmodel import Session, select
from database import engine, create_db_and_tables
from models import Organization, APIKey
import uuid


def init():
    create_db_and_tables()

    with Session(engine) as session:
        # 1. Check if we already have data
        existing_org = session.exec(select(Organization)).first()
        if existing_org:
            print(f"Database already seeded. Using Org: {existing_org.name}")
            return

        # 2. Create Test Organization
        test_org = Organization(
            id="org_test_123",
            name="Acme Corp (Test)",
            slug="acme-corp",
            tier="free"
        )
        session.add(test_org)

        # 3. Create Test API Key
        # In production, generate a secure random string here!
        test_key = APIKey(
            key="sk_test_12345",
            org_id=test_org.id,
            name="Default Dev Key"
        )
        session.add(test_key)

        session.commit()

        print("✅ Database initialized!")
        print(f"   Org ID:  {test_org.id}")
        print(f"   API Key: {test_key.key}")


if __name__ == "__main__":
    init()