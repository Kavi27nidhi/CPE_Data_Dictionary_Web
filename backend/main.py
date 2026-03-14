from contextlib import asynccontextmanager
from datetime import date           # BUG FIX 1: was `from datetime import time, date` — `time` is unused and wrong
from typing import Optional
from fastapi import FastAPI, Depends, Query, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from database import get_db, init_db
from models import CPEEntry
from parser import ingest_from_file  # BUG FIX 2: function is called ingest_from_file, not download_and_parse


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="CPE API",
    description="RESTful API for querying CPE dictionary entries",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_ingest_status = {"running": False, "message": "Not started", "total": 0}


@app.get("/api/cpes", summary="List all CPEs")
async def get_all_cpes(
    page: int = Query(default=1, ge=1, description="Page number, starts at 1"),
    limit: int = Query(default=10, ge=1, le=200, description="Items per page"),
    db: AsyncSession = Depends(get_db),
):
    offset = (page - 1) * limit
    count_result = await db.execute(select(func.count()).select_from(CPEEntry))
    total = count_result.scalar_one()
    result = await db.execute(
        select(CPEEntry).order_by(CPEEntry.id).offset(offset).limit(limit)
    )
    rows = result.scalars().all()
    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": (total + limit - 1) // limit,
        "data": [row.to_dict() for row in rows],
    }


@app.get("/api/cpes/search", summary="Search CPEs by field values")
async def search_cpes(
    cpe_title: Optional[str] = Query(None, description="Partial title match (case-insensitive)"),
    cpe_22_uri: Optional[str] = Query(None, description="Partial CPE 2.2 URI match"),
    cpe_23_uri: Optional[str] = Query(None, description="Partial CPE 2.3 URI match"),
    deprecation_date: Optional[str] = Query(None, description="Return CPEs deprecated BEFORE this date (YYYY-MM-DD)"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    conditions = []

    if cpe_title:
        conditions.append(CPEEntry.cpe_title.ilike(f"%{cpe_title}%"))
    if cpe_22_uri:
        conditions.append(CPEEntry.cpe_22_uri.ilike(f"%{cpe_22_uri}%"))
    if cpe_23_uri:
        conditions.append(CPEEntry.cpe_23_uri.ilike(f"%{cpe_23_uri}%"))
    if deprecation_date:
        try:
            dep_date = date.fromisoformat(deprecation_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="deprecation_date must be YYYY-MM-DD")
        conditions.append(
            or_(
                and_(CPEEntry.cpe_22_deprecation_date.isnot(None),
                     CPEEntry.cpe_22_deprecation_date < dep_date),
                and_(CPEEntry.cpe_23_deprecation_date.isnot(None),
                     CPEEntry.cpe_23_deprecation_date < dep_date),
            )
        )

    baseQuery = select(CPEEntry)
    if conditions:
        baseQuery = baseQuery.where(and_(*conditions))

    offset = (page - 1) * limit
    count_result = await db.execute(
        select(func.count()).select_from(baseQuery.subquery())
    )
    total = count_result.scalar_one()
    result = await db.execute(
        baseQuery.order_by(CPEEntry.id).offset(offset).limit(limit)
    )
    rows = result.scalars().all()

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": (total + limit - 1) // limit,
        "data": [row.to_dict() for row in rows],
    }


@app.get("/api/cpes/{cpe_id}", summary="Get a single CPE by id")
async def get_cpe(cpe_id: int, db: AsyncSession = Depends(get_db)):
    row = await db.get(CPEEntry, cpe_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"CPE with id={cpe_id} not found")
    return row.to_dict()


@app.post("/api/admin/ingest", summary="Trigger XML ingest")
async def trigger_ingest(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    if _ingest_status["running"]:
        return {"message": "Ingest already in progress", "status": _ingest_status}

    XML_PATH = "data/official-cpe-dictionary_v2.xml"  

    async def run_ingest():
        _ingest_status["running"] = True
        _ingest_status["message"] = "Starting..."
        try:
            async def cb(msg):
                _ingest_status["message"] = msg
            result = await ingest_from_file(XML_PATH, db, status_cb=cb)
            _ingest_status["total"] = result["total_inserted"]
            _ingest_status["message"] = f"Completed. {result['total_inserted']} records."
        except Exception as e:
            _ingest_status["message"] = f"Error: {e}"
        finally:
            _ingest_status["running"] = False


    background_tasks.add_task(run_ingest)
    return {"message": "Ingest started in background", "status": _ingest_status}


@app.get("/api/admin/status", summary="Check ingest status and row count")
async def get_status(db: AsyncSession = Depends(get_db)):
    count_result = await db.execute(select(func.count()).select_from(CPEEntry))
    total_rows = count_result.scalar_one()
    return {
        "db_row_count": total_rows,
        "ingest": _ingest_status,
    }
