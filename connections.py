
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, String
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Mapped, mapped_column
import os


class Base(DeclarativeBase):
    pass


class Avengers(Base):
    __tablename__ = "avengers"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    superpower: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    team: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="Avengers"
    )


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file")


engine = create_engine(
    DATABASE_URL,
    echo=True,
    pool_pre_ping=True
)


with engine.connect() as connection:
    version = connection.execute(text("SELECT version()")).fetchone()
    print(f"Connected to database: {version[0]}")


Base.metadata.create_all(bind=engine)


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


with SessionLocal() as db:

    if db.get(Avengers, 1) is None:
        iron_man = Avengers(
            id=1,
            name="Iron Man",
            superpower="Genius-level intellect",
            team="Avengers"
        )

        db.add(iron_man)
        db.commit()

        print("Iron Man added successfully!")
    else:
        print("Iron Man already exists!")


with SessionLocal() as db:

    avengers = db.query(Avengers).all()

    for avenger in avengers:
        print(
            f"ID: {avenger.id} | "
            f"Name: {avenger.name} | "
            f"Superpower: {avenger.superpower} | "
            f"Team: {avenger.team}"
        )


engine.dispose()
