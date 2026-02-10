"""FastAPI application for Incident Compression Engine."""
from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db, init_db
from models import Ticket, Cluster
from seed_data import seed_database
from clustering import cluster_by_category
from gemini_service import is_gemini_available, analyze_cluster

app = FastAPI(
    title="Incident Compression Engine",
    description="AI-assisted grouping and resolution for enterprise support tickets",
    version="1.0.0"
)


@app.on_event("startup")
def startup_event():
    """Initialize database and seed data on startup."""
    init_db()
    from database import SessionLocal
    db = SessionLocal()
    try:
        seed_database(db, 200)
    finally:
        db.close()


@app.get("/")
def read_root():
    """Serve the frontend."""
    return FileResponse("static/index.html")


@app.get("/api/tickets")
def get_tickets(
    skip: int = 0,
    limit: int = 50,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all tickets with optional filtering."""
    query = db.query(Ticket)
    
    if category:
        query = query.filter(Ticket.category == category)
    if severity:
        query = query.filter(Ticket.severity == severity)
    
    total = query.count()
    tickets = query.offset(skip).limit(limit).all()
    
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "tickets": [t.to_dict() for t in tickets]
    }


@app.post("/api/cluster")
def run_clustering(db: Session = Depends(get_db)):
    """Run clustering and AI analysis on all tickets."""
    # Clear existing clusters
    db.query(Cluster).delete()
    db.commit()
    
    # Get all tickets
    tickets = db.query(Ticket).all()
    if not tickets:
        raise HTTPException(status_code=404, detail="No tickets found")
    
    ticket_dicts = [t.to_dict() for t in tickets]
    
    # Cluster by category (simpler approach that works without API key)
    category_clusters = cluster_by_category(ticket_dicts)
    
    created_clusters = []
    gemini_available = is_gemini_available()
    
    for category, cat_tickets in category_clusters.items():
        # Get AI analysis if available
        if gemini_available:
            analysis = analyze_cluster(cat_tickets, category)
        else:
            # Fallback analysis without API
            analysis = {
                "root_cause": f"Common {category.replace('_', ' ')} issues detected. Configure GEMINI_API_KEY for detailed analysis.",
                "resolution": f"1. Review {category.replace('_', ' ')} configurations\n2. Check system logs\n3. Verify credentials and permissions",
                "confidence": 0.5
            }
        
        # Create cluster record
        cluster = Cluster(
            ticket_ids=[t["id"] for t in cat_tickets],
            root_cause=analysis["root_cause"],
            resolution=analysis["resolution"],
            confidence=analysis["confidence"],
            category=category
        )
        db.add(cluster)
        created_clusters.append({
            "category": category,
            "ticket_count": len(cat_tickets),
            "root_cause": analysis["root_cause"],
            "resolution": analysis["resolution"],
            "confidence": analysis["confidence"]
        })
    
    db.commit()
    
    return {
        "status": "success",
        "gemini_enabled": gemini_available,
        "clusters_created": len(created_clusters),
        "summary": created_clusters
    }


@app.get("/api/clusters")
def get_clusters(db: Session = Depends(get_db)):
    """Get all clusters with their analysis."""
    clusters = db.query(Cluster).all()
    
    result = []
    for cluster in clusters:
        # Get ticket details for this cluster
        tickets = db.query(Ticket).filter(Ticket.id.in_(cluster.ticket_ids)).all()
        
        result.append({
            "id": cluster.id,
            "category": cluster.category,
            "ticket_count": len(cluster.ticket_ids),
            "ticket_ids": cluster.ticket_ids,
            "tickets": [t.to_dict() for t in tickets[:5]],  # First 5 tickets as sample
            "root_cause": cluster.root_cause,
            "resolution": cluster.resolution,
            "confidence": cluster.confidence,
            "created_at": cluster.created_at.isoformat() if cluster.created_at else None
        })
    
    return {
        "total": len(result),
        "clusters": result
    }


@app.get("/api/status")
def get_status(db: Session = Depends(get_db)):
    """Get system status."""
    ticket_count = db.query(Ticket).count()
    cluster_count = db.query(Cluster).count()
    
    return {
        "status": "healthy",
        "gemini_configured": is_gemini_available(),
        "ticket_count": ticket_count,
        "cluster_count": cluster_count
    }


# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")
