from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import logging
import os
from datetime import datetime

from config import Config
from database import db_manager
from parser import TelegramParser
from analytics import TelegramAnalytics
from report import ReportGenerator

# Configure logging
logging.basicConfig(level=getattr(logging, Config.LOG_LEVEL))
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Telegram Analytics API",
    description="API для анализа Telegram-каналов",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
analytics = TelegramAnalytics()
report_generator = ReportGenerator()

# Pydantic models
class ChannelResponse(BaseModel):
    id: int
    username: str
    title: str
    description: Optional[str]
    subscribers_count: int
    is_active: bool
    created_at: datetime
    posts_count: int

class PostResponse(BaseModel):
    message_id: int
    text: Optional[str]
    date: datetime
    views: int
    forwards: int
    replies: int
    reactions_count: int
    engagement_rate: float

class AnalyticsResponse(BaseModel):
    channel_name: str
    subscribers_count: int
    analysis_date: str
    basic_metrics: Dict[str, Any]
    best_posts: List[Dict[str, Any]]
    trends: Dict[str, Any]
    content_analysis: Dict[str, Any]
    ai_insights: str

class AddChannelRequest(BaseModel):
    username: str
    limit: Optional[int] = 100
    days_back: Optional[int] = 30

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Telegram Analytics API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/channels", response_model=List[ChannelResponse])
async def get_channels():
    """Get all tracked channels"""
    try:
        channels = db_manager.get_all_channels()
        response_channels = []
        
        for channel in channels:
            posts_count = len(channel.posts) if channel.posts else 0
            response_channels.append(ChannelResponse(
                id=channel.id,
                username=channel.username,
                title=channel.title,
                description=channel.description,
                subscribers_count=channel.subscribers_count,
                is_active=channel.is_active,
                created_at=channel.created_at,
                posts_count=posts_count
            ))
        
        return response_channels
        
    except Exception as e:
        logger.error(f"Error getting channels: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/channels/{username}", response_model=ChannelResponse)
async def get_channel(username: str):
    """Get specific channel by username"""
    try:
        channel = db_manager.get_channel_by_username(username)
        if not channel:
            raise HTTPException(status_code=404, detail="Channel not found")
        
        posts_count = len(channel.posts) if channel.posts else 0
        return ChannelResponse(
            id=channel.id,
            username=channel.username,
            title=channel.title,
            description=channel.description,
            subscribers_count=channel.subscribers_count,
            is_active=channel.is_active,
            created_at=channel.created_at,
            posts_count=posts_count
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting channel {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/channels", response_model=ChannelResponse)
async def add_channel(request: AddChannelRequest):
    """Add new channel for tracking"""
    try:
        # Parse channel data
        async with TelegramParser() as parser:
            success = await parser.save_channel_data(
                request.username, 
                limit=request.limit, 
                days_back=request.days_back
            )
            
            if not success:
                raise HTTPException(status_code=400, detail="Failed to add channel")
            
            channel = db_manager.get_channel_by_username(request.username)
            if not channel:
                raise HTTPException(status_code=500, detail="Channel not found after adding")
            
            posts_count = len(channel.posts) if channel.posts else 0
            return ChannelResponse(
                id=channel.id,
                username=channel.username,
                title=channel.title,
                description=channel.description,
                subscribers_count=channel.subscribers_count,
                is_active=channel.is_active,
                created_at=channel.created_at,
                posts_count=posts_count
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding channel {request.username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/channels/{username}/posts", response_model=List[PostResponse])
async def get_channel_posts(
    username: str,
    limit: int = Query(100, ge=1, le=1000),
    days_back: int = Query(30, ge=1, le=365)
):
    """Get posts for specific channel"""
    try:
        channel = db_manager.get_channel_by_username(username)
        if not channel:
            raise HTTPException(status_code=404, detail="Channel not found")
        
        posts = db_manager.get_channel_posts(channel.id, limit=limit, days_back=days_back)
        
        response_posts = []
        for post in posts:
            response_posts.append(PostResponse(
                message_id=post.message_id,
                text=post.text,
                date=post.date,
                views=post.views,
                forwards=post.forwards,
                replies=post.replies,
                reactions_count=post.reactions_count,
                engagement_rate=post.engagement_rate
            ))
        
        return response_posts
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting posts for {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/channels/{username}/stats")
async def get_channel_stats(
    username: str,
    subscribers_count: int = Query(..., description="Number of channel subscribers"),
    days_back: int = Query(30, ge=1, le=365)
):
    """Get channel statistics"""
    try:
        # Load analytics data
        if not analytics.load_channel_data(username, days_back=days_back):
            raise HTTPException(status_code=404, detail="No data available for analysis")
        
        # Get basic metrics
        metrics = analytics.get_basic_metrics(subscribers_count)
        best_posts = analytics.get_best_posts(subscribers_count)
        trends = analytics.get_trends_analysis(subscribers_count)
        content_analysis = analytics.get_content_analysis()
        
        return {
            "channel_name": username,
            "subscribers_count": subscribers_count,
            "analysis_date": datetime.now().isoformat(),
            "basic_metrics": metrics,
            "best_posts": best_posts,
            "trends": trends,
            "content_analysis": content_analysis
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting stats for {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/channels/{username}/analytics", response_model=AnalyticsResponse)
async def get_channel_analytics(
    username: str,
    subscribers_count: int = Query(..., description="Number of channel subscribers"),
    days_back: int = Query(30, ge=1, le=365)
):
    """Get comprehensive channel analytics with AI insights"""
    try:
        # Generate comprehensive report
        report = analytics.generate_comprehensive_report(username, subscribers_count)
        
        if "error" in report:
            raise HTTPException(status_code=404, detail=report["error"])
        
        return AnalyticsResponse(**report)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting analytics for {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/channels/{username}/report/text")
async def get_text_report(
    username: str,
    subscribers_count: int = Query(..., description="Number of channel subscribers")
):
    """Get text report for channel"""
    try:
        text_report = report_generator.generate_text_report(username, subscribers_count)
        
        if text_report.startswith("Error"):
            raise HTTPException(status_code=404, detail=text_report)
        
        return {"report": text_report}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating text report for {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/channels/{username}/report/html")
async def get_html_report(
    username: str,
    subscribers_count: int = Query(..., description="Number of channel subscribers")
):
    """Get HTML report for channel"""
    try:
        html_path = report_generator.generate_html_report(username, subscribers_count)
        
        if html_path.startswith("Error"):
            raise HTTPException(status_code=404, detail=html_path)
        
        if not os.path.exists(html_path):
            raise HTTPException(status_code=500, detail="Report file not found")
        
        return FileResponse(
            html_path,
            media_type="text/html",
            filename=f"{username}_report.html"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating HTML report for {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/channels/{username}/report/pdf")
async def get_pdf_report(
    username: str,
    subscribers_count: int = Query(..., description="Number of channel subscribers")
):
    """Get PDF report for channel"""
    try:
        pdf_path = report_generator.generate_pdf_report(username, subscribers_count)
        
        if pdf_path.startswith("Error"):
            raise HTTPException(status_code=404, detail=pdf_path)
        
        if not os.path.exists(pdf_path):
            raise HTTPException(status_code=500, detail="Report file not found")
        
        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            filename=f"{username}_report.pdf"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating PDF report for {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.put("/channels/{username}/update")
async def update_channel_data(
    username: str,
    limit: int = Query(50, ge=1, le=200)
):
    """Update channel data with new posts"""
    try:
        async with TelegramParser() as parser:
            success = await parser.update_channel_data(username, limit=limit)
            
            if not success:
                raise HTTPException(status_code=400, detail="Failed to update channel data")
            
            channel = db_manager.get_channel_by_username(username)
            posts_count = len(channel.posts) if channel else 0
            
            return {
                "message": "Channel data updated successfully",
                "username": username,
                "total_posts": posts_count
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating channel {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.delete("/channels/{username}")
async def delete_channel(username: str):
    """Delete channel from tracking"""
    try:
        # This would require implementing delete functionality in database manager
        # For now, we'll return a placeholder response
        return {
            "message": "Channel deletion not implemented yet",
            "username": username
        }
        
    except Exception as e:
        logger.error(f"Error deleting channel {username}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    
    # Create database tables
    db_manager.create_tables()
    logger.info("Database tables created")
    
    # Run the API server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=Config.LOG_LEVEL.lower()
    )
