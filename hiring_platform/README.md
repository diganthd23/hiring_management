# Intelligent Hiring & Candidate Evaluation System

An AI-driven, full-stack candidate evaluation platform that automates the screening process across six stages: resume keyword NLP parsing, webcam proctored aptitude tests, situational speech interview transcription, behavioral linguistics reviews, multi-category weighting, and ReportLab PDF report generation.

---

## 🛠️ Installation & Setup

### 1. Prerequisites
- Python 3.8 or higher.
- `pip` package manager.
- `ffmpeg` installed on the system path (required locally for Whisper audio transcription; if not present, the system defaults to a robust Mock Transcription fallback).
- PostgreSQL database (optional; falls back to an SQLite file locally if `DATABASE_URL` is omitted).

### 2. Setup Workspace
Navigate into the platform directory:
```bash
cd hiring_platform
```

### 3. Install Python Dependencies
Install required packages using pip:
```bash
pip install -r requirements.txt
```

### 4. Download spaCy English Linguistic Model
Download the pre-trained English model for keyword parsing:
```bash
python -m spacy download en_core_web_sm
```

### 5. Setup Environment Variables
Copy `.env.example` to `.env` and fill in the values (SQLite is used by default if `DATABASE_URL` is left commented):
```bash
cp .env.example .env
```

---

## 🔌 Environment Variables

| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL Connection string | `postgresql://postgres:postgres@localhost:5432/hiring_db` |
| `SECRET_KEY` | Flask Application secret key | `dev-flask-secret-key-12345` |
| `JWT_SECRET_KEY` | Flask JWT validation secret | `dev-jwt-secret-key-12345` |
| `CLOUDINARY_CLOUD_NAME`| Cloudinary Storage credentials | `your_cloudinary_cloud_name` |
| `CLOUDINARY_API_KEY` | Cloudinary Storage API Key | `your_cloudinary_api_key` |
| `CLOUDINARY_API_SECRET`| Cloudinary Storage Secret | `your_cloudinary_api_secret` |
| `OPENAI_API_KEY` | OpenAI API Key (Optional) | `your_openai_api_key` |

---

## 🛢️ Database Seeding

Run the seed script to populate a sample company, 5 jobs, 20 aptitude questions, 1 Administrator, 1 HR Manager, and 1 Candidate:
```bash
python seed.py
```

### Seed Credentials:
- **Admin**: `admin@talentplatform.io` / `Admin123!`
- **HR Manager**: `hr@talentplatform.io` / `Hr123!`
- **Candidate**: `candidate@talentplatform.io` / `Candidate123!`

---

## 🚀 Running the Platform

Start the Flask development server:
```bash
python run.py
```
Open your browser and navigate to: `http://localhost:5000`

---

## 🧪 Pipeline Stage Reference

```mermaid
graph TD
    A[1. Register & Login] --> B[2. Resume Upload & NLP Match]
    B -->|Passed Threshold| C[3. Proctored Aptitude Test]
    B -->|Below Threshold| Z[Rejected]
    C -->|Passed Threshold| D[4. Schedule Interview]
    C -->|Below Threshold / Proctor Flag| Z
    D --> E[5. AI Speech Interview Evaluation]
    E --> F[6. Scoring Engine & HR Reviews]
    F -->|HR Decision Overrides| G[7. Report & Offer PDFs]
```

---

## 📡 API Reference Documentation

All API responses strictly adhere to the following JSON payload structure:
```json
{
  "success": true,
  "data": {},
  "message": "Description of action status."
}
```

### 🔐 Authentication Blueprint
- **`POST /auth/register`**: Creates a new user account.
  - Body: `{"name": "...", "email": "...", "password": "...", "role": "candidate|hr"}`
- **`POST /auth/login`**: Authenticates and issues JWT token.
  - Body: `{"email": "...", "password": "..."}`
  - Returns access token.

### 📄 Resume Blueprint
- **`POST /resume/upload`**: Parses uploaded resume (PDF/DOCX), runs spaCy tech matcher, TF-IDF cosine matching, and returns feedback.
  - Form Data: `file: FileObject`, `job_id: Integer`
  - Headers: `Authorization: Bearer <JWT>`

### 📝 Aptitude & Proctoring Blueprint
- **`GET /aptitude/start?job_id=X`**: Starts aptitude test; yields randomized questions (answers omitted).
- **`POST /aptitude/frame`**: Processes base64 webcam frame with OpenCV face tracking.
  - Body: `{"application_id": X, "frame": "base64_string..."}`
- **`POST /aptitude/tab-switch`**: Logs tab switch blur flags.
  - Body: `{"application_id": X}`
- **`POST /aptitude/submit`**: Compiles scores, computes integrity factor, and returns results.
  - Body: `{"application_id": X, "answers": {"Q_ID": "OptionText", ...}, "time_taken": Y}`

### 🗣️ Interview Blueprint
- **`POST /interview/schedule`**: Schedules date & time.
  - Body: `{"application_id": X, "date": "YYYY-MM-DD", "time": "HH:MM", "meeting_link": "..."}`
- **`POST /interview/upload-recording`**: Uploads interview recording, transcribes with Whisper, and evaluates tech, behavioral, and adaptability indexes.
  - Form Data: `file: FileObject`, `application_id: Integer`

### 📊 Scoring & Reports Blueprint
- **`GET /scoring/calculate?application_id=X`**: Returns final weighted score.
- **`POST /scoring/override`**: Manually overrides placement selection status.
  - Body: `{"application_id": X, "new_status": "selected|pending|rejected", "reason": "..."}`
- **`GET /reports/download?application_id=X&type=report|offer`**: Generates and downloads candidate ReportLab PDF summaries.
