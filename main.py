from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Path, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from connections import Avengers, Base, engine, get_db


class AvengerInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    superpower: str = Field(min_length=1, max_length=255)
    team: str = Field(default="Avengers", min_length=1, max_length=100)


class AvengerResponse(AvengerInput):
    id: int

    model_config = ConfigDict(from_attributes=True)


class AvengerPage(BaseModel):
    items: list[AvengerResponse]
    total: int
    skip: int
    limit: int


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(lifespan=lifespan)

DatabaseSession = Annotated[Session, Depends(get_db)]
AvengerId = Annotated[int, Path(gt=0)]


@app.get("/avengers", response_model=AvengerPage)
def list_avengers(
    db: DatabaseSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    name: Annotated[str | None, Query(min_length=1)] = None,
    superpower: Annotated[str | None, Query(min_length=1)] = None,
    team: Annotated[str | None, Query(min_length=1)] = None,
    sort_by: Literal["id", "name", "superpower", "team"] = "id",
    sort_order: Literal["asc", "desc"] = "asc",
) -> AvengerPage:
    filters = tuple(
        column.ilike(f"%{value}%")
        for column, value in (
            (Avengers.name, name),
            (Avengers.superpower, superpower),
            (Avengers.team, team),
        )
        if value is not None
    )
    count_statement = (
        select(func.count()).select_from(Avengers).where(*filters)
    )
    total = db.execute(count_statement).scalar_one()

    sort_column = {
        "id": Avengers.id,
        "name": Avengers.name,
        "superpower": Avengers.superpower,
        "team": Avengers.team,
    }[sort_by]
    sort_expression = (
        sort_column.asc() if sort_order == "asc" else sort_column.desc()
    )
    statement = (
        select(Avengers)
        .where(*filters)
        .order_by(sort_expression)
        .offset(skip)
        .limit(limit)
    )
    if sort_by != "id":
        statement = statement.order_by(Avengers.id.asc())

    return AvengerPage(
        items=list(db.scalars(statement).all()),
        total=total,
        skip=skip,
        limit=limit,
    )


@app.get("/avengers/{avenger_id}", response_model=AvengerResponse)
def get_avenger(avenger_id: AvengerId, db: DatabaseSession) -> Avengers:
    avenger = db.get(Avengers, avenger_id)
    if avenger is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avenger not found",
        )
    return avenger


@app.post(
    "/avengers",
    response_model=AvengerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_avenger(avenger_data: AvengerInput, db: DatabaseSession) -> Avengers:
    avenger = Avengers(**avenger_data.model_dump())
    db.add(avenger)
    db.commit()
    db.refresh(avenger)
    return avenger


@app.put("/avengers/{avenger_id}", response_model=AvengerResponse)
def update_avenger(
    avenger_id: AvengerId,
    avenger_data: AvengerInput,
    db: DatabaseSession,
) -> Avengers:
    avenger = db.get(Avengers, avenger_id)
    if avenger is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avenger not found",
        )

    for field, value in avenger_data.model_dump().items():
        setattr(avenger, field, value)
    db.commit()
    db.refresh(avenger)
    return avenger


@app.delete("/avengers/{avenger_id}", response_model=AvengerResponse)
def delete_avenger(
    avenger_id: AvengerId,
    db: DatabaseSession,
) -> AvengerResponse:
    avenger = db.get(Avengers, avenger_id)
    if avenger is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Avenger not found",
        )

    response = AvengerResponse.model_validate(avenger)
    db.delete(avenger)
    db.commit()
    return response
