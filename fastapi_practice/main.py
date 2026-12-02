from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import SQLModel, Field, create_engine, Session, select, Relationship
from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import jwt
import httpx
import logging
import time
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

trace.set_tracer_provider(TracerProvider())
tracer_provider = trace.get_tracer_provider()
tracer_provider.add_span_processor(
    SimpleSpanProcessor(ConsoleSpanExporter())
)
FastAPIInstrumentor.instrument_app(app)




@app.get("/")
def home():
    return{"massege":"welcome to homepage"}

@app.get("/ping")
def ping():
    return{
        "massege": "API is Working now"
    }

@app.get("/echo/{word}")
def word(word):
    return {
        "word": "apple"[:: -1]
    }

@app.get("/echo/{number}")
def number():
    return{
        "int":[1,2,3,4,5]
    }
@app.get("/number/{number}")
def get_number(number:int):
    return{
        "number": 45
    }

@app.get("/tax")
def calculated_tax(amount: float, rate: float =0.17):
    tax= amount*rate
    total= amount+ tax
    return{
        "tax":tax,
        "total":total
    }

@app.post("/product", status_code=201)
def  create_product():
    return{
        "massage":"product has been created successfully"
    }

#                                         # DAY2

class product(BaseModel):
    name:str
    price:float
    
@app.post("/product")
def create_product(product: product):
     return product

class students(BaseModel):
    name:str
    age:int
    email:str



@app.post("/students")
def create_students(students:students):
    return students

@app.get("/students/profiles",response_model=students)
def get_students():
    return{
        "name":"Ali",
        "age":23,
        "email":"ali@gmail.com",
        
    }


def get_current_user():
    return "Ali"
@app.get("/profiles")
def get_profiles(user:str= Depends(get_current_user)):
    return {"user":user}



@app.get("/product/{product_id}")
def product(product_id:int):
    if product_id != 1:
        raise HTTPException(
        status_code=404,
        detail="Product is not Found"
        )
    
    return{"product":"Gucci", "price":345}

                # ------------------DAY#3---------------------


class Student( SQLModel , table=True):
    id: int | None=Field(default=None ,primary_key=True)
    name:str
    age:int
    email:str
    phone:str |None=None

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str
    email: str
    hashed_password: str
    notes: list["Note"] = Relationship(back_populates="user")

class UserCreate(SQLModel):
    username: str
    email: str
    password: str

class Note(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    content: str
    user_id: int = Field(foreign_key="user.id")
    user: User = Relationship(back_populates="notes")

class SummarizeRequest(SQLModel):
    text: str


class SummarizeResponse(SQLModel):
    summary: str

class AskRequest(SQLModel):
    question: str


class AskResponse(SQLModel):
    answer: str
    sources: list[int]


sqlite_file_name="student.db"
sqlite_url=f"sqlite:///{sqlite_file_name}"
engine=create_engine(sqlite_url ,echo=True)


def get_session():
    with Session(engine) as session:
         yield  session
@app.get("/student")
def get_students(session:Session= Depends(get_session)):
    return{
       "msg": "Database is connected"
    }
@app.post("/students")
def create_student(student: Student, session: Session = Depends(get_session)):
    session.add(student)
    session.commit()
    session.refresh(student)
    return student
@app.get("/all-students")
def get_all_students(session: Session = Depends(get_session)):
    students = session.exec(select(Student)).all()
    return students

@app.get("/students/{student_id}")
def get_student(student_id: int, session: Session = Depends(get_session)):
    student = session.get(Student, student_id)
    if student is None:
        raise HTTPException(
        status_code=404,
        detail="student is not Found"
        )
    
    return student

@app.put("/students/{student_id}")
def update_student(student_id: int, session: Session = Depends(get_session)):
    student = session.get(Student, student_id)
    if student is None:
        raise HTTPException(
        status_code=404,
        detail="student is not Found"
        )
    
    
    student.age=23
    session.add(student)
    session.commit()
    session.refresh(student)
    return student

@app.delete("/students/{student_id}")
def delete_student(student_id: int, session: Session = Depends(get_session)):
    student = session.get(Student, student_id)
    if student is None:
        raise HTTPException(
        status_code=404,
        detail="student is not Found"
        )
    
    
  
    session.delete(student)
    session.commit()

    return {"message": "Student deleted successfully"}

                        #   ------------DAY#4-----------------------



password_hash = PasswordHash.recommended()

def hash_password(password: str):
    return password_hash.hash(password)

def verify_password(plain_password: str, hashed_password: str):
    return password_hash.verify(plain_password, hashed_password)
# @app.post("/register")
# def register_user(user: User, session: Session = Depends(get_session)):
#     hashed_password = hash_password(user.hashed_password)

#     new_user = User(
#         username=user.username,
#         email=user.email,
#         hashed_password=hashed_password
#     )

#     session.add(new_user)
#     session.commit()
#     session.refresh(new_user)

#     return {
#         "message": "User registered successfully",
#         "username": new_user.username,
#         "email": new_user.email
#     }
@app.post("/register")
def register_user(user: UserCreate, session: Session = Depends(get_session)):
    statement = select(User).where(User.username == user.username)
    existing_user = session.exec(statement).first()

    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    statement = select(User).where(User.email == user.email)
    existing_email = session.exec(statement).first()

    if existing_email:
        raise HTTPException(status_code=400, detail="Email already exists")

    hashed_password = hash_password(user.password)

    new_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password
    )

    session.add(new_user)
    session.commit()
    session.refresh(new_user)

    return {
        "message": "User registered successfully",
        "username": new_user.username,
        "email": new_user.email
    }
# @app.post("/login")
# def login_user(username: str, password: str, session: Session = Depends(get_session)):
#     statement = select(User).where(User.username == username)
#     user = session.exec(statement).first()

#     if user is None:
#         raise HTTPException(status_code=404, detail="User not found")

#     if not verify_password(password, user.hashed_password):
#         raise HTTPException(status_code=401, detail="Incorrect password")

#     # return {
#     #     "message": "Login successful",
#     #     "username": user.username
#     # }
#     access_token = create_access_token(user.username)

#     return {
#     "access_token": access_token,
#     "token_type": "bearer"
# }



# import jwt
# from datetime import datetime, timedelta, timezone

# SECRET_KEY = "my-secret-key-change-later"
# ALGORITHM = "HS256"

# def create_access_token(username: str):
#     payload = {
#         "sub": username,
#         "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
#     }

#     token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
#     return token

# from fastapi.security import OAuth2PasswordBearer

# oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# def get_current_user(token: str = Depends(oauth2_scheme)):
#     try:
#         payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
#         username = payload.get("sub")

#         if username is None:
#             raise HTTPException(status_code=401, detail="Invalid token")

#         return username

#     except jwt.InvalidTokenError:
#         raise HTTPException(status_code=401, detail="Invalid token")

# @app.get("/protected")
# def protected_route(user: str = Depends(get_current_user)):
#     return {
#         "message": "Welcome! You are authenticated.",
#         "username": user
#     }


SECRET_KEY = "my-secret-key-change-later"
ALGORITHM = "HS256"

def create_access_token(username: str):
    payload = {
        "sub": username,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


# @app.post("/login")
# def login_user(username: str, password: str, session: Session = Depends(get_session)):
#     statement = select(User).where(User.username == username)
#     user = session.exec(statement).first()

#     if user is None:
#         raise HTTPException(status_code=404, detail="User not found")

#     if not verify_password(password, user.hashed_password):
#         raise HTTPException(status_code=401, detail="Incorrect password")

#     access_token = create_access_token(user.username)

#     return {
#         "access_token": access_token,
#         "token_type": "bearer"
#     }

@app.post("/login")
def login_user(form_data: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    statement = select(User).where(User.username == form_data.username)
    user = session.exec(statement).first()

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect password")

    access_token = create_access_token(user.username)

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")

        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        return username

    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


@app.get("/protected")
def protected_route(user: str = Depends(get_current_user)):
    return {
        "message": "Welcome! You are authenticated.",
        "username": user
    }

@app.post("/notes")
def create_note(
    title: str,
    content: str,
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
):
    statement = select(User).where(User.username == current_user)
    user = session.exec(statement).first()

    new_note = Note(
        title=title,
        content=content,
        user_id=user.id
    )

    session.add(new_note)
    session.commit()
    session.refresh(new_note)

    return new_note
@app.get("/notes")
def get_notes(
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
):
    statement = select(User).where(User.username == current_user)
    user = session.exec(statement).first()

    statement = select(Note).where(Note.user_id == user.id)
    notes = session.exec(statement).all()

    return notes
@app.put("/notes/{note_id}")
def update_note(
    note_id: int,
    title: str,
    content: str,
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
):
    statement = select(User).where(User.username == current_user)
    user = session.exec(statement).first()

    note = session.get(Note, note_id)

    if note is None or note.user_id != user.id:
        raise HTTPException(status_code=404, detail="Note not found")

    note.title = title
    note.content = content

    session.add(note)
    session.commit()
    session.refresh(note)

    return note
@app.delete("/notes/{note_id}")
def delete_note(
    note_id: int,
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
):
    statement = select(User).where(User.username == current_user)
    user = session.exec(statement).first()

    note = session.get(Note, note_id)

    if note is None or note.user_id != user.id:
        raise HTTPException(status_code=404, detail="Note not found")

    session.delete(note)
    session.commit()

    return {"message": "Note deleted successfully"}

                          # ------------------DAY#5----------------------
@app.get("/quote")
async def get_quote():
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                "https://jsonplaceholder.typicode.com/todos/1"
            )
            response.raise_for_status()

        return response.json()

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="External service unavailable"
        )
    
async def mock_ai_provider(text: str):
    return {
        "summary": "This is a sample summary of your text."
    }

# @app.post("/ai/summarize", response_model=SummarizeResponse)
# async def summarize_text(request: SummarizeRequest):

#     if not request.text.strip():
#         raise HTTPException(
#             status_code=400,
#             detail="Text cannot be empty"
#         )

#     try:
#         ai_result = await mock_ai_provider(request.text)

#         validated_result = SummarizeResponse.model_validate(ai_result)

#         return validated_result

#     except Exception:
#         raise HTTPException(
#             status_code=502,
#             detail="Invalid AI response"
#         )  

@app.post("/ai/summarize", response_model=SummarizeResponse)
async def summarize_text(request: SummarizeRequest):
    start_time = time.time()

    if not request.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Text cannot be empty"
        )

    try:
        ai_result = await mock_ai_provider(request.text)

        validated_result = SummarizeResponse.model_validate(ai_result)

        elapsed_time = time.time() - start_time

        logger.info(f"Summarize endpoint took {elapsed_time:.4f} seconds")

        return validated_result

    # except Exception:
    #     raise HTTPException(
    #         status_code=502,
    #         detail="Invalid AI response"
    #     )
    except Exception as e:
        logger.error(f"AI summarization failed: {e}")
    raise HTTPException(
        status_code=502,
        detail="Invalid AI response"
    )

knowledge_chunks = [
    {
        "id": 1,
        "text": "FastAPI is a Python framework used to build APIs."
    },
    {
        "id": 2,
        "text": "Pydantic is used for data validation in FastAPI."
    },
    {
        "id": 3,
        "text": "SQLModel helps work with SQL databases using Python."
    }
] 

def embed_text(text: str):
    return set(text.lower().split())
def nearest_chunks(query: str, top_k: int = 2):
    query_words = embed_text(query)

    scored_chunks = []

    for chunk in knowledge_chunks:
        chunk_words = embed_text(chunk["text"])

        score = len(query_words.intersection(chunk_words))

        scored_chunks.append((score, chunk))

    scored_chunks.sort(key=lambda item: item[0], reverse=True)

    return [
        chunk for score, chunk in scored_chunks[:top_k]
        if score > 0
    ]

async def mock_rag_provider(question: str, context: str):
    return {
        "answer": f"Based on the available information: {context}"
    }
# @app.post("/ai/ask", response_model=AskResponse)
# async def ask_question(request: AskRequest):

#     if not request.question.strip():
#         raise HTTPException(
#             status_code=400,
#             detail="Question cannot be empty"
#         )


#     chunks = nearest_chunks(request.question)

#     if not chunks:
#         raise HTTPException(
#             status_code=404,
#             detail="No relevant information found"
#         )

#     context = "\n".join(chunk["text"] for chunk in chunks)

#     ai_result = await mock_rag_provider(
#         request.question,
#         context
#     )

#     validated_result = AskResponse(
#         answer=ai_result["answer"],
#         sources=[chunk["id"] for chunk in chunks]
#     )

#     return validated_result

@app.post("/ai/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    start_time = time.time()

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    chunks = nearest_chunks(request.question)

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant information found"
        )

    context = "\n".join(chunk["text"] for chunk in chunks)

    try:
        ai_result = await mock_rag_provider(
            request.question,
            context
        )

        validated_result = AskResponse(
            answer=ai_result["answer"],
            sources=[chunk["id"] for chunk in chunks]
        )

        elapsed_time = time.time() - start_time

        logger.info(f"RAG endpoint took {elapsed_time:.4f} seconds")
        logger.info(f"Retrieved {len(chunks)} knowledge chunks")

        return validated_result

    except Exception as e:
        logger.error(f"RAG request failed: {e}")
        raise HTTPException(
            status_code=502,
            detail="RAG processing failed"
        )