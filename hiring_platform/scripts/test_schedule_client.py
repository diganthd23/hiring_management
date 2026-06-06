import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'hiring_platform'))
from app import create_app
from datetime import datetime, timedelta

app = create_app()
with app.app_context():
    client = app.test_client()
    login = client.post('/api/auth/login', json={'email': 'hr@talentplatform.io', 'password': 'Hr123!'})
    print('Login', login.status_code)
    if login.status_code != 200:
        print(login.get_json())
        raise SystemExit(1)
    token = login.get_json()['data']['token']
    headers = {'Authorization': f'Bearer {token}'}
    res = client.get('/api/interview/pipeline', headers=headers)
    data = res.get_json()
    apps = data['data']['candidates']
    app_to_schedule = None
    for a in apps:
        if a['status']=='aptitude_done':
            app_to_schedule = a
            break
    if not app_to_schedule:
        print('No aptitude_done app found')
    else:
        app_id = app_to_schedule['application_id']
        dt = (datetime.utcnow() + timedelta(days=2)).replace(minute=0, second=0, microsecond=0)
        scheduled_at = dt.isoformat()
        payload = {'application_id': app_id, 'scheduled_at': scheduled_at, 'meeting_link': 'https://meet.example/sched-test'}
        r = client.post('/api/interview/schedule', headers=headers, json=payload)
        print('Status', r.status_code)
        print(r.get_json())
