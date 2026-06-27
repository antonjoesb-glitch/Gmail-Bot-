from flask import Flask, render_template, jsonify
from apscheduler.schedulers.background import BackgroundScheduler
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import config
from database import SessionLocal
from database.models import Applicant, Email
from backend.scheduler import process_new_emails

def create_app(config_name="default"):
    app = Flask(__name__, 
                template_folder=os.path.join(os.path.dirname(__file__), '..', 'templates'),
                static_folder=os.path.join(os.path.dirname(__file__), '..', 'static'))
    
    app.config.from_object(config[config_name])
    
    # Initialize Scheduler
    scheduler = BackgroundScheduler()
    # Run every 5 minutes
    scheduler.add_job(func=process_new_emails, trigger="interval", minutes=5)
    scheduler.start()

    @app.route("/")
    def index():
        return render_template("dashboard.html")

    @app.route("/api/stats")
    def get_stats():
        db = SessionLocal()
        try:
            total = db.query(Applicant).count()
            accepted = db.query(Applicant).filter(Applicant.decision_status == "ACCEPT").count()
            rejected = db.query(Applicant).filter(Applicant.decision_status == "REJECT").count()
            shortlisted = db.query(Applicant).filter(Applicant.decision_status == "SHORTLIST").count()
            
            return jsonify({
                "total": total,
                "accepted": accepted,
                "rejected": rejected,
                "shortlisted": shortlisted
            })
        finally:
            db.close()

    @app.route("/api/applicants")
    def get_applicants():
        db = SessionLocal()
        try:
            applicants = db.query(Applicant).order_by(Applicant.created_at.desc()).limit(50).all()
            data = []
            for a in applicants:
                data.append({
                    "id": a.id,
                    "name": a.name,
                    "email": a.email,
                    "status": a.decision_status
                })
            return jsonify(data)
        finally:
            db.close()

    @app.route("/health")
    def health_check():
        return {"status": "ok", "message": "AI Recruitment Assistant API is running!"}
        
    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000, use_reloader=False) # Important: use_reloader=False prevents double scheduler trigger
