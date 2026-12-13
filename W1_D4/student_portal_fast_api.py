# main.py
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Welcome to my API"}

@app.get("/greet/{name}")              # path parameter
def greet(name: str):
    return {"greeting": f"Hello {name}"}

@app.get("/square")                    # query parameter: /square?n=4
def square(n: int):
    return {"result": n * n}

class Student(BaseModel):
    name: str
    mark: int

@app.post("/students")
def add_student(s: Student):
    return {"saved": s.name, "mark": s.mark}