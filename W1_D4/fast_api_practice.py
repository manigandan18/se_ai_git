#demo my first fast api
import fastapi
from fastapi import FastAPI

app = FastAPI()
@app.get("/")
def read_root():
    return {"message": "Hello World"}   

@app.get("/items/{item_id}")
def read_item(item_id: int, q: str = None):
    return {"item_id": item_id, "q": q} 

@app.delete("/items/{item_id}")     # from FastAPI
def remove_item(item_id: int):      # your name, your parameters
    return {"deleted": item_id}