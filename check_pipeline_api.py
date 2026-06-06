import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'hiring_platform'))
from app import create_app

app = create_app()

with app.app_context():
    client = app.test_client()
    login = client.post('/api/auth/login', json={'email': 'hr@talentplatform.io', 'password': 'Hr123!'})
    print('Login status:', login.status_code)
    print(login.get_json())
    if login.status_code != 200:
        print('Login failed')
        sys.exit(1)
    token = login.get_json()['data']['token']
    headers = {'Authorization': f'Bearer {token}'}
    res = client.get('/api/interview/pipeline', headers=headers)
    print('Pipeline status:', res.status_code)
    import json
    print(json.dumps(res.get_json(), indent=2))
