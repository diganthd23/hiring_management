import sys, os, json
sys.path.insert(0, os.path.join(os.getcwd(), 'hiring_platform'))
from app import create_app
from datetime import datetime, timedelta

app = create_app()
with app.app_context():
    client = app.test_client()
    login = client.post('/api/auth/login', json={'email': 'hr@talentplatform.io', 'password': 'Hr123!'})
    if login.status_code != 200:
        print('Login failed', login.status_code, login.get_json())
        sys.exit(1)
    token = login.get_json()['data']['token']
    headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}

    # schedule 24 hours from now
    scheduled_dt = (datetime.utcnow() + timedelta(days=1)).replace(microsecond=0).isoformat() + 'Z'
    payload = {'application_id': 2, 'scheduled_at': scheduled_dt, 'meeting_link': 'https://meet.google.com/xyz-abc-123'}
    res = client.post('/api/interview/schedule', data=json.dumps(payload), headers=headers)
    print('Schedule status:', res.status_code)
    print(json.dumps(res.get_json(), indent=2))
