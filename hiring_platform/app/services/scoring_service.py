from flask import current_app
from app.models import db, Score, Job, Application

def calculate_final_score(score_record, job):
    """
    Calculates the final weighted score for a candidate application.
    """
    # 1. Fetch weights configuration
    # Check if job has custom weights stored
    weights = None
    if job.score_weights:
        weights = job.score_weights
    else:
        # Fallback to category weights in config
        weights = current_app.config['SCORE_WEIGHTS'].get(
            job.category, 
            current_app.config['SCORE_WEIGHTS']['technical']  # Fallback to technical
        )
        
    # 2. Extract scores (default to 0.0 if not yet set)
    r_score = score_record.resume_score or 0.0
    a_score = score_record.aptitude_score or 0.0
    t_score = score_record.technical_score or 0.0
    b_score = score_record.behavioral_score or 0.0
    ad_score = score_record.adaptability_score or 0.0
    
    # 3. Calculate weighted sum
    w_resume = weights.get('resume', 0.25)
    w_aptitude = weights.get('aptitude', 0.25)
    w_technical = weights.get('technical', 0.25)
    w_behavioral = weights.get('behavioral', 0.15)
    w_adaptability = weights.get('adaptability', 0.10)
    
    w_total_interview = w_technical + w_behavioral + w_adaptability
    
    # Compute the AI portion of the interview score
    if w_total_interview > 0:
        ai_interview_score = (
            t_score * w_technical +
            b_score * w_behavioral +
            ad_score * w_adaptability
        ) / w_total_interview
    else:
        ai_interview_score = 0.0
        
    # Combine with HR interview score if provided, otherwise default to AI score
    hr_score = getattr(score_record, 'hr_interview_score', None)
    if hr_score is not None:
        combined_interview_score = (ai_interview_score + hr_score) / 2.0
    else:
        combined_interview_score = ai_interview_score
        
    final_score = (
        r_score * w_resume +
        a_score * w_aptitude +
        combined_interview_score * w_total_interview
    )
    
    return round(final_score, 2), weights

def get_hiring_decision(final_score):
    """
    Maps final score to hiring decision status.
    - >= 75: Selected
    - 55-74: Pending (HR review)
    - < 55: Rejected
    """
    if final_score >= 75.0:
        return 'selected'
    elif final_score >= 55.0:
        return 'pending'
    else:
        return 'rejected'
