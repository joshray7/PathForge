from extensions import db


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    career_path_id = db.Column(db.Integer, db.ForeignKey("career_paths.id"), nullable=False)

    title = db.Column(db.String(160), nullable=False)
    difficulty = db.Column(db.String(30), nullable=False)   # Starter / Core / Stretch / Advanced
    estimated_time = db.Column(db.String(30), nullable=False)  # "4-6 hours"
    description = db.Column(db.String(400), nullable=False)
    skills = db.Column(db.JSON, default=list)                # ["Flask", "PostgreSQL"]
    icon = db.Column(db.String(60), default="folder")

    progress_records = db.relationship("UserProjectProgress", backref="project", lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Project {self.title}>"