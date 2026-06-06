import sys
sys.path.insert(0, 'hiring_platform')
from app import create_app, db
from sqlalchemy import text
app = create_app()
with app.app_context():
    res = db.session.execute(text("PRAGMA table_info('jobs');")).fetchall()
    cols = [r[1] for r in res]
    print('jobs table columns:', cols)
    if 'hiring_limit' not in cols:
        print('Adding hiring_limit column...')
        db.session.execute(text('ALTER TABLE jobs ADD COLUMN hiring_limit INTEGER;'))
        db.session.commit()
        print('Column added')
    else:
        print('Column already exists')
