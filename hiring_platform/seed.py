import os
from app import create_app, db
from app.models import User, Company, Job, AptitudeQuestion
from app import bcrypt

app = create_app()

def seed_database():
    with app.app_context():
        # Ensure database tables exist
        db.create_all()
        
        print("Clearing existing seed data...")
        # Clear existing data to ensure idempotent runs
        AptitudeQuestion.query.delete()
        Job.query.delete()
        Company.query.delete()
        User.query.delete()
        db.session.commit()
        
        print("Seeding users...")
        # 1. Seed Users (Bcrypt hashed)
        admin_pass = bcrypt.generate_password_hash("Admin123!").decode('utf-8')
        hr_pass = bcrypt.generate_password_hash("Hr123!").decode('utf-8')
        candidate_pass = bcrypt.generate_password_hash("Candidate123!").decode('utf-8')
        
        admin_user = User(name="Administrator", email="admin@talentplatform.io", password_hash=admin_pass, role="admin")
        hr_user = User(name="Sarah Jenkins (HR)", email="hr@talentplatform.io", password_hash=hr_pass, role="hr")
        candidate_user = User(name="John Doe", email="candidate@talentplatform.io", password_hash=candidate_pass, role="candidate")
        
        db.session.add_all([admin_user, hr_user, candidate_user])
        db.session.flush() # loads IDs
        
        print("Seeding company...")
        # 2. Seed Company
        company = Company(
            name="Talent Platform Inc.",
            logo_url="https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=100&auto=format&fit=crop",
            description="Leading builder of AI automation tools and recruitment platforms."
        )
        db.session.add(company)
        db.session.flush()
        
        print("Seeding jobs...")
        # 3. Seed 5 Jobs
        jobs_data = [
            {
                "title": "Senior Python Backend Engineer",
                "description": "We are looking for a Senior Backend Developer proficient in Flask, PostgreSQL, and microservices architecture to scale our AI APIs.",
                "required_skills": ["Python", "Flask", "SQL", "PostgreSQL", "Docker", "Git", "REST"],
                "category": "technical",
                "time_limit": 15,
                "question_count": 8,
                "resume_threshold": 60.0,
                "aptitude_threshold": 60.0
            },
            {
                "title": "React Frontend Developer",
                "description": "Join our design-focused team building sleek, responsive web frontends. Expert knowledge of React, Tailwind CSS, and state management is required.",
                "required_skills": ["JavaScript", "TypeScript", "React", "HTML", "CSS", "Tailwind CSS", "Vite", "Git"],
                "category": "technical",
                "time_limit": 20,
                "question_count": 8,
                "resume_threshold": 50.0,
                "aptitude_threshold": 50.0
            },
            {
                "title": "Technical Product Manager",
                "description": "Drive product execution from conception to launch. Coordinates with engineering teams using Agile methodologies to deliver platform features.",
                "required_skills": ["Agile", "Scrum", "Kanban", "Jira", "System Design", "Slack", "Notion"],
                "category": "management",
                "time_limit": 25,
                "question_count": 6,
                "resume_threshold": 55.0,
                "aptitude_threshold": 50.0
            },
            {
                "title": "Machine Learning Engineer",
                "description": "Develop and deploy computer vision and NLP models. Proficiency in PyTorch, TensorFlow, and spaCy is essential.",
                "required_skills": ["Python", "Machine Learning", "TensorFlow", "PyTorch", "Pandas", "NumPy", "spaCy", "Git"],
                "category": "technical",
                "time_limit": 20,
                "question_count": 8,
                "resume_threshold": 65.0,
                "aptitude_threshold": 65.0
            },
            {
                "title": "Digital Growth Marketer",
                "description": "Execute omni-channel acquisition strategies. Analyze funnel rates using Google Analytics, Mixpanel, and Notion tracking documents.",
                "required_skills": ["Google Analytics", "Mixpanel", "Slack", "Notion", "HTML", "CSS"],
                "category": "non-technical",
                "time_limit": 15,
                "question_count": 5,
                "resume_threshold": 45.0,
                "aptitude_threshold": 45.0
            }
        ]
        
        for jd in jobs_data:
            job = Job(
                company_id=company.id,
                title=jd["title"],
                description=jd["description"],
                required_skills=jd["required_skills"],
                category=jd["category"],
                time_limit=jd["time_limit"],
                question_count=jd["question_count"],
                resume_threshold=jd["resume_threshold"],
                aptitude_threshold=jd["aptitude_threshold"]
            )
            db.session.add(job)
            
        print("Seeding 20 aptitude questions...")
        # 4. Seed 20 Aptitude Questions (10 tech, 5 management, 5 non-tech)
        questions_data = [
            # Technical Questions (10)
            {
                "job_category": "technical",
                "text": "What is the time complexity of searching in a balanced Binary Search Tree (BST)?",
                "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
                "correct_answer": "O(log n)",
                "difficulty": "easy"
            },
            {
                "job_category": "technical",
                "text": "Which HTTP status code represents an unauthorized client error request?",
                "options": ["400 Bad Request", "401 Unauthorized", "403 Forbidden", "404 Not Found"],
                "correct_answer": "401 Unauthorized",
                "difficulty": "easy"
            },
            {
                "job_category": "technical",
                "text": "In Python, which data structure represents an unordered collection of unique elements?",
                "options": ["List", "Tuple", "Dictionary", "Set"],
                "correct_answer": "Set",
                "difficulty": "easy"
            },
            {
                "job_category": "technical",
                "text": "What does ACID stand for in database transaction management?",
                "options": [
                    "Atomicity, Consistency, Isolation, Durability",
                    "Access, Control, Integration, Distribution",
                    "Availability, Concurrency, Indexing, Delivery",
                    "Algorithm, Complexity, Iteration, Dependency"
                ],
                "correct_answer": "Atomicity, Consistency, Isolation, Durability",
                "difficulty": "medium"
            },
            {
                "job_category": "technical",
                "text": "Which Docker instruction sets the default command executed when running a container?",
                "options": ["RUN", "CMD", "ENTRYPOINT", "EXPOSE"],
                "correct_answer": "CMD",
                "difficulty": "medium"
            },
            {
                "job_category": "technical",
                "text": "What is the purpose of the foreign key constraint in relational databases?",
                "options": [
                    "To speed up query searches",
                    "To enforce referential integrity between tables",
                    "To index primary fields",
                    "To store non-relational document trees"
                ],
                "correct_answer": "To enforce referential integrity between tables",
                "difficulty": "easy"
            },
            {
                "job_category": "technical",
                "text": "Which Git command is used to record changes to the local repository?",
                "options": ["git pull", "git push", "git commit", "git checkout"],
                "correct_answer": "git commit",
                "difficulty": "easy"
            },
            {
                "job_category": "technical",
                "text": "What is the primary difference between multiprocessing and multithreading in CPU task execution?",
                "options": [
                    "Multiprocessing shares memory space; multithreading does not",
                    "Multithreading shares the memory space of the parent process; multiprocessing runs in isolated memories",
                    "Multiprocessing is only supported on Windows; multithreading on Linux",
                    "Threads can never run concurrently; processes always do"
                ],
                "correct_answer": "Multithreading shares the memory space of the parent process; multiprocessing runs in isolated memories",
                "difficulty": "hard"
            },
            {
                "job_category": "technical",
                "text": "Which of the following is NOT a supervised machine learning algorithm?",
                "options": ["Linear Regression", "Support Vector Machines", "K-Means Clustering", "Random Forest"],
                "correct_answer": "K-Means Clustering",
                "difficulty": "medium"
            },
            {
                "job_category": "technical",
                "text": "What does a CSS declaration 'justify-content: center' do in Flexbox layout alignment?",
                "options": [
                    "Aligns items along the cross axis",
                    "Aligns items along the main axis",
                    "Adds margins to the top and bottom of elements",
                    "Centers text characters within a block"
                ],
                "correct_answer": "Aligns items along the main axis",
                "difficulty": "easy"
            },
            
            # Management Questions (5)
            {
                "job_category": "management",
                "text": "Under the Scrum framework, who is responsible for maximizing the value of the product resulting from the work of the Development Team?",
                "options": ["Scrum Master", "Product Owner", "Project Lead", "CEO"],
                "correct_answer": "Product Owner",
                "difficulty": "medium"
            },
            {
                "job_category": "management",
                "text": "What is the primary purpose of a Daily Standup meeting in Agile methodologies?",
                "options": [
                    "To report detailed status updates to the manager",
                    "To plan the next sprint goals and backlog sizing",
                    "To sync team progress, outline daily tasks, and flag blockers",
                    "To demonstrate working software build features to clients"
                ],
                "correct_answer": "To sync team progress, outline daily tasks, and flag blockers",
                "difficulty": "easy"
            },
            {
                "job_category": "management",
                "text": "In project planning, what does the 'Critical Path' represent?",
                "options": [
                    "The list of easiest tasks to complete",
                    "The sequence of dependent stages determining the minimum time needed for project completion",
                    "The team's daily velocity calculation",
                    "A feedback loop for clients during integration testing"
                ],
                "correct_answer": "The sequence of dependent stages determining the minimum time needed for project completion",
                "difficulty": "hard"
            },
            {
                "job_category": "management",
                "text": "If a developer reports that a critical dependency is blocking their feature release 2 days before the sprint review, what should a Scrum Master do?",
                "options": [
                    "Postpone the sprint review deadline",
                    "Instruct the developer to work overtime",
                    "Collaborate with the team to identify workarounds, log/escalate the dependency blocker, and assist in resolution",
                    "Remove the feature from the product backlog entirely"
                ],
                "correct_answer": "Collaborate with the team to identify workarounds, log/escalate the dependency blocker, and assist in resolution",
                "difficulty": "medium"
            },
            {
                "job_category": "management",
                "text": "Which Agile metric measures the amount of work completed by a team during a single sprint cycle?",
                "options": ["Velocity", "Burn-up rate", "Lead time", "Cumulative flow chart"],
                "correct_answer": "Velocity",
                "difficulty": "easy"
            },
            
            # Non-Technical Questions (5)
            {
                "job_category": "non-technical",
                "text": "If a customer submits an angry ticket regarding a system interface issue, what is the best first course of action?",
                "options": [
                    "Immediately close the ticket as it violates tone policy",
                    "Acknowledge the customer's frustration, show empathy, validate the problem, and provide a clear plan for resolution",
                    "Argue that the issue is on their local computer configurations",
                    "Forward the ticket to the CEO"
                ],
                "correct_answer": "Acknowledge the customer's frustration, show empathy, validate the problem, and provide a clear plan for resolution",
                "difficulty": "easy"
            },
            {
                "job_category": "non-technical",
                "text": "Identify the missing number in the sequence: 2, 6, 12, 20, 30, ?",
                "options": ["36", "40", "42", "48"],
                "correct_answer": "42",
                "difficulty": "medium"
            },
            {
                "job_category": "non-technical",
                "text": "Which of the following is the most effective way to coordinate asynchronous updates with a remote team?",
                "options": [
                    "Schedule a 2-hour meeting every morning",
                    "Use shared tracking tools (e.g. Notion, Jira) and write concise summaries in central team channels",
                    "Send individual SMS messages to everyone",
                    "Call everyone on the phone sequentially"
                ],
                "correct_answer": "Use shared tracking tools (e.g. Notion, Jira) and write concise summaries in central team channels",
                "difficulty": "easy"
            },
            {
                "job_category": "non-technical",
                "text": "A desk organizer holds 4 pens, 3 pencils, and 2 highlighters. If you select one writing instrument at random, what is the probability it is NOT a pencil?",
                "options": ["1/3", "2/3", "4/9", "5/9"],
                "correct_answer": "2/3",
                "difficulty": "medium"
            },
            {
                "job_category": "non-technical",
                "text": "Which term describes a conscious effort to understand the speaker's perspective, ask clarifying queries, and reflect on comments?",
                "options": ["Passive listening", "Active listening", "Cognitive resonance", "Empirical communication"],
                "correct_answer": "Active listening",
                "difficulty": "easy"
            }
        ]
        
        for qd in questions_data:
            q = AptitudeQuestion(
                job_category=qd["job_category"],
                text=qd["text"],
                options=qd["options"],
                correct_answer=qd["correct_answer"],
                difficulty=qd["difficulty"]
            )
            db.session.add(q)
            
        db.session.commit()
        print("Database seeded successfully with users, company, jobs, and questions!")

if __name__ == '__main__':
    seed_database()
