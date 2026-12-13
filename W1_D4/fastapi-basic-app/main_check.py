# Assignment 4 - Basic FastAPI App
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# 1. Create the app
app = FastAPI()


# 2. GET /  -> return a welcome message as JSON
@app.get("/")
def home():
    return {"message": "Hello, FastAPI"}
     


# 3. GET /greet/{name}  -> return a greeting containing the name
@app.get("/greet/{name}")
def greet(name: str):
    return {"greeting": f"Hello, {name}"}

# ---------- CRUD practice: students ----------
# Data lives in memory, so it resets when the server restarts.


class Student(BaseModel):
    name: str
    mark: int


class StudentUpdate(BaseModel):
    name: str | None = None
    mark: int | None = None


students = {
    1: {"name": "Mani", "mark": 85},
    2: {"name": "Suga", "mark": 72},
    3: {"name": "Manoj", "mark": 90},
    4: {"name": "AV", "mark": 65},
    5: {"name": "Ravi", "mark": 78},
}


def find_student(student_id: int):
    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")
    return students[student_id]


# CREATE
@app.post("/students", status_code=201)
def create_student(student: Student):
    new_id = max(students, default=0) + 1
    students[new_id] = student.model_dump()
    return {"id": new_id, **students[new_id]}


# READ all
@app.get("/students")
def list_students():
    return [{"id": student_id, **data} for student_id, data in students.items()]


# READ one
@app.get("/students/{student_id}")
def get_student(student_id: int):
    return {"id": student_id, **find_student(student_id)}


# UPDATE: replace the whole record
@app.put("/students/{student_id}")
def replace_student(student_id: int, student: Student):
    find_student(student_id)
    students[student_id] = student.model_dump()
    return {"id": student_id, **students[student_id]}


# UPDATE: change only the fields you send
@app.patch("/students/{student_id}")
def update_student(student_id: int, changes: StudentUpdate):
    record = find_student(student_id)
    record.update(changes.model_dump(exclude_unset=True, exclude_none=True))
    return {"id": student_id, **record}


# DELETE
@app.delete("/students/{student_id}")
def delete_student(student_id: int):
    find_student(student_id)
    return {"deleted": {"id": student_id, **students.pop(student_id)}}

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main_check:app", host="127.0.0.1", port=8001, reload=True)
