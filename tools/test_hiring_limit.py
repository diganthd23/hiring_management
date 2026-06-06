import sys, io, json
sys.path.insert(0, 'hiring_platform')
from app import create_app, db
from app.models import Application, Score

app = create_app()

with app.app_context():
    db.create_all()
    client = app.test_client()

    def register(name, email, pw, role='candidate'):
        return client.post('/api/auth/register', json={'name': name, 'email': email, 'password': pw, 'role': role})

    def login(email, pw, role=None):
        payload = {'email': email, 'password': pw}
        if role:
            payload['role'] = role
        return client.post('/api/auth/login', json=payload)

    # Admin
    admin_email = 'admin@test.local'
    admin_pw = 'adminpass'
    register('Admin', admin_email, admin_pw, role='admin')
    resp = login(admin_email, admin_pw, role='admin')
    if resp.status_code != 200:
        print('Admin login failed', resp.status_code, resp.get_json())
        sys.exit(1)
    token_admin = resp.get_json()['data']['token']
    headers_admin = {'Authorization': f'Bearer {token_admin}'}

    # Create job with hiring_limit = 1
    job_payload = {
        'title': 'Test Job - Limit1',
        'description': 'Test job for hiring limit',
        'required_skills': ['Python'],
        'category': 'technical',
        'time_limit': 30,
        'question_count': 5,
        'resume_threshold': 50,
        'aptitude_threshold': 50,
        'hiring_limit': 1
    }
    r = client.post('/api/admin/jobs', json=job_payload, headers=headers_admin)
    print('create_job', r.status_code, r.get_json())
    if r.status_code not in (200,201):
        sys.exit(1)
    job = r.get_json()['data']
    job_id = job['id']

    # Candidate A register + login
    register('Cand A', 'canda@test.local', 'candpass', role='candidate')
    resp = login('canda@test.local', 'candpass', role='candidate')
    token_a = resp.get_json()['data']['token']
    user_a = resp.get_json()['data']['user']
    print('candA', user_a)

    # Create application for candidate A and mark selected directly in DB
    app_a = Application(candidate_id=user_a['id'], job_id=job_id, status='selected')
    db.session.add(app_a)
    db.session.flush()
    score = Score(application_id=app_a.id, resume_score=100.0, final_score=100.0, status='selected')
    db.session.add(score)
    db.session.commit()
    print('Candidate A application created and selected (DB)')

    # Candidate B register + login
    register('Cand B', 'candb@test.local', 'candpass', role='candidate')
    resp = login('candb@test.local', 'candpass', role='candidate')
    token_b = resp.get_json()['data']['token']
    user_b = resp.get_json()['data']['user']
    print('candB', user_b)

    headers_b = {'Authorization': f'Bearer {token_b}'}

    # Candidate B attempts to upload resume (should be blocked due to filled position)
    data = {
        'job_id': str(job_id)
    }
    data_files = {
        'file': (io.BytesIO(b'test data'), 'dummy.mp3')
    }
    # Flask test_client accepts files via data with tuples
    multipart = {}
    multipart.update(data)
    multipart.update(data_files)

    r = client.post('/api/resume/upload', data=multipart, headers=headers_b, content_type='multipart/form-data')
    print('candidate B upload', r.status_code, r.get_json())

    # Verify admin jobs list shows hired_count and is_closed
    r = client.get('/api/admin/jobs', headers=headers_admin)
    print('admin jobs', r.status_code, json.dumps(r.get_json(), indent=2))

    # Done
    print('TEST SCRIPT FINISHED')
