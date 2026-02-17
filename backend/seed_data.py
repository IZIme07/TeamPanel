#!/usr/bin/env python3
"""
TeamPanel Test Data Seeder
Creates test users, projects, compensations, reports, and tasks.
"""
import sys
import os
from datetime import datetime, date, timedelta
from decimal import Decimal

# Add app to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import Session
from app.db.session import engine, SessionLocal
from app.db.base import Base
from app.models.user import User, Role, user_role
from app.models.project import Project, ProjectMember
from app.models.compensation import Compensation, CompensationApproval, CompensationStatus, ApprovalStatus, CompensationCategory
from app.models.report import WeeklyReport, WeeklyReportLine, WeeklyReportEntry, ReportStatus
from app.models.task import Task, TaskStatus, TaskPriority, TimeLog
from app.models.salary import Salary
from app.core.security import get_password_hash

# Test data configuration
TEST_USERS = [
    # SuperAdmin
    {
        "email": "admin@teampanel.local",
        "password": "admin123",
        "name": "Super Admin",
        "role": "SuperAdmin",
        "team_id": 1
    },
    # Admin (Approver)
    {
        "email": "admin1@teampanel.local",
        "password": "admin123",
        "name": "Admin One",
        "role": "Admin",
        "team_id": 1
    },
    {
        "email": "admin2@teampanel.local",
        "password": "admin123",
        "name": "Admin Two",
        "role": "Admin",
        "team_id": 1
    },
    {
        "email": "admin3@teampanel.local",
        "password": "admin123",
        "name": "Admin Three",
        "role": "Admin",
        "team_id": 1
    },
    # Finance
    {
        "email": "finance@teampanel.local",
        "password": "finance123",
        "name": "Finance Manager",
        "role": "Finance",
        "team_id": 1
    },
    # PM
    {
        "email": "pm@teampanel.local",
        "password": "pm123",
        "name": "Project Manager",
        "role": "PM",
        "team_id": 1
    },
    # Employees
    {
        "email": "employee1@teampanel.local",
        "password": "emp123",
        "name": "John Developer",
        "role": "Employee",
        "team_id": 1,
        "salary": 5000
    },
    {
        "email": "employee2@teampanel.local",
        "password": "emp123",
        "name": "Jane Designer",
        "role": "Employee",
        "team_id": 1,
        "salary": 4500
    },
    {
        "email": "employee3@teampanel.local",
        "password": "emp123",
        "name": "Bob Tester",
        "role": "Employee",
        "team_id": 1,
        "salary": 4000
    },
    {
        "email": "employee4@teampanel.local",
        "password": "emp123",
        "name": "Alice Analyst",
        "role": "Employee",
        "team_id": 1,
        "salary": 5500
    },
]

TEST_PROJECTS = [
    {"name": "Website Redesign", "code": "WEB-001", "currency": "USD"},
    {"name": "Mobile App", "code": "MOB-001", "currency": "USD"},
    {"name": "API Development", "code": "API-001", "currency": "USD"},
    {"name": "Data Migration", "code": "DATA-001", "currency": "USD"},
]


def get_or_create_role(db: Session, role_name: str) -> Role:
    """Get or create a role by name."""
    from app.models.user import RoleName
    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        role = Role(name=role_name)
        db.add(role)
        db.commit()
        db.refresh(role)
    return role


def create_users(db: Session) -> dict:
    """Create test users and return them by role."""
    users_by_role = {}
    
    for user_data in TEST_USERS:
        role_name = user_data.pop("role")
        salary = user_data.pop("salary", None)
        
        # Check if user exists
        user = db.query(User).filter(User.email == user_data["email"]).first()
        if user:
            # Update existing user
            user.name = user_data["name"]
            user.hashed_password = get_password_hash(user_data["password"][:72])
        else:
            user = User(
                email=user_data["email"],
                name=user_data["name"],
                hashed_password=get_password_hash(user_data["password"][:72]),
                team_id=user_data["team_id"],
                is_active=True
            )
            db.add(user)
        
        db.commit()
        db.refresh(user)
        
        # Assign role
        role = get_or_create_role(db, role_name)
        existing_role = db.query(user_role).filter(
            user_role.c.user_id == user.id,
            user_role.c.role_id == role.id
        ).first()
        if not existing_role:
            db.execute(user_role.insert().values(user_id=user.id, role_id=role.id))
            db.commit()
        
        # Create salary for employees
        if salary and role_name in ["Employee", "Finance", "PM"]:
            try:
                existing_salary = db.query(Salary).filter(Salary.user_id == user.id).first()
                if not existing_salary:
                    salary_obj = Salary(
                        user_id=user.id,
                        salary_month=datetime.now(),
                        currency="USD",
                        amount=salary,
                        effective_from=datetime.now() - timedelta(days=30),
                        effective_to=None
                    )
                    db.add(salary_obj)
                    db.commit()
            except Exception as e:
                print(f"⚠ Could not create salary for {user.email}: {e}")
                db.rollback()
        
        if role_name not in users_by_role:
            users_by_role[role_name] = []
        users_by_role[role_name].append(user)
        
        print(f"✓ Created user: {user.email} ({role_name})")
    
    return users_by_role


def create_projects(db: Session, users: dict) -> list:
    """Create test projects."""
    projects = []
    all_employees = users.get("Employee", []) + users.get("PM", [])
    
    for proj_data in TEST_PROJECTS:
        project = db.query(Project).filter(Project.code == proj_data["code"]).first()
        if not project:
            project = Project(
                name=proj_data["name"],
                code=proj_data["code"],
                currency=proj_data["currency"],
                is_active=True
            )
            db.add(project)
            db.commit()
            db.refresh(project)
        
        # Add all employees as project members
        for emp in all_employees:
            existing = db.query(ProjectMember).filter(
                ProjectMember.project_id == project.id,
                ProjectMember.user_id == emp.id
            ).first()
            if not existing:
                member = ProjectMember(
                    project_id=project.id,
                    user_id=emp.id,
                    role_in_project="member"
                )
                db.add(member)
        
        projects.append(project)
        print(f"✓ Created project: {project.name} ({project.code})")
    
    db.commit()
    return projects


def create_compensations(db: Session, users: dict, projects: list) -> list:
    """Create test compensations with various statuses."""
    compensations = []
    employees = users.get("Employee", [])
    admins = users.get("Admin", [])
    
    compensation_data = [
        # Pending compensation (submitted, waiting for approval)
        {
            "user": employees[0] if employees else None,
            "project": projects[0] if projects else None,
            "amount": 150.00,
            "category": CompensationCategory.TRANSPORT,
            "expense_date": date.today() - timedelta(days=5),
            "description": "Taxi to client meeting",
            "status": CompensationStatus.PENDING,
            "approvals": []
        },
        # Approved 1/3
        {
            "user": employees[1] if len(employees) > 1 else employees[0] if employees else None,
            "project": projects[1] if len(projects) > 1 else projects[0] if projects else None,
            "amount": 299.99,
            "category": CompensationCategory.EQUIPMENT,
            "expense_date": date.today() - timedelta(days=10),
            "description": "New keyboard for development",
            "status": CompensationStatus.APPROVED_STEP1,
            "approvals": [(1, admins[0].id if admins else None, ApprovalStatus.APPROVED, "Looks good")]
        },
        # Approved 2/3
        {
            "user": employees[2] if len(employees) > 2 else employees[0] if employees else None,
            "project": projects[2] if len(projects) > 2 else projects[0] if projects else None,
            "amount": 89.50,
            "category": CompensationCategory.MEALS,
            "expense_date": date.today() - timedelta(days=7),
            "description": "Client dinner meeting",
            "status": CompensationStatus.APPROVED_STEP2,
            "approvals": [
                (1, admins[0].id if admins else None, ApprovalStatus.APPROVED, "Approved"),
                (2, admins[1].id if len(admins) > 1 else None, ApprovalStatus.APPROVED, "Confirmed")
            ]
        },
        # Approved (3/3)
        {
            "user": employees[3] if len(employees) > 3 else employees[0] if employees else None,
            "project": projects[3] if len(projects) > 3 else projects[0] if projects else None,
            "amount": 499.00,
            "category": CompensationCategory.SOFTWARE,
            "expense_date": date.today() - timedelta(days=14),
            "description": "IDE license renewal",
            "status": CompensationStatus.APPROVED,
            "approvals": [
                (1, admins[0].id if admins else None, ApprovalStatus.APPROVED, "OK"),
                (2, admins[1].id if len(admins) > 1 else None, ApprovalStatus.APPROVED, "OK"),
                (3, admins[2].id if len(admins) > 2 else None, ApprovalStatus.APPROVED, "Final approval")
            ]
        },
        # Rejected
        {
            "user": employees[0] if employees else None,
            "project": projects[0] if projects else None,
            "amount": 1500.00,
            "category": CompensationCategory.OTHER,
            "expense_date": date.today() - timedelta(days=3),
            "description": "Personal expense (test rejection)",
            "status": CompensationStatus.REJECTED,
            "approvals": [(1, admins[0].id if admins else None, ApprovalStatus.REJECTED, "Not a business expense")]
        },
    ]
    
    for comp_data in compensation_data:
        if not comp_data["user"] or not comp_data["project"]:
            continue
            
        compensation = Compensation(
            user_id=comp_data["user"].id,
            project_id=comp_data["project"].id,
            category_id=comp_data["category"].value,
            amount=Decimal(str(comp_data["amount"])),
            currency="USD",
            expense_date=comp_data["expense_date"],
            description=comp_data["description"],
            status=comp_data["status"]
        )
        db.add(compensation)
        db.commit()
        db.refresh(compensation)
        
        # Create approvals
        for step, approver_id, status, comment in comp_data.get("approvals", []):
            if approver_id:
                approval = CompensationApproval(
                    compensation_id=compensation.id,
                    step_number=step,
                    approver_user_id=approver_id,
                    status=status,
                    comment=comment,
                    acted_at=datetime.utcnow() - timedelta(days=comp_data["expense_date"].day)
                )
                db.add(approval)
        
        db.commit()
        compensations.append(compensation)
        print(f"✓ Created compensation: ${compensation.amount} - {compensation.status}")
    
    return compensations


def create_weekly_reports(db: Session, users: dict, projects: list) -> list:
    """Create test weekly reports."""
    reports = []
    employees = users.get("Employee", [])
    
    # Get current week start (Monday)
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    
    for i, emp in enumerate(employees[:3]):  # Create reports for first 3 employees
        report = WeeklyReport(
            user_id=emp.id,
            week_start_date=week_start,
            status=ReportStatus.SUBMITTED if i < 2 else ReportStatus.DRAFT,
            submitted_at=datetime.now() if i < 2 else None
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        
        # Add lines for projects
        for proj in projects[:2]:  # 2 projects per report
            line = WeeklyReportLine(
                report_id=report.id,
                project_id=proj.id
            )
            db.add(line)
            db.commit()
            db.refresh(line)
            
            # Add daily entries
            for day_offset in range(7):
                entry_date = week_start + timedelta(days=day_offset)
                # Skip weekends for some variation
                hours = 0 if day_offset >= 5 else (8 if day_offset < 5 else 4)
                
                entry = WeeklyReportEntry(
                    line_id=line.id,
                    date=entry_date,
                    hours=hours
                )
                db.add(entry)
        
        db.commit()
        reports.append(report)
        print(f"✓ Created weekly report: {emp.name} - Week {week_start}")
    
    return reports


def create_tasks(db: Session, users: dict, projects: list) -> list:
    """Create test tasks."""
    tasks = []
    employees = users.get("Employee", [])
    pm = users.get("PM", [None])[0]
    
    task_data = [
        {"title": "Setup project structure", "project_idx": 0, "status": TaskStatus.done, "priority": TaskPriority.high, "assignee_idx": 0, "estimate": 16},
        {"title": "Design database schema", "project_idx": 0, "status": TaskStatus.done, "priority": TaskPriority.high, "assignee_idx": 1, "estimate": 8},
        {"title": "Implement authentication", "project_idx": 1, "status": TaskStatus.in_progress, "priority": TaskPriority.high, "assignee_idx": 0, "estimate": 24},
        {"title": "Create API endpoints", "project_idx": 1, "status": TaskStatus.in_progress, "priority": TaskPriority.medium, "assignee_idx": 2, "estimate": 40},
        {"title": "Write unit tests", "project_idx": 1, "status": TaskStatus.todo, "priority": TaskPriority.medium, "assignee_idx": 3, "estimate": 20},
        {"title": "Setup CI/CD pipeline", "project_idx": 2, "status": TaskStatus.in_review, "priority": TaskPriority.high, "assignee_idx": 0, "estimate": 12},
        {"title": "Documentation", "project_idx": 2, "status": TaskStatus.todo, "priority": TaskPriority.low, "assignee_idx": 1, "estimate": 8},
        {"title": "Performance optimization", "project_idx": 3, "status": TaskStatus.backlog, "priority": TaskPriority.medium, "assignee_idx": 2, "estimate": 16},
        {"title": "Security audit", "project_idx": 3, "status": TaskStatus.blocked, "priority": TaskPriority.critical, "assignee_idx": 3, "estimate": 24},
    ]
    
    for td in task_data:
        if td["assignee_idx"] >= len(employees):
            continue
            
        task = Task(
            project_id=projects[td["project_idx"]].id,
            title=td["title"],
            description=f"Test task: {td['title']}",
            status=td["status"],
            priority=td["priority"],
            estimate_hours=td["estimate"],
            assignee_id=employees[td["assignee_idx"]].id,
            due_date=date.today() + timedelta(days=7 * (td["assignee_idx"] + 1))
        )
        db.add(task)
        tasks.append(task)
    
    db.commit()
    
    # Create time logs for tasks
    for i, task in enumerate(tasks[:5]):
        for day_offset in range(min(5, i + 2)):
            timelog = TimeLog(
                user_id=task.assignee_id,
                task_id=task.id,
                project_id=task.project_id,
                date=date.today() - timedelta(days=day_offset),
                hours=2.0 + (day_offset % 3),
                comment=f"Working on {task.title}"
            )
            db.add(timelog)
    
    db.commit()
    print(f"✓ Created {len(tasks)} tasks with time logs")
    return tasks


def seed_database():
    """Main seeding function."""
    print("=" * 50)
    print("TeamPanel Database Seeder")
    print("=" * 50)
    
    # Create tables (ignore existing)
    try:
        Base.metadata.create_all(bind=engine)
        print("\n✓ Database tables created")
    except Exception as e:
        print(f"\n⚠ Database tables may already exist: {e}")
    
    # Create session
    db = SessionLocal()
    
    try:
        print("\n--- Creating Users ---")
        users = create_users(db)
        
        print("\n--- Creating Projects ---")
        projects = create_projects(db, users)
        
        print("\n--- Creating Compensations ---")
        try:
            compensations = create_compensations(db, users, projects)
        except Exception as e:
            print(f"\n⚠ Could not create compensations: {e}")
            db.rollback()
            compensations = []

        print("\n--- Creating Weekly Reports ---")
        try:
            reports = create_weekly_reports(db, users, projects)
        except Exception as e:
            print(f"\n⚠ Could not create reports: {e}")
            db.rollback()
            reports = []

        print("\n--- Creating Tasks ---")
        try:
            tasks = create_tasks(db, users, projects)
        except Exception as e:
            print(f"\n⚠ Could not create tasks: {e}")
            db.rollback()
            tasks = []

        print("\n" + "=" * 50)
        print("✓ Database seeding completed (with some warnings)")
        print("=" * 50)

    except Exception as e:
        db.rollback()
        print(f"\n✗ Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
