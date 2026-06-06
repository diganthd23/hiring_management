from app import create_app
from app.models import db, User, Job, Application, AptitudeResult, Score

app = create_app()

with app.app_context():
    candidate = User.query.filter_by(email='candidate@talentplatform.io').first()
    hr = User.query.filter_by(email='hr@talentplatform.io').first()
    job = Job.query.first()
    if not candidate:
        print('Candidate user not found; run seed.py first')
    elif not job:
        print('No job found; run seed.py first')
    else:
        application = Application.query.filter_by(candidate_id=candidate.id, job_id=job.id).first()
        if not application:
            application = Application(candidate_id=candidate.id, job_id=job.id, status='aptitude_done')
            db.session.add(application)
            db.session.flush()
            print('Created application id', application.id)
        else:
            application.status = 'aptitude_done'
            print('Updated existing application id', application.id)

        # Ensure AptitudeResult
        ar = AptitudeResult.query.filter_by(application_id=application.id).first()
        if not ar:
            ar = AptitudeResult(application_id=application.id, aptitude_score=85.0, integrity_score=95.0)
            db.session.add(ar)
            print('Created AptitudeResult')
        else:
            ar.aptitude_score = 85.0
            ar.integrity_score = 95.0
            print('Updated AptitudeResult')

        # Ensure Score
        s = Score.query.filter_by(application_id=application.id).first()
        if not s:
            s = Score(application_id=application.id, resume_score=70.0, aptitude_score=85.0, final_score=77.5, status='pending')
            db.session.add(s)
            print('Created Score')
        else:
            s.resume_score = 70.0
            s.aptitude_score = 85.0
            s.final_score = 77.5
            s.status = 'pending'
            print('Updated Score')

        db.session.commit()
        print('Done')
