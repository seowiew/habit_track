from datetime import date, timedelta

from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Date, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session


DATABASE_URL = "sqlite:///./habits.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    created_at = Column(Date, default=date.today)
    last_done = Column(Date, nullable=True)
    streak = Column(Integer, default=0)


Base.metadata.create_all(bind=engine)

# ---------- FASTAPI ----------

app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



class HabitCreate(BaseModel):
    name: str




@app.post("/habits")
def create_habit(habit: HabitCreate, db: Session = Depends(get_db)):
    new_habit = Habit(name=habit.name)
    db.add(new_habit)
    db.commit()
    db.refresh(new_habit)
    return new_habit


@app.get("/habits")
def get_habits(db: Session = Depends(get_db)):
    return db.query(Habit).all()


@app.post("/habits/{habit_id}/done")
def mark_done(habit_id: int, db: Session = Depends(get_db)):
    habit = db.query(Habit).filter(Habit.id == habit_id).first()

    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    today = date.today()

    if habit.last_done == today:
        return {"message": "Already marked today"}

    if habit.last_done == today - timedelta(days=1):
        habit.streak += 1
    else:
        habit.streak = 1

    habit.last_done = today
    db.commit()

    return {
        "id": habit.id,
        "name": habit.name,
        "streak": habit.streak,
        "last_done": habit.last_done
    }

@app.delete("/habits/{habit_id}")
def delete_habit(habit_id: int, db: Session = Depends(get_db)):
    habit = db.query(Habit).filter(Habit.id == habit_id).first()

    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    db.delete(habit)
    db.commit()

    return {"message": "Habit deleted"}