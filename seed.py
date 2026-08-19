"""
Run with: python seed.py
Populates the 4 MVP career paths with their module/lesson/project structure.
Safe to re-run — it skips careers that already exist.
"""

from app import create_app
from extensions import db
from models.career import CareerPath, Module, Lesson
from models.project import Project

ROADMAP_MODULES = [
    (1, "Foundations", "Weeks 1-6", "Set up essential skills, tools, and learning habits."),
    (2, "Build in public", "Weeks 7-14", "Turn skills into visible portfolio projects."),
    (3, "Specialise", "Weeks 15-20", "Choose a focused, in-demand direction."),
    (4, "Launch", "Weeks 21-24", "Prepare a portfolio, CV, outreach system, and job search plan."),
]

CAREERS = [
    {
        "slug": "software-engineer",
        "name": "Software Engineer",
        "description": "Design and build the applications people use every day.",
        "icon": "code",
        "core_skills": ["Python", "Git", "APIs"],
        "lessons_by_module": {
            1: [
                ("Choose your developer environment", "Set up your editor, terminal, and workflow.", 30),
                ("Learn version control with Git", "Track changes and collaborate with confidence.", 45),
                ("Build a command-line project", "Apply the basics in a real, small tool.", 60),
            ],
            2: [
                ("Publish your work on GitHub", "Make your projects visible to the world.", 30),
                ("Build a REST API", "Design endpoints that serve real data.", 90),
                ("Connect an application to PostgreSQL", "Persist data properly in a real database.", 75),
            ],
            3: [
                ("Deploy a Flask application", "Ship something real to production.", 60),
            ],
            4: [],
        },
        "projects": [
            ("Personal Portfolio", "Starter", "4-6 hours", "A site that showcases who you are and what you've built.", ["HTML", "CSS", "JS"]),
            ("TaskFlow API", "Core", "8-12 hours", "A REST API for managing tasks, with full CRUD and auth.", ["Flask", "PostgreSQL"]),
            ("Open-source contribution", "Stretch", "3-5 hours", "Find and submit a real pull request to an open-source repo.", ["Git", "GitHub"]),
            ("Full-stack student productivity app", "Advanced", "15+ hours", "A complete app solving a real problem for students.", ["Flask", "JS", "PostgreSQL"]),
            ("Deploy a Flask and PostgreSQL app", "Advanced", "6-10 hours", "Take a project from localhost to a live URL.", ["Flask", "Render", "PostgreSQL"]),
        ],
    },
    {
        "slug": "data-analyst",
        "name": "Data Analyst",
        "description": "Turn raw data into decisions people can act on.",
        "icon": "bar-chart",
        "core_skills": ["SQL", "Excel", "Visualization"],
        "lessons_by_module": {
            1: [
                ("Set up your analytics toolkit", "SQL client, spreadsheet tools, and Python basics.", 30),
                ("Learn SQL fundamentals", "Query, filter, and join real datasets.", 60),
                ("Clean a messy dataset", "Handle missing values and inconsistent formats.", 45),
            ],
            2: [
                ("Build your first dashboard", "Visualize a dataset for a real audience.", 60),
                ("Write an analysis report", "Turn findings into a clear narrative.", 45),
            ],
            3: [],
            4: [],
        },
        "projects": [
            ("Sales Dashboard", "Starter", "4-6 hours", "An interactive dashboard tracking sales trends.", ["SQL", "Visualization"]),
            ("A/B Test Analysis", "Core", "6-10 hours", "Analyze a real experiment and report the result.", ["SQL", "Statistics"]),
        ],
    },
    {
        "slug": "product-designer",
        "name": "Product Designer",
        "description": "Shape products people love to use.",
        "icon": "figma",
        "core_skills": ["Figma", "User research", "Prototyping"],
        "lessons_by_module": {
            1: [
                ("Learn your design tool", "Get fluent in Figma's core workflow.", 45),
                ("Understand your user", "Conduct your first lightweight user interview.", 45),
            ],
            2: [
                ("Design a mobile app flow", "Wireframe and prototype an end-to-end flow.", 90),
            ],
            3: [],
            4: [],
        },
        "projects": [
            ("Mobile App Redesign", "Starter", "5-8 hours", "Redesign an app you use daily and explain your choices.", ["Figma", "UX"]),
        ],
    },
    {
        "slug": "cybersecurity-analyst",
        "name": "Cybersecurity Analyst",
        "description": "Protect systems and data from real-world threats.",
        "icon": "shield",
        "core_skills": ["Networking", "Linux", "Threat analysis"],
        "lessons_by_module": {
            1: [
                ("Set up a home lab", "Build a safe environment to practice in.", 45),
                ("Learn networking fundamentals", "Understand how data actually moves.", 60),
            ],
            2: [
                ("Run your first vulnerability scan", "Identify weaknesses in a test environment.", 60),
            ],
            3: [],
            4: [],
        },
        "projects": [
            ("Home Lab Security Audit", "Starter", "5-8 hours", "Audit and harden a small home network.", ["Linux", "Networking"]),
        ],
    },
    {
        "slug": "cloud-engineer",
        "name": "Cloud Engineer",
        "description": "Design and manage scalable cloud infrastructure.",
        "icon": "cloud",
        "core_skills": ["AWS", "Docker", "Kubernetes"],
        "lessons_by_module": {
            1: [
                ("Set up your cloud environment", "Create an AWS account and configure CLI tools.", 30),
                ("Learn Docker basics", "Containerize a simple application.", 60),
            ],
            2: [
                ("Deploy a web app to the cloud", "Use AWS services to host a live application.", 90),
            ],
            3: [],
            4: [],
        },
        "projects": [
            ("Containerized Web App", "Starter", "4-6 hours", "Deploy a Dockerized web application to AWS.", ["Docker", "AWS"]),
        ],
    },
    {
        "slug": "machine-learning-engineer",
        "name": "Machine Learning Engineer",
        "description": "Build models that learn from data and make predictions.",
        "icon": "brain",
        "core_skills": ["Python", "TensorFlow", "Data preprocessing"],
        "lessons_by_module": {
            1: [
                ("Set up your ML environment", "Install Python libraries and Jupyter Notebook.", 30),
                ("Learn data preprocessing", "Clean and prepare datasets for modeling.", 60),
            ],
            2: [
                ("Train your first model", "Implement a simple machine learning algorithm.", 90),
            ],
            3: [],
            4: [],
        },
        "projects": [
            ("Predictive Model", "Starter", "6-10 hours", "Build a model to predict outcomes based on historical data.", ["Python", "TensorFlow"]),
        ],
    },
    {
        "slug": "AI engineer",
        "name": "AI Engineer",
        "description": "Design and build intelligent systems using artificial intelligence techniques.",
        "icon": "robot",
        "core_skills": ["Python", "Machine Learning", "Deep Learning"],
        "lessons_by_module": {
            1: [
                ("Set up your AI environment", "Install Python libraries and development tools.", 30),
                ("Learn Python for AI", "Master the fundamentals of Python programming.", 60),
            ],
            2: [
                ("Understand neural networks", "Explore the basics of deep learning architectures.", 90),
            ],
            3: [],
            4: [],
        },
        "projects": [
            ("Chatbot Implementation", "Starter", "8-12 hours", "Build a simple conversational AI assistant.", ["Python", "Natural Language Processing"]),
        ],
    },
    {
        "slug": "blockchain-developer",
        "name": "Blockchain Developer", 
        "description": "Develop decentralized applications and smart contracts on blockchain platforms.",
        "icon": "blockchain",
        "core_skills": ["Solidity", "Ethereum", "Smart Contracts"],
        "lessons_by_module": {
            1: [
                ("Set up your blockchain environment", "Install development tools and frameworks.", 30),
                ("Learn Solidity basics", "Understand the syntax and structure of smart contracts.", 60),
            ],
            2: [
                ("Deploy a smart contract", "Create and deploy a simple contract on a test network.", 90),
            ],
            3: [],
            4: [],
        },
        "projects": [
            ("Decentralized Application", "Intermediate", "10-15 hours", "Build a simple decentralized application on a blockchain platform.", ["Solidity", "Ethereum"]),
        ],
    }
]


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        for career_data in CAREERS:
            if CareerPath.query.filter_by(slug=career_data["slug"]).first():
                print(f"Skipping {career_data['name']} — already seeded.")
                continue

            career = CareerPath(
                slug=career_data["slug"],
                name=career_data["name"],
                description=career_data["description"],
                icon=career_data["icon"],
                core_skills=career_data["core_skills"],
            )
            db.session.add(career)
            db.session.flush()  # get career.id before creating children

            for number, title, time_period, description in ROADMAP_MODULES:
                module = Module(
                    career_path_id=career.id,
                    number=number,
                    title=title,
                    time_period=time_period,
                    description=description,
                )
                db.session.add(module)
                db.session.flush()

                for lesson_number, (l_title, l_desc, l_minutes) in enumerate(
                    career_data["lessons_by_module"].get(number, []), start=1
                ):
                    db.session.add(Lesson(
                        module_id=module.id,
                        number=lesson_number,
                        title=l_title,
                        description=l_desc,
                        estimated_minutes=l_minutes,
                    ))

            for title, difficulty, est_time, description, skills in career_data["projects"]:
                db.session.add(Project(
                    career_path_id=career.id,
                    title=title,
                    difficulty=difficulty,
                    estimated_time=est_time,
                    description=description,
                    skills=skills,
                ))

            print(f"Seeded {career_data['name']}.")

        db.session.commit()
        print("Done.")


if __name__ == "__main__":
    seed()