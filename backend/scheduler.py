import os
import sys
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database import SessionLocal
from database.models import Applicant, Email, Reply, Decision
from gmail_integration.gmail_service import GmailService
from resume.parser import ResumeParser
from rag.chroma_store import RAGPipeline
from llm.gemini_evaluator import GeminiEvaluator

def process_new_emails():
    """Main workflow to process unread internship emails."""
    print(f"[{datetime.now()}] Checking for new emails...")
    
    db = SessionLocal()
    try:
        gmail = GmailService()
        if not gmail.service:
            print("Gmail API not ready. Check credentials.")
            return

        parser = ResumeParser()
        rag = RAGPipeline()
        evaluator = GeminiEvaluator()
        
        # 1. Fetch unread emails
        messages = gmail.get_unread_emails()
        if not messages:
            print("No new emails found.")
            return

        for msg in messages:
            msg_id = msg['id']
            
            # Check if already processed in DB
            existing_email = db.query(Email).filter(Email.gmail_message_id == msg_id).first()
            if existing_email:
                gmail.mark_as_read(msg_id)
                continue
                
            details = gmail.get_email_details(msg_id)
            if not details:
                continue
                
            subject = details['subject']
            sender = details['sender']
            
            # Create DB entry for Email
            email_record = Email(
                gmail_message_id=msg_id,
                thread_id=details['threadId'],
                subject=subject,
                sender=sender,
                date_received=datetime.utcnow()
            )
            db.add(email_record)
            db.flush() # To get ID

            # 2. Download Attachments
            attachments = gmail.download_attachment(msg_id, details['payload'])
            
            if not attachments:
                email_record.status = "NO_RESUME"
                email_record.processed_at = datetime.utcnow()
                db.commit()
                gmail.mark_as_read(msg_id)
                continue

            # Assuming the first attachment is the resume
            resume_path = attachments[0]
            
            # 3. Parse Resume
            resume_text = parser.parse_resume(resume_path)
            
            # 4. RAG Retrieval
            context = rag.retrieve_policies(query=f"Requirements for internship. Applicant text: {resume_text[:200]}", k=2)
            
            # 5. Gemini Evaluation
            evaluation = evaluator.evaluate_candidate(resume_text, context)
            
            if evaluation:
                # Save Applicant Details
                details = evaluation.get("extracted_details", {})
                
                extracted_email = details.get("email", "")
                if not extracted_email or "not provided" in extracted_email.lower() or "@" not in extracted_email:
                    extracted_email = sender
                
                applicant = Applicant(
                    email_id=email_record.id,
                    name=details.get("name", "Unknown"),
                    email=extracted_email,
                    phone=details.get("phone", ""),
                    education=details.get("education", ""),
                    graduation_year=str(details.get("graduation_year", "")),
                    cgpa=float(details.get("cgpa", 0.0)) if details.get("cgpa") else None,
                    skills=details.get("skills", ""),
                    projects=details.get("projects", ""),
                    resume_text=resume_text,
                    decision_status=evaluation.get("decision", "PENDING")
                )
                db.add(applicant)
                db.flush()
                
                # Save Decision
                decision = Decision(
                    applicant_id=applicant.id,
                    gemini_reasoning=evaluation.get("reasoning", "No reasoning provided.")
                )
                db.add(decision)
                
                # 6. Send Reply Email
                reply_text = evaluation.get("email_reply", "Thank you for applying. We will get back to you.")
                sent = gmail.send_reply(email_record.thread_id, applicant.email, subject, reply_text)
                
                if sent:
                    reply = Reply(
                        applicant_id=applicant.id,
                        reply_body=reply_text
                    )
                    db.add(reply)
                
                email_record.status = "PROCESSED"
            else:
                email_record.status = "ERROR"

            email_record.processed_at = datetime.utcnow()
            db.commit()
            
            # Mark as read in Gmail
            gmail.mark_as_read(msg_id)

    except Exception as e:
        print(f"Error in background task: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    process_new_emails()
