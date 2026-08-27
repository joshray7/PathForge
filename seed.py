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
                ("Choose your developer environment", "Set up your editor, terminal, and workflow.", 30, [{'title': 'VS Code Documentation', 'url': 'https://code.visualstudio.com/docs', 'type': 'doc'}]),
                ("Learn version control with Git", "Track changes and collaborate with confidence.", 45, [{'title': 'Git Handbook', 'url': 'https://git-scm.com/book/en/v2', 'type': 'doc'}]),
                ("Build a command-line project", "Apply the basics in a real, small tool.", 60, [{'title': 'Python argparse tutorial', 'url': 'https://docs.python.org/3/howto/argparse.html', 'type': 'doc'}]),
            ],
            2: [
                ("Publish your work on GitHub", "Make your projects visible to the world.", 30, [{'title': 'GitHub Docs: Getting started', 'url': 'https://docs.github.com/en/get-started', 'type': 'doc'}]),
                ("Build a REST API", "Design endpoints that serve real data.", 90, [{'title': 'Flask Quickstart', 'url': 'https://flask.palletsprojects.com/en/stable/quickstart/', 'type': 'doc'}]),
                ("Connect an application to PostgreSQL", "Persist data properly in a real database.", 75, [{'title': 'Flask-SQLAlchemy Documentation', 'url': 'https://flask-sqlalchemy.palletsprojects.com/', 'type': 'doc'}]),
            ],
            3: [
                ("Deploy a Flask application", "Ship something real to production.", 60, [{'title': 'Render: Deploy a Flask app', 'url': 'https://render.com/docs/deploy-flask', 'type': 'doc'}]),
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
                ("Set up your analytics toolkit", "SQL client, spreadsheet tools, and Python basics.", 30, [{'title': 'Python Official Tutorial', 'url': 'https://docs.python.org/3/tutorial/', 'type': 'doc'}]),
                ("Learn SQL fundamentals", "Query, filter, and join real datasets.", 60, [{'title': 'SQL Tutorial — W3Schools', 'url': 'https://www.w3schools.com/sql/', 'type': 'doc'}]),
                ("Clean a messy dataset", "Handle missing values and inconsistent formats.", 45, [{'title': 'Pandas: Working with missing data', 'url': 'https://pandas.pydata.org/docs/user_guide/missing_data.html', 'type': 'doc'}]),
            ],
            2: [
                ("Build your first dashboard", "Visualize a dataset for a real audience.", 60, [{'title': 'Plotly Dash Documentation', 'url': 'https://dash.plotly.com/', 'type': 'doc'}]),
                ("Write an analysis report", "Turn findings into a clear narrative.", 45, [{'title': 'Storytelling With Data', 'url': 'https://www.storytellingwithdata.com/', 'type': 'article'}]),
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
                ("Learn your design tool", "Get fluent in Figma's core workflow.", 45, [{'title': 'Figma Learn', 'url': 'https://help.figma.com/hc/en-us', 'type': 'doc'}]),
                ("Understand your user", "Conduct your first lightweight user interview.", 45, [{'title': 'NN/g: How to Conduct User Interviews', 'url': 'https://www.nngroup.com/articles/user-interviews/', 'type': 'article'}]),
            ],
            2: [
                ("Design a mobile app flow", "Wireframe and prototype an end-to-end flow.", 90, [{'title': 'Figma: Guide to Prototyping', 'url': 'https://help.figma.com/hc/en-us/articles/360040314193', 'type': 'doc'}]),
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
                ("Set up a home lab", "Build a safe environment to practice in.", 45, [{'title': 'TryHackMe', 'url': 'https://tryhackme.com/', 'type': 'article'}]),
                ("Learn networking fundamentals", "Understand how data actually moves.", 60, [{'title': 'Cisco: Networking Basics', 'url': 'https://www.cisco.com/c/en/us/solutions/small-business/resource-center/networking/networking-basics.html', 'type': 'doc'}]),
            ],
            2: [
                ("Run your first vulnerability scan", "Identify weaknesses in a test environment.", 60, [{'title': 'Nmap Reference Guide', 'url': 'https://nmap.org/book/man.html', 'type': 'doc'}]),
            ],
            3: [],
            4: [],
        },
        "projects": [
            ("Home Lab Security Audit", "Starter", "5-8 hours", "Audit and harden a small home network.", ["Linux", "Networking"]),
        ],
    },
]

# Search-only careers: findable by name, but not selectable yet — no modules/lessons/projects.
# Keeps the landing page + roadmap tiles at a clean 4, while search still has real depth.
COMING_SOON_CAREERS = [
    ("ux-researcher", "UX Researcher", "Uncover what users actually need through research."),
    ("devops-engineer", "DevOps Engineer", "Automate and scale how software gets deployed."),
    ("mobile-app-developer", "Mobile App Developer", "Build apps people carry in their pocket."),
    ("machine-learning-engineer", "Machine Learning Engineer", "Build systems that learn from data."),
    ("cloud-engineer", "Cloud Engineer", "Design and run infrastructure in the cloud."),
    ("game-developer", "Game Developer", "Build interactive worlds and gameplay systems."),
    ("technical-writer", "Technical Writer", "Turn complex systems into clear documentation."),
    ("qa-engineer", "QA Engineer", "Catch what breaks before users ever see it."),
    ("backend-developer", "Backend Developer", "Build the systems that power an application."),
    ("frontend-developer", "Frontend Developer", "Build the interfaces users interact with directly."),
    ("full-stack-developer", "Full-Stack Developer", "Build both the interface and what powers it."),
    ("database-administrator", "Database Administrator", "Keep an organisation's data fast and reliable."),
    ("network-engineer", "Network Engineer", "Design and maintain how systems connect."),
    ("it-support-specialist", "IT Support Specialist", "Keep people and their tech running smoothly."),
    ("blockchain-developer", "Blockchain Developer", "Build decentralised applications and protocols."),
    ("ar-vr-developer", "AR/VR Developer", "Build immersive, spatial experiences."),
    ("growth-marketer", "Growth Marketer", "Find and scale what actually grows a product."),
    ("content-strategist", "Content Strategist", "Plan content that moves people to act."),
    ("business-analyst", "Business Analyst", "Turn business problems into clear requirements."),
    ("financial-analyst", "Financial Analyst", "Turn numbers into decisions worth making."),
    ("hr-specialist", "HR Specialist", "Help people thrive inside an organisation."),
    ("operations-manager", "Operations Manager", "Keep the day-to-day machinery running well."),
    ("sales-engineer", "Sales Engineer", "Bridge the gap between product and customer."),
    ("customer-success-manager", "Customer Success Manager", "Help customers get real value, long-term."),
    ("video-editor", "Video Editor", "Shape raw footage into something worth watching."),
    ("graphic-designer", "Graphic Designer", "Turn ideas into visuals that communicate clearly."),
]


def seed():
    app = create_app()
    with app.app_context():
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

                for lesson_number, (l_title, l_desc, l_minutes, l_resources) in enumerate(
                    career_data["lessons_by_module"].get(number, []), start=1
                ):
                    db.session.add(Lesson(
                        module_id=module.id,
                        number=lesson_number,
                        title=l_title,
                        description=l_desc,
                        estimated_minutes=l_minutes,
                        resources=l_resources,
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

        for slug, name, description in COMING_SOON_CAREERS:
            if CareerPath.query.filter_by(slug=slug).first():
                continue
            db.session.add(CareerPath(
                slug=slug, name=name, description=description,
                icon="soon", core_skills=[], is_available=False,
            ))
        print(f"Seeded {len(COMING_SOON_CAREERS)} coming-soon careers (search-only).")

        db.session.commit()
        print("Done.")


if __name__ == "__main__":
    seed()