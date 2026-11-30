import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form, Depends
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from model import (CriteriaIn, save_criteria, get_criteria, get_all,
                   create_user, authenticate, get_user)

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # scheduler.start()
    yield
    # scheduler.stop()


app = FastAPI(lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY"),
                   max_age=60 * 60 * 24 * 14, same_site="lax")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# LOGIN / AUTHENTICATION
class NotLoggedIn(Exception):
    pass


@app.exception_handler(NotLoggedIn)
def redirect_to_login(request: Request, exc: NotLoggedIn):
    return RedirectResponse("/login", status_code=303)


def current_user(request: Request):
    user_id = request.session.get("user_id")
    user = get_user(user_id) if user_id else None
    if user is None:
        raise NotLoggedIn()
    return user


# LOGIN / AUTHENTICATION ROUTES
@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(request, "register.html", {"error": None})


@app.post("/register")
def register(request: Request, email: str = Form(...), password: str = Form(...)):
    if len(password) < 8:
        return templates.TemplateResponse(request, "register.html",
            {"error": "Password must be at least 8 characters."}, status_code=400)
    user = create_user(email, password)
    if user is None:
        return templates.TemplateResponse(request, "register.html",
            {"error": "That email is already registered."}, status_code=400)
    request.session["user_id"] = user.id
    return RedirectResponse("/", status_code=303)


@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {"error": None})


@app.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...)):
    user = authenticate(email, password)
    if user is None:
        return templates.TemplateResponse(request, "login.html",
            {"error": "Wrong email or password."}, status_code=400)
    request.session["user_id"] = user.id
    return RedirectResponse("/", status_code=303)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


# ROUTES TO DISPLAY PAGES AND HANDLE CRITERIA   
@app.get("/")
def index(request: Request, user=Depends(current_user)):
    return templates.TemplateResponse(request, "index.html",
        {"criteria": get_criteria(user.id), "user": user})


@app.post("/criteria")
def update_criteria(max_price: str = Form(""), min_bedrooms: str = Form(""),
                    locations: str = Form(""), user=Depends(current_user)):
    save_criteria(user.id, CriteriaIn(
        max_price=max_price or None,
        min_bedrooms=min_bedrooms or None,
        locations=locations,
    ))
    return RedirectResponse("/", status_code=303)


@app.get("/properties")
def properties(request: Request, user=Depends(current_user)):
    return templates.TemplateResponse(request, "properties.html",
        {"properties": get_all(), "user": user})