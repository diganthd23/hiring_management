import sys, os, io, json, tempfile, uuid
sys.path.insert(0, os.path.join(os.getcwd(), 'hiring_platform'))

from app import create_app
from app.models import Job, AptitudeQuestion
from datetime import datetime, timedelta

app = create_app()

with app.app_context():
    client = app.test_client()

    # 1) Register a fresh test candidate
    unique = str(uuid.uuid4())[:8]
    test_email = f"testcand+{unique}@example.com"
    password = "TestPass123!"
    print('\n=== Registering candidate:', test_email)
    reg = client.post('/api/auth/register', json={
        'name': 'E2E Test Candidate',
        'email': test_email,
        'password': password,
        'role': 'candidate'
    })
    print('Register status:', reg.status_code, reg.get_json())

    # 2) Candidate login
    login = client.post('/api/auth/login', json={'email': test_email, 'password': password, 'role': 'candidate'})
    if login.status_code != 200:
        print('Login failed:', login.status_code, login.get_json())
        sys.exit(1)
    token = login.get_json()['data']['token']
    headers = {'Authorization': f'Bearer {token}'}
    print('\n=== Candidate logged in')

    # 3) Choose a job
    job = Job.query.order_by(Job.id.asc()).first()
    if not job:
        print('No job found. Seed the DB first.')
        sys.exit(1)
    job_id = job.id
    print('Selected job:', job.title, '(id=', job_id, ')')

    # 4) Create a .docx resume with matching skills
    try:
        import docx
        tmpf = tempfile.NamedTemporaryFile(delete=False, suffix='.docx')
        doc = docx.Document()
        doc.add_heading('Resume - E2E Test Candidate', level=1)
        doc.add_paragraph('Experienced engineer with skills in: ' + ', '.join(job.required_skills))
        doc.add_paragraph('\nWorked on Flask, SQL and Docker projects. Familiar with REST APIs and Git.')
        doc.save(tmpf.name)
        resume_path = tmpf.name
        print('\nCreated test resume at', resume_path)
    except Exception as e:
        print('Failed to create docx resume:', e)
        sys.exit(1)

    # 5) Upload resume
    print('\n=== Uploading resume...')
    with open(resume_path, 'rb') as f:
        data = {
            'job_id': str(job_id),
            'file': (f, 'resume.docx')
        }
        res = client.post('/api/resume/upload', data=data, headers=headers)
    print('Upload status:', res.status_code)
    print(json.dumps(res.get_json(), indent=2))
    if res.status_code != 200:
        print('Resume upload failed; aborting.')
        sys.exit(1)

    application_id = res.get_json()['data']['application_id']

    # 6) Start aptitude test
    print('\n=== Starting aptitude test...')
    res_start = client.get(f'/api/aptitude/start?job_id={job_id}', headers=headers)
    print('Start status:', res_start.status_code)
    if res_start.status_code != 200:
        print(res_start.get_json())
        sys.exit(1)
    questions = res_start.get_json()['data']['questions']
    print('Got', len(questions), 'questions')

    # 7) Prepare correct answers by reading DB
    answers = {}
    for q in questions:
        qid = q['id']
        quest = AptitudeQuestion.query.get(qid)
        if not quest:
            print('Question missing in DB:', qid)
            continue
        answers[str(qid)] = quest.correct_answer

    # 8) Submit aptitude answers
    print('\n=== Submitting aptitude answers (all correct)')
    res_submit = client.post('/api/aptitude/submit', json={'application_id': application_id, 'answers': answers, 'time_taken': 120}, headers=headers)
    print('Submit status:', res_submit.status_code)
    print(json.dumps(res_submit.get_json(), indent=2))

    # 9) HR login to schedule interview
    print('\n=== HR login to schedule interview')
    hr_login = client.post('/api/auth/login', json={'email': 'hr@talentplatform.io', 'password': 'Hr123!', 'role': 'hr'})
    if hr_login.status_code != 200:
        print('HR login failed', hr_login.status_code, hr_login.get_json())
        sys.exit(1)
    hr_token = hr_login.get_json()['data']['token']
    hr_headers = {'Authorization': f'Bearer {hr_token}'}

    scheduled_dt = (datetime.utcnow() + timedelta(days=1)).replace(microsecond=0).isoformat() + 'Z'
    payload = {'application_id': application_id, 'scheduled_at': scheduled_dt, 'meeting_link': 'https://meet.google.com/test-e2e'}
    print('\nScheduling interview at', scheduled_dt)
    sched = client.post('/api/interview/schedule', json=payload, headers=hr_headers)
    print('Schedule status:', sched.status_code)
    print(json.dumps(sched.get_json(), indent=2))

    # 10) Candidate uploads mock recording
    print('\n=== Candidate uploading mock recording')
    tmp_audio = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
    tmp_audio.write(b'This is a mock mp3 file for testing audio upload. Not real audio.')
    tmp_audio.flush(); tmp_audio.close()

    with open(tmp_audio.name, 'rb') as f:
        data = {'application_id': str(application_id), 'file': (f, 'interview.mp3')}
        rec = client.post('/api/interview/upload-recording', data=data, headers=headers)
    print('Upload-recording status:', rec.status_code)
    print(json.dumps(rec.get_json(), indent=2))

    # 11) Final pipeline check (HR)
    print('\n=== Final pipeline check (HR)')
    final = client.get('/api/interview/pipeline', headers=hr_headers)
    print('Pipeline status:', final.status_code)
    print(json.dumps(final.get_json(), indent=2))

    print('\n=== E2E Test Completed ===')
