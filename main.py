from enum import Enum
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="FastAPI Todo App",
    description="A simple Todo API built with FastAPI and Pydantic.",
    version="1.0.0",
)


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TodoBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=100, description="Title of the todo")
    description: Optional[str] = Field(default=None, max_length=500, description="Optional details")
    priority: Priority = Field(default=Priority.MEDIUM, description="Task priority level")
    completed: bool = Field(default=False, description="Whether the todo is completed")
    user_id: str = Field(..., min_length=1, description="Owner user ID")


class TodoCreate(TodoBase):
    pass


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
    priority: Optional[Priority] = None
    completed: Optional[bool] = None


class Todo(TodoCreate):
    todo_id: int = Field(..., gt=0, description="Unique identifier for the todo")


# Hardcoded initial todos created as TodoCreate objects
seed_todos: List[TodoCreate] = [
    TodoCreate(
        title="Set up FastAPI project",
        description="Create main.py with Pydantic models and routes",
        priority=Priority.HIGH,
        completed=True,
        user_id="alice",
    ),
    TodoCreate(
        title="Write unit tests",
        description="Test CRUD endpoints and user authorization checks",
        priority=Priority.MEDIUM,
        completed=False,
        user_id="alice",
    ),
    TodoCreate(
        title="Review pull request",
        description="Check API response schemas and status codes",
        priority=Priority.LOW,
        completed=False,
        user_id="bob",
    ),
]

todos_db: List[Todo] = [
    Todo(todo_id=idx, **todo.model_dump())
    for idx, todo in enumerate(seed_todos, start=1)
]
next_todo_id = len(todos_db) + 1


def _find_todo_index(todo_id: int) -> int:
    for idx, todo in enumerate(todos_db):
        if todo.todo_id == todo_id:
            return idx
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Todo with id {todo_id} not found",
    )


@app.get("/users/{user_id}/todos", response_model=List[Todo])
def get_todos_by_user(
    user_id: str,
    current_user: str = Query(..., description="Authenticated user ID"),
) -> List[Todo]:
    if user_id != current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view another user's todos",
        )
    return [todo for todo in todos_db if todo.user_id == user_id]


@app.post("/todos", response_model=Todo, status_code=status.HTTP_201_CREATED)
def create_todo(todo: TodoCreate) -> Todo:
    global next_todo_id
    new_todo = Todo(todo_id=next_todo_id, **todo.model_dump())
    next_todo_id += 1
    todos_db.append(new_todo)
    return new_todo


@app.put("/todos/{todo_id}", response_model=Todo)
def update_todo(
    todo_id: int,
    todo_update: TodoUpdate,
    current_user: str = Query(..., description="Authenticated user ID"),
) -> Todo:
    idx = _find_todo_index(todo_id)
    existing_todo = todos_db[idx]

    if existing_todo.user_id != current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update another user's todo",
        )

    updates = todo_update.model_dump(exclude_unset=True)
    updated_todo = existing_todo.model_copy(update=updates)
    todos_db[idx] = updated_todo
    return updated_todo


@app.delete("/todos/{todo_id}", status_code=status.HTTP_200_OK)
def delete_todo(
    todo_id: int,
    current_user: str = Query(..., description="Authenticated user ID"),
) -> dict:
    idx = _find_todo_index(todo_id)
    existing_todo = todos_db[idx]

    if existing_todo.user_id != current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete another user's todo",
        )

    deleted = todos_db.pop(idx)
    return {"message": f"Todo {deleted.todo_id} deleted successfully"}
