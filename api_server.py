"""
MoneyPrinterV2 — FastAPI Web Wrapper
Exposes the 4 money-making features as API endpoints + simple web UI.
"""

import os
import sys
import json
import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Add src to path
sys.path.insert(0, '/app/src')

app = FastAPI(title="MoneyPrinterV2", version="2.0")
logger = logging.getLogger("moneyprinter")
logging.basicConfig(level=logging.INFO)

# Job tracking
jobs = {}

class JobStatus(BaseModel):
    id: str
    feature: str
    status: str  # pending, running, completed, failed
    created_at: str
    result: Optional[dict] = None
    error: Optional[str] = None

class YouTubeRequest(BaseModel):
    niche: str
    language: str = "English"
    num_videos: int = 1

class TwitterRequest(BaseModel):
    topic: str
    language: str = "English"
    num_posts: int = 1

class AffiliateRequest(BaseModel):
    product_niche: str
    platform: str = "twitter"

class OutreachRequest(BaseModel):
    niche: str
    location: str = ""
    num_businesses: int = 10


async def run_command(job_id: str, cmd: str, feature: str):
    """Run a shell command and track its status."""
    jobs[job_id]["status"] = "running"
    try:
        proc = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd="/app"
        )
        stdout, stderr = await proc.communicate()
        
        if proc.returncode == 0:
            jobs[job_id]["status"] = "completed"
            jobs[job_id]["result"] = {
                "output": stdout.decode()[-2000:],  # Last 2000 chars
                "feature": feature
            }
        else:
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["error"] = stderr.decode()[-1000:]
    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)


@app.get("/", response_class=HTMLResponse)
async def home():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>MoneyPrinter V2</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: 'Inter', -apple-system, sans-serif;
                background: #0a0a0a; color: #e0e0e0;
                min-height: 100vh;
            }
            .header {
                background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
                padding: 2rem; text-align: center;
                border-bottom: 2px solid #e94560;
            }
            .header h1 { font-size: 2.5rem; color: #e94560; }
            .header p { color: #888; margin-top: 0.5rem; }
            .container { max-width: 1200px; margin: 2rem auto; padding: 0 1rem; }
            .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1.5rem; }
            .card {
                background: #1a1a2e; border-radius: 12px; padding: 1.5rem;
                border: 1px solid #333; transition: all 0.3s;
            }
            .card:hover { border-color: #e94560; transform: translateY(-2px); }
            .card h3 { color: #e94560; margin-bottom: 0.5rem; font-size: 1.2rem; }
            .card p { color: #888; font-size: 0.9rem; margin-bottom: 1rem; }
            .card .badge { 
                display: inline-block; padding: 2px 8px; border-radius: 4px;
                font-size: 0.75rem; font-weight: 600;
            }
            .badge.active { background: #0f3460; color: #4dc9f6; }
            .badge.coming { background: #2a1a0a; color: #f0a500; }
            input, select {
                width: 100%; padding: 0.6rem; margin: 0.3rem 0;
                background: #0a0a0a; border: 1px solid #333; border-radius: 6px;
                color: #e0e0e0; font-size: 0.9rem;
            }
            button {
                width: 100%; padding: 0.8rem; margin-top: 0.5rem;
                background: #e94560; color: white; border: none;
                border-radius: 6px; font-size: 1rem; cursor: pointer;
                font-weight: 600; transition: background 0.2s;
            }
            button:hover { background: #c73652; }
            button:disabled { background: #555; cursor: not-allowed; }
            .jobs { margin-top: 2rem; }
            .job-item {
                background: #1a1a2e; padding: 1rem; border-radius: 8px;
                margin-bottom: 0.5rem; border-left: 3px solid #e94560;
            }
            .job-item.completed { border-left-color: #4caf50; }
            .job-item.failed { border-left-color: #f44336; }
            .job-item.running { border-left-color: #ff9800; }
            .status { font-size: 0.8rem; color: #888; }
            #output { 
                background: #111; padding: 1rem; border-radius: 8px;
                font-family: monospace; font-size: 0.85rem;
                max-height: 300px; overflow-y: auto; margin-top: 1rem;
                white-space: pre-wrap;
            }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>💰 MoneyPrinter V2</h1>
            <p>Automate your online income streams</p>
        </div>
        <div class="container">
            <div class="grid">
                <div class="card">
                    <h3>🎬 YouTube Shorts</h3>
                    <span class="badge active">Active</span>
                    <p>Auto-generate and upload short-form videos</p>
                    <input type="text" id="yt-niche" placeholder="Niche (e.g., fitness, tech, cooking)">
                    <input type="text" id="yt-lang" placeholder="Language" value="English">
                    <input type="number" id="yt-count" placeholder="Number of videos" value="1" min="1" max="5">
                    <button onclick="startJob('youtube')">Generate Videos</button>
                </div>
                <div class="card">
                    <h3>🐦 Twitter Bot</h3>
                    <span class="badge active">Active</span>
                    <p>Auto-post engaging content on schedule</p>
                    <input type="text" id="tw-topic" placeholder="Topic (e.g., AI news, health tips)">
                    <input type="text" id="tw-lang" placeholder="Language" value="English">
                    <input type="number" id="tw-count" placeholder="Number of posts" value="1" min="1" max="10">
                    <button onclick="startJob('twitter')">Create Posts</button>
                </div>
                <div class="card">
                    <h3>🛒 Affiliate Marketing</h3>
                    <span class="badge active">Active</span>
                    <p>Amazon product pitches via Twitter</p>
                    <input type="text" id="af-niche" placeholder="Product niche (e.g., gadgets, books)">
                    <select id="af-platform">
                        <option value="twitter">Twitter</option>
                    </select>
                    <button onclick="startJob('affiliate')">Generate Pitch</button>
                </div>
                <div class="card">
                    <h3>📧 Business Outreach</h3>
                    <span class="badge active">Active</span>
                    <p>Find local businesses & send cold emails</p>
                    <input type="text" id="or-niche" placeholder="Business niche (e.g., restaurants, dentists)">
                    <input type="text" id="or-location" placeholder="Location (e.g., Edmonton, AB)">
                    <input type="number" id="or-count" placeholder="Max businesses" value="10" min="1" max="50">
                    <button onclick="startJob('outreach')">Start Outreach</button>
                </div>
            </div>
            
            <div class="jobs">
                <h3 style="color: #e94560; margin-bottom: 1rem;">📋 Jobs</h3>
                <div id="jobs-list"></div>
                <div id="output"></div>
            </div>
        </div>
        
        <script>
            async function startJob(feature) {
                let body = {};
                switch(feature) {
                    case 'youtube':
                        body = { niche: document.getElementById('yt-niche').value, language: document.getElementById('yt-lang').value, num_videos: parseInt(document.getElementById('yt-count').value) };
                        break;
                    case 'twitter':
                        body = { topic: document.getElementById('tw-topic').value, language: document.getElementById('tw-lang').value, num_posts: parseInt(document.getElementById('tw-count').value) };
                        break;
                    case 'affiliate':
                        body = { product_niche: document.getElementById('af-niche').value, platform: document.getElementById('af-platform').value };
                        break;
                    case 'outreach':
                        body = { niche: document.getElementById('or-niche').value, location: document.getElementById('or-location').value, num_businesses: parseInt(document.getElementById('or-count').value) };
                        break;
                }
                
                const res = await fetch(`/api/${feature}`, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body) });
                const data = await res.json();
                refreshJobs();
                document.getElementById('output').textContent = `Job ${data.id} started (${feature})...`;
            }
            
            async function refreshJobs() {
                const res = await fetch('/api/jobs');
                const data = await res.json();
                const list = document.getElementById('jobs-list');
                list.innerHTML = data.map(j => `
                    <div class="job-item ${j.status}">
                        <strong>${j.feature}</strong> — ${j.status}
                        <div class="status">${j.id} | ${j.created_at}</div>
                        ${j.error ? `<div style="color:#f44336;font-size:0.8rem;margin-top:4px">${j.error}</div>` : ''}
                        ${j.result ? `<div style="color:#4caf50;font-size:0.8rem;margin-top:4px">✅ Done</div>` : ''}
                    </div>
                `).join('');
            }
            
            setInterval(refreshJobs, 5000);
            refreshJobs();
        </script>
    </body>
    </html>
    """


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "2.0", "features": ["youtube", "twitter", "affiliate", "outreach"]}


@app.get("/api/jobs")
async def list_jobs():
    return list(jobs.values())


@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    return jobs[job_id]


@app.post("/api/youtube")
async def youtube_shorts(req: YouTubeRequest, bg: BackgroundTasks):
    job_id = str(uuid4())[:8]
    jobs[job_id] = {
        "id": job_id, "feature": "youtube", "status": "pending",
        "created_at": datetime.now().isoformat(), "result": None, "error": None
    }
    # Write niche-specific config
    cmd = f'cd /app/src && python -c "from classes.YouTube import YouTube; yt = YouTube(); yt.generate_video(\'{req.niche}\', \'{req.language}\')"'
    bg.add_task(run_command, job_id, cmd, "youtube")
    return {"id": job_id, "status": "pending"}


@app.post("/api/twitter")
async def twitter_bot(req: TwitterRequest, bg: BackgroundTasks):
    job_id = str(uuid4())[:8]
    jobs[job_id] = {
        "id": job_id, "feature": "twitter", "status": "pending",
        "created_at": datetime.now().isoformat(), "result": None, "error": None
    }
    cmd = f'cd /app/src && python -c "from classes.Twitter import Twitter; tw = Twitter(); tw.post_tweet(\'{req.topic}\')"'
    bg.add_task(run_command, job_id, cmd, "twitter")
    return {"id": job_id, "status": "pending"}


@app.post("/api/affiliate")
async def affiliate(req: AffiliateRequest, bg: BackgroundTasks):
    job_id = str(uuid4())[:8]
    jobs[job_id] = {
        "id": job_id, "feature": "affiliate", "status": "pending",
        "created_at": datetime.now().isoformat(), "result": None, "error": None
    }
    cmd = f'cd /app/src && python -c "from classes.AFM import AffiliateMarketing; afm = AffiliateMarketing(); afm.generate_pitch(\'{req.product_niche}\')"'
    bg.add_task(run_command, job_id, cmd, "affiliate")
    return {"id": job_id, "status": "pending"}


@app.post("/api/outreach")
async def outreach(req: OutreachRequest, bg: BackgroundTasks):
    job_id = str(uuid4())[:8]
    jobs[job_id] = {
        "id": job_id, "feature": "outreach", "status": "pending",
        "created_at": datetime.now().isoformat(), "result": None, "error": None
    }
    cmd = f'cd /app/src && python -c "from classes.Outreach import Outreach; o = Outreach(); o.scrape_and_outreach(\'{req.niche}\', \'{req.location}\', {req.num_businesses})"'
    bg.add_task(run_command, job_id, cmd, "outreach")
    return {"id": job_id, "status": "pending"}


@app.get("/api/config")
async def get_config():
    with open("/app/config.json") as f:
        config = json.load(f)
    # Mask sensitive fields
    for key in ["nanobanana2_api_key", "assembly_ai_api_key"]:
        if config.get(key):
            config[key] = config[key][:8] + "..."
    if config.get("email", {}).get("password"):
        config["email"]["password"] = "***"
    return config
