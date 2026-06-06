import os
from app import create_app, db

app = create_app()

if __name__ == '__main__':
    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    with app.app_context():
        db.create_all()
        print("Database schema verified/created successfully.")
        
    app.run(debug=True, host='0.0.0.0', port=5000)
