import config
import bcrypt
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from database import db_manager
from pathlib import Path

# JWT Settings
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day

# Router
router = APIRouter()
TEMPLATES_DIR = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Pydantic Models
class LoginRequest(BaseModel):
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

# Helper functions
def verify_password(plain_password, hashed_password):
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password)

def get_password_hash(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, config.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# Dependency for auth
async def get_current_admin(request: Request):
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
         raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = auth_header.split(' ')[1]
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username != "admin":
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return True

# Admin Page Route
@router.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    """Admin Dashboard Page."""
    return templates.TemplateResponse("admin.html", {
        "request": request,
        "app_name": config.APP_NAME,
        "app_version": config.APP_VERSION,
    })

# API Routes
@router.post("/api/admin/login", response_model=Token)
async def login_for_access_token(login_data: LoginRequest):
    # Verify password
    if login_data.password != config.ADMIN_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": "admin"}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/api/admin/stats")
async def get_admin_stats(authenticated: bool = Depends(get_current_admin)):
    import aiomysql
    pool = await db_manager.get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            now = datetime.now()
            today_prefix = now.strftime("%Y-%m-%d")
            month_prefix = now.strftime("%Y-%m")
            year_prefix = now.strftime("%Y")
            
            # --- Analyses Stats ---
            # Total
            await cursor.execute("SELECT COUNT(*) as count FROM analyses")
            row = await cursor.fetchone()
            total_analyses = row["count"]

            # Today
            await cursor.execute("SELECT COUNT(*) as count FROM analyses WHERE timestamp LIKE %s", (f"{today_prefix}%",))
            row = await cursor.fetchone()
            today_analyses = row["count"]
            
            # This Month
            await cursor.execute("SELECT COUNT(*) as count FROM analyses WHERE timestamp LIKE %s", (f"{month_prefix}%",))
            row = await cursor.fetchone()
            month_analyses = row["count"]
            
            # This Year
            await cursor.execute("SELECT COUNT(*) as count FROM analyses WHERE timestamp LIKE %s", (f"{year_prefix}%",))
            row = await cursor.fetchone()
            year_analyses = row["count"]

            # --- Visits Stats ---
            # Today visits
            await cursor.execute("SELECT COUNT(*) as count FROM visits WHERE timestamp LIKE %s", (f"{today_prefix}%",))
            row = await cursor.fetchone()
            today_visits = row["count"]
            
            # This Month visits
            await cursor.execute("SELECT COUNT(*) as count FROM visits WHERE timestamp LIKE %s", (f"{month_prefix}%",))
            row = await cursor.fetchone()
            month_visits = row["count"]
            
            # This Year visits
            await cursor.execute("SELECT COUNT(*) as count FROM visits WHERE timestamp LIKE %s", (f"{year_prefix}%",))
            row = await cursor.fetchone()
            year_visits = row["count"]

            # --- Chart Data (Last 7 Days) ---
            chart_labels = []
            chart_visits = []
            chart_analyses = []
            
            # Generate last 7 days
            for i in range(6, -1, -1):
                date_obj = now - timedelta(days=i)
                date_str = date_obj.strftime("%Y-%m-%d")
                label_str = date_obj.strftime("%d %b")
                
                # Visits for this day
                await cursor.execute("SELECT COUNT(*) as count FROM visits WHERE timestamp LIKE %s", (f"{date_str}%",))
                v_row = await cursor.fetchone()
                
                # Analyses for this day
                await cursor.execute("SELECT COUNT(*) as count FROM analyses WHERE timestamp LIKE %s", (f"{date_str}%",))
                a_row = await cursor.fetchone()
                
                chart_labels.append(label_str)
                chart_visits.append(v_row["count"])
                chart_analyses.append(a_row["count"])

            # Model Usage Stats
            await cursor.execute("SELECT model_type, COUNT(*) as count FROM analyses GROUP BY model_type")
            model_usage_rows = await cursor.fetchall()
            model_usage = {"biasa": 0, "full": 0}
            for r in model_usage_rows:
                if r["model_type"] in model_usage:
                    model_usage[r["model_type"]] = r["count"]
            
            alpha_pct = round((model_usage["biasa"] / total_analyses * 100), 1) if total_analyses > 0 else 0
            beta_pct = round((model_usage["full"] / total_analyses * 100), 1) if total_analyses > 0 else 0

            # Detection Stats per model
            model_stats = {}
            for m_type in ["biasa", "full"]:
                 # Total for model
                 m_total = model_usage[m_type]
                 
                 # Normal count
                 await cursor.execute("SELECT COUNT(*) as count FROM analyses WHERE model_type = %s AND is_normal = 1", (m_type,))
                 row = await cursor.fetchone()
                 normal_count = row["count"]
                 normal_pct = round((normal_count / m_total * 100), 1) if m_total > 0 else 0
                 
                 # Classes counts
                 await cursor.execute('''
                     SELECT d.class_id, d.class_label, COUNT(d.id) as count
                     FROM detections d
                     JOIN analyses a ON d.analysis_id = a.id
                     WHERE a.model_type = %s
                     GROUP BY d.class_id, d.class_label
                 ''', (m_type,))
                 class_rows = await cursor.fetchall()
                 class_stats = []
                 for cr in class_rows:
                     c_pct = round((cr["count"] / m_total * 100), 1) if m_total > 0 else 0
                     class_stats.append({
                         "id": cr["class_id"],
                         "label": cr["class_label"],
                         "count": cr["count"],
                         "pct": c_pct
                     })
                 
                 model_stats[m_type] = {
                     "total": m_total,
                     "normal_count": normal_count,
                     "normal_pct": normal_pct,
                     "classes": class_stats
                 }

            return {
                "analyses_stats": {
                    "total": total_analyses,
                    "today": today_analyses,
                    "month": month_analyses,
                    "year": year_analyses
                },
                "visits_stats": {
                    "today": today_visits,
                    "month": month_visits,
                    "year": year_visits
                },
                "chart_data": {
                    "labels": chart_labels,
                    "visits": chart_visits,
                    "analyses": chart_analyses
                },
                "model_usage": {
                    "alpha": {"count": model_usage["biasa"], "pct": alpha_pct},
                    "beta": {"count": model_usage["full"], "pct": beta_pct}
                },
                "model_stats": model_stats
            }

@router.get("/api/admin/gallery")
async def get_admin_gallery(page: int = 1, limit: int = 12, authenticated: bool = Depends(get_current_admin)):
    import aiomysql
    offset = (page - 1) * limit
    pool = await db_manager.get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            # Get total count
            await cursor.execute("SELECT COUNT(*) as count FROM analyses")
            row = await cursor.fetchone()
            total_items = row["count"]
            
            # Get items
            await cursor.execute('''
                SELECT id, timestamp, model_type, is_normal, image_raw_path, image_annotated_path 
                FROM analyses 
                ORDER BY timestamp DESC 
                LIMIT %s OFFSET %s
            ''', (limit, offset))
            items_rows = await cursor.fetchall()
            
            items = []
            for r in items_rows:
                items.append({
                    "id": r["id"],
                    "timestamp": r["timestamp"].isoformat() if isinstance(r["timestamp"], datetime) else r["timestamp"],
                    "model_type": "Alpha" if r["model_type"] == "biasa" else "Beta",
                    "is_normal": bool(r["is_normal"]),
                    "thumbnail": f"/data/gallery/annotated/{r['image_annotated_path']}"
                })
                
            return {
                "items": items,
                "total": total_items,
                "page": page,
                "limit": limit,
                "total_pages": (total_items + limit - 1) // limit
            }

@router.get("/api/admin/gallery/{analysis_id}")
async def get_gallery_detail(analysis_id: str, authenticated: bool = Depends(get_current_admin)):
    import aiomysql
    pool = await db_manager.get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            # Get analysis
            await cursor.execute('''
                SELECT * FROM analyses WHERE id = %s
            ''', (analysis_id,))
            a_row = await cursor.fetchone()
            if not a_row:
                raise HTTPException(status_code=404, detail="Analysis not found")
                
            # Get detections
            await cursor.execute('''
                SELECT * FROM detections WHERE analysis_id = %s
            ''', (analysis_id,))
            d_rows = await cursor.fetchall()
            
            detections = []
            for d in d_rows:
                detections.append({
                    "class_name": d["class_name"],
                    "class_label": d["class_label"],
                    "confidence": d["confidence"]
                })
                
            return {
                "id": a_row["id"],
                "timestamp": a_row["timestamp"].isoformat() if isinstance(a_row["timestamp"], datetime) else a_row["timestamp"],
                "model_type": "Alpha" if a_row["model_type"] == "biasa" else "Beta",
                "is_normal": bool(a_row["is_normal"]),
                "num_detections": a_row["num_detections"],
                "image_raw": f"/data/gallery/raw/{a_row['image_raw_path']}",
                "image_annotated": f"/data/gallery/annotated/{a_row['image_annotated_path']}",
                "detections": detections
            }
