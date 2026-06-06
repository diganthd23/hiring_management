import os
import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import inch
from app.models import db, Application, Job, User, Resume, AptitudeResult, Interview, Score, Report

def make_progress_bar_table(score):
    """
    Creates a visual progress bar representation as a Table flowable.
    """
    score = max(0.0, min(100.0, float(score)))
    # Total width of the progress bar is 200 points
    filled_width = (score / 100.0) * 200
    empty_width = 200 - filled_width
    
    # Define fill color based on score value
    if score >= 75.0:
        bar_color = colors.HexColor('#10B981') # Success Green
    elif score >= 55.0:
        bar_color = colors.HexColor('#F59E0B') # Warning Orange
    else:
        bar_color = colors.HexColor('#EF4444') # Danger Red
        
    data = [['', '']]
    # We use a nested table structure for the bar
    bar_table = Table(data, colWidths=[filled_width or 1, empty_width or 1], rowHeights=[14])
    bar_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), bar_color),
        ('BACKGROUND', (1, 0), (1, 0), colors.HexColor('#E5E7EB')), # Grey bg
        ('PADDING', (0, 0), (-1, -1), 0),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    return bar_table

def generate_candidate_report(application_id, output_dir):
    """
    Generates a structured, styled candidate evaluation report PDF.
    """
    application = Application.query.get(application_id)
    if not application:
        raise ValueError("Application not found.")
        
    job = Job.query.get(application.job_id)
    candidate = User.query.get(application.candidate_id)
    resume = Resume.query.filter_by(application_id=application_id).first()
    aptitude = AptitudeResult.query.filter_by(application_id=application_id).first()
    interview = Interview.query.filter_by(application_id=application_id).first()
    score_rec = Score.query.filter_by(application_id=application_id).first()
    
    if not score_rec:
        raise ValueError("Candidate evaluation scores not yet compiled. Complete all stages first.")
        
    pdf_filename = f"report_{application_id}.pdf"
    pdf_path = os.path.join(output_dir, pdf_filename)
    
    # Set document margins
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        rightMargin=54, leftMargin=54,
        topMargin=54, bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Palette
    primary_color = colors.HexColor('#6366F1')   # Indigo
    secondary_color = colors.HexColor('#0EA5E9') # Sky Blue
    success_color = colors.HexColor('#10B981')   # Success Green
    danger_color = colors.HexColor('#EF4444')    # Danger Red
    dark_neutral = colors.HexColor('#1F2937')    # Dark grey
    light_neutral = colors.HexColor('#F9FAFB')   # Off white
    
    # Custom Typography Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        textColor=primary_color,
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        textColor=colors.HexColor('#4B5563'),
        spaceAfter=30
    )
    
    section_title = ParagraphStyle(
        'SectionTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=16,
        textColor=dark_neutral,
        spaceBefore=15,
        spaceAfter=10,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10.5,
        textColor=colors.HexColor('#374151'),
        leading=15,
        spaceAfter=8
    )
    
    bullet_style = ParagraphStyle(
        'DocBullet',
        parent=body_style,
        leftIndent=20,
        bulletIndent=10,
        spaceAfter=5
    )
    
    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        textColor=colors.white
    )
    
    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        textColor=dark_neutral,
        leading=12
    )

    table_cell_match = ParagraphStyle(
        'TableCellMatch',
        parent=table_cell_style,
        fontName='Helvetica-Bold',
        textColor=success_color
    )
    
    table_cell_gap = ParagraphStyle(
        'TableCellGap',
        parent=table_cell_style,
        fontName='Helvetica-Bold',
        textColor=danger_color
    )

    story = []
    
    # 1. Document Header
    story.append(Paragraph("AI-BASED INTELLIGENT CANDIDATE EVALUATION REPORT", title_style))
    story.append(Paragraph(f"Generated on {datetime.utcnow().strftime('%B %d, %Y')} | Application ID: {application_id}", subtitle_style))
    story.append(Spacer(1, 10))
    
    # 2. Candidate Profile Table
    profile_data = [
        [Paragraph("<b>Candidate Name:</b>", body_style), Paragraph(candidate.name, body_style),
         Paragraph("<b>Position Applied:</b>", body_style), Paragraph(job.title, body_style)],
        [Paragraph("<b>Email Address:</b>", body_style), Paragraph(candidate.email, body_style),
         Paragraph("<b>Category:</b>", body_style), Paragraph(job.category.capitalize(), body_style)],
        [Paragraph("<b>Application Status:</b>", body_style), Paragraph(f"<b>{application.status.upper()}</b>", body_style),
         Paragraph("<b>Final Match Score:</b>", body_style), Paragraph(f"<b>{score_rec.final_score}%</b>", body_style)]
    ]
    profile_table = Table(profile_data, colWidths=[120, 130, 120, 134])
    profile_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), light_neutral),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('PADDING', (0, 0), (-1, -1), 10),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(profile_table)
    story.append(Spacer(1, 20))
    
    # 3. Score Breakdown Section
    story.append(Paragraph("Stage-by-Stage Performance", section_title))
    
    # Build stage rows
    stage_rows = [
        [
            Paragraph("<b>Evaluation Stage</b>", table_header_style), 
            Paragraph("<b>Weight</b>", table_header_style),
            Paragraph("<b>Score</b>", table_header_style), 
            Paragraph("<b>Visual Progress</b>", table_header_style)
        ]
    ]
    
    # Add stages data
    stages = [
        ("Resume Parsing & NLP Similarity", "25%", score_rec.resume_score),
        ("Proctored Aptitude Test", "25%", score_rec.aptitude_score),
        ("AI Technical Speech Interview", "25%", score_rec.technical_score),
        ("AI Behavioral Interview", "15%", score_rec.behavioral_score),
        ("AI Adaptability Interview", "10%", score_rec.adaptability_score)
    ]
    
    for title, weight, score in stages:
        progress_bar = make_progress_bar_table(score)
        stage_rows.append([
            Paragraph(title, table_cell_style),
            Paragraph(weight, table_cell_style),
            Paragraph(f"{score}%", table_cell_style),
            progress_bar
        ])
        
    score_table = Table(stage_rows, colWidths=[180, 50, 50, 224])
    score_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), primary_color),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, light_neutral]),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 20))
    
    # 4. Skills Gap Analysis Table
    story.append(Paragraph("Skills Match & Gap Analysis", section_title))
    
    # Handle case where resume might not exist
    candidate_skills_lower = [s.lower() for s in (resume.extracted_skills if resume else [])]
    required_skills = job.required_skills or []
    
    skill_rows = [
        [
            Paragraph("<b>Required Skill</b>", table_header_style),
            Paragraph("<b>Match Status</b>", table_header_style),
            Paragraph("<b>Feedback Details</b>", table_header_style)
        ]
    ]
    
    for req in required_skills:
        matched = req.lower() in candidate_skills_lower
        status_para = Paragraph("Matched", table_cell_match) if matched else Paragraph("Missing", table_cell_gap)
        details = "Skill identified and extracted from resume text." if matched else "Not detected in candidate's resume keywords."
        
        skill_rows.append([
            Paragraph(req, table_cell_style),
            status_para,
            Paragraph(details, table_cell_style)
        ])
        
    if not required_skills:
        skill_rows.append([Paragraph("No required skills defined for this position.", table_cell_style), Paragraph("-", table_cell_style), Paragraph("-", table_cell_style)])
        
    skill_table = Table(skill_rows, colWidths=[120, 100, 284])
    skill_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), secondary_color),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, light_neutral]),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(skill_table)
    story.append(Spacer(1, 20))
    
    # Page Break for clean reading
    story.append(PageBreak())
    
    # 5. AI Interview Linguistics & Behavioral Evaluation
    story.append(Paragraph("AI Behavioral Linguistics & Adaptability Analysis", section_title))
    
    # Determine strength/weaknesses based on behavioral stats
    beh_score = score_rec.behavioral_score
    adp_score = score_rec.adaptability_score
    
    strengths = []
    weaknesses = []
    
    if beh_score >= 80:
        strengths.append("Demonstrates exceptional vocabulary richness and dynamic structural storytelling.")
        strengths.append("High sentence complexity and communication pacing consistency.")
    elif beh_score >= 60:
        strengths.append("Competent, organized presentation structure with clear beginning, body, and conclusion phases.")
        weaknesses.append("Uses moderate verbal fillers ('like', 'um') which interrupt speech rhythm.")
    else:
        strengths.append("Able to answer structured inquiries directly.")
        weaknesses.append("Linguistic patterns show high reliance on filler phrases and low length variance, suggesting repetitive structure.")
        weaknesses.append("Lacks structured speech completion markers (opening-body-conclusion flow).")
        
    if adp_score >= 80:
        strengths.append("Excellent situational problem-solving skills with a clear focus on proposing solutions and assessing tradeoffs.")
    elif adp_score >= 60:
        strengths.append("Demonstrates capability to identify challenging scenarios and propose solutions.")
        weaknesses.append("Weak articulation of tradeoffs or alternative solutions in crisis-based prompts.")
    else:
        weaknesses.append("Struggles to identify trade-offs in scenario questions; focuses too heavily on single-track actions without comparing alternatives.")

    story.append(Paragraph("<b>Linguistic Strengths:</b>", body_style))
    for s in strengths:
        story.append(Paragraph(f"• {s}", bullet_style))
        
    if weaknesses:
        story.append(Spacer(1, 5))
        story.append(Paragraph("<b>Development Opportunities:</b>", body_style))
        for w in weaknesses:
            story.append(Paragraph(f"• {w}", bullet_style))
            
    story.append(Spacer(1, 15))
    
    # 6. Overall Recommendation
    story.append(Paragraph("Overall Recommendation & Decision", section_title))
    
    rec_status = score_rec.status.upper()
    override_text = ""
    if score_rec.hr_override:
        override_text = f" (HR Decision Override: {score_rec.override_reason})"
        
    rec_desc = ""
    if rec_status == 'SELECTED':
        rec_desc = "The candidate has demonstrated superior match criteria across all stages, scoring in the top percentile. The automated system recommends issuing an immediate offer."
    elif rec_status == 'PENDING':
        rec_desc = "The candidate displays strong competency but falls slightly short in technical index matching or behavioral criteria. Recommended for additional manual interview verification by HR."
    else:
        rec_desc = "The candidate's scores do not satisfy the minimum category requirements. The application is rejected."
        
    rec_data = [
        [Paragraph(f"<b>DECISION METRIC: {rec_status}{override_text}</b>", ParagraphStyle('RecBold', parent=body_style, textColor=colors.white, fontName='Helvetica-Bold'))],
        [Paragraph(rec_desc, body_style)]
    ]
    
    rec_table_color = success_color if rec_status == 'SELECTED' else (colors.HexColor('#F59E0B') if rec_status == 'PENDING' else danger_color)
    
    rec_table = Table(rec_data, colWidths=[504])
    rec_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), rec_table_color),
        ('BACKGROUND', (0, 1), (0, 1), light_neutral),
        ('BOX', (0, 0), (-1, -1), 1, rec_table_color),
        ('PADDING', (0, 0), (-1, -1), 12),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(rec_table)
    
    # Build Document
    doc.build(story)
    return pdf_path

def generate_offer_letter(application_id, output_dir):
    """
    Generates a formal, beautiful company offer letter PDF using ReportLab.
    """
    application = Application.query.get(application_id)
    if not application:
        raise ValueError("Application not found.")
        
    job = Job.query.get(application.job_id)
    candidate = User.query.get(application.candidate_id)
    
    pdf_filename = f"offer_{application_id}.pdf"
    pdf_path = os.path.join(output_dir, pdf_filename)
    
    # Set document margins
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        rightMargin=54, leftMargin=54,
        topMargin=54, bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    primary_color = colors.HexColor('#6366F1')
    dark_neutral = colors.HexColor('#1F2937')
    
    title_style = ParagraphStyle(
        'LetterheadTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=26,
        textColor=primary_color,
        alignment=0, # Left aligned
        spaceAfter=5
    )
    
    letterhead_sub = ParagraphStyle(
        'LetterheadSub',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        textColor=colors.HexColor('#6B7280'),
        spaceAfter=15
    )
    
    body_style = ParagraphStyle(
        'LetterBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        textColor=dark_neutral,
        leading=18,
        spaceAfter=12
    )
    
    bold_body_style = ParagraphStyle(
        'LetterBodyBold',
        parent=body_style,
        fontName='Helvetica-Bold'
    )
    
    story = []
    
    # 1. Company Letterhead
    story.append(Paragraph("TALENT PLATFORM INC.", title_style))
    story.append(Paragraph("100 Innovation Way, Tech District, Suite 500 | HR@talentplatform.io", letterhead_sub))
    
    # Decorative colored line divider
    line_data = [['']]
    line_table = Table(line_data, colWidths=[504], rowHeights=[3])
    line_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), primary_color),
        ('PADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(line_table)
    story.append(Spacer(1, 25))
    
    # Date
    current_date = datetime.utcnow().strftime('%B %d, %Y')
    story.append(Paragraph(f"<b>Date:</b> {current_date}", body_style))
    story.append(Spacer(1, 10))
    
    # Recipient Info
    story.append(Paragraph(f"<b>To:</b>", body_style))
    story.append(Paragraph(f"{candidate.name}", bold_body_style))
    story.append(Paragraph(f"Email: {candidate.email}", body_style))
    story.append(Spacer(1, 15))
    
    # Subject
    story.append(Paragraph(f"<b>Subject: Offer of Employment for the position of {job.title}</b>", bold_body_style))
    story.append(Spacer(1, 15))
    
    # Salutation
    story.append(Paragraph(f"Dear {candidate.name},", body_style))
    
    # Letter Body
    intro_text = (
        f"Following the successful completion of our comprehensive evaluation pipeline—including resume assessment, "
        f"proctored aptitude evaluations, and multi-stage conversational artificial intelligence interviews—we are "
        f"absolutely thrilled to extend you a formal offer of employment for the position of <b>{job.title}</b> "
        f"at Talent Platform Inc."
    )
    story.append(Paragraph(intro_text, body_style))
    
    details_intro = "The detailed terms and conditions of your employment contract are specified below:"
    story.append(Paragraph(details_intro, body_style))
    
    # Employment Details Table
    details_data = [
        [Paragraph("<b>Job Title:</b>", body_style), Paragraph(job.title, body_style)],
        [Paragraph("<b>Category:</b>", body_style), Paragraph(job.category.capitalize(), body_style)],
        [Paragraph("<b>Department:</b>", body_style), Paragraph("Engineering & Technical Operations", body_style)],
        [Paragraph("<b>Proposed Start Date:</b>", body_style), Paragraph("Within 30 Days of Acceptance", body_style)],
        [Paragraph("<b>Hiring Manager:</b>", body_style), Paragraph("Talent Platform Recruitment Committee", body_style)]
    ]
    details_table = Table(details_data, colWidths=[150, 354])
    details_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#F9FAFB')]),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(details_table)
    story.append(Spacer(1, 15))
    
    close_text = (
        "We are confident that your technical skills, adaptive thinking, and communication profile, as demonstrated "
        "throughout our automated screening, make you an outstanding fit for our rapidly expanding workforce. "
        "We look forward to collaborating together on the next generation of our intelligent automation solutions."
    )
    story.append(Paragraph(close_text, body_style))
    
    accept_instruction = (
        "To indicate your acceptance of this offer, please sign and return the copy of this document to our HR team "
        "within 7 business days of receipt."
    )
    story.append(Paragraph(accept_instruction, body_style))
    story.append(Spacer(1, 30))
    
    # Signature Section
    sig_data = [
        [Paragraph("Sincerely,", body_style), Paragraph("Accepted By,", body_style)],
        [Spacer(1, 40), Spacer(1, 40)], # space for sign
        [Paragraph("_____________________________<br/><b>Human Resources Department</b><br/>Talent Platform Inc.", body_style),
         Paragraph("_____________________________<br/><b>Candidate Signature</b><br/>Date: ____ / ____ / ________", body_style)]
    ]
    sig_table = Table(sig_data, colWidths=[250, 254])
    sig_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(sig_table)
    
    # Build document
    doc.build(story)
    return pdf_path
