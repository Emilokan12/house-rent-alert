from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from model import CriteriaIn, save_criteria, get_criteria, get_all
from contextlib import asynccontextmanager
import scheduler

# FASTAPI APPLICATION SETUP
@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.stop()


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/")
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"criteria": get_criteria()})


@app.post("/criteria")
def update_criteria(
    max_price: str = Form(""),
    min_bedrooms: str = Form(""),
    locations: str = Form(""),
):
    save_criteria(CriteriaIn(
        max_price=max_price or None,
        min_bedrooms=min_bedrooms or None,
        locations=locations,
    ))
    return RedirectResponse("/", status_code=303)

@app.get("/properties")
def properties(request: Request):
    return templates.TemplateResponse(
        request, "properties.html", {"properties": get_all()}
    )