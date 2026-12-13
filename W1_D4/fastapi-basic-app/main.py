# Assignment 4 - Basic FastAPI App
from fastapi import FastAPI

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