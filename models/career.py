from extensions import db


class CareerPath(db.Model):
    __tablename__ = "career_paths"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(60), unique=True, nullable=False)  # e.g. "software-engineer"
    name = db.Column(db.String(120), nullable=False)              # e.g. "Software Engineer"
    description = db.Column(db.String(280), nullable=False)       # one-sentence card description
    icon = db.Column(db.String(60), default="code")               # icon key used by the frontend
    core_skills = db.Column(db.JSON, default=list)                # ["Python", "Git", "APIs"]
    is_available = db.Column(db.Boolean, default=True, nullable=False)  # False = searchable but not selectable yet

    modules = db.relationship("Module", backref="career_path", lazy=True, cascade="all, delete-orphan", order_by="Module.number")
    projects = db.relationship("Project", backref="career_path", lazy=True, cascade="all, delete-orphan")
    roadmaps = db.relationship("Roadmap", backref="career_path", lazy=True)

    def __repr__(self):
        return f"<CareerPath {self.slug}>"


class Module(db.Model):
    __tablename__ = "modules"

    id = db.Column(db.Integer, primary_key=True)
    career_path_id = db.Column(db.Integer, db.ForeignKey("career_paths.id"), nullable=False)

    number = db.Column(db.Integer, nullable=False)          # 1-4, matches Foundations/Build in public/Specialise/Launch
    title = db.Column(db.String(120), nullable=False)
    time_period = db.Column(db.String(60), nullable=False)  # "Weeks 1-6"
    description = db.Column(db.String(280), nullable=False)

    lessons = db.relationship("Lesson", backref="module", lazy=True, cascade="all, delete-orphan", order_by="Lesson.number")

    def __repr__(self):
        return f"<Module {self.number}: {self.title}>"


class Lesson(db.Model):
    __tablename__ = "lessons"

    id = db.Column(db.Integer, primary_key=True)
    module_id = db.Column(db.Integer, db.ForeignKey("modules.id"), nullable=False)

    number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(280), nullable=False)
    estimated_minutes = db.Column(db.Integer, default=30)
    resources = db.Column(db.JSON, default=list)  # [{"title": ..., "url": ..., "type": "doc"|"video"|"article"}]

    progress_records = db.relationship("UserLessonProgress", backref="lesson", lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Lesson {self.title}>"