import os
from datetime import datetime, date
from flask import Flask, session
from database import db
from config import Config

# Import all models to ensure they are registered with SQLAlchemy
from models import (
    User, SystemSetting, Department, Course, Batch, Student, 
    Staff, Attendance, ExamResult, Certificate, FeePayment, 
    DiscountApproval, Expense, SalaryPayment, InventoryItem, 
    InventoryTransaction, LibraryBook, LibraryLoan, MobileRepair, ActivityLog
)

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize Database
    db.init_app(app)
    
    # Register blueprints or routes
    from routes import bp
    app.register_blueprint(bp)
    
    # Register custom Jinja filters
    @app.template_filter('comma_format')
    def comma_format(value):
        try:
            return f"{float(value):,.2f}"
        except (ValueError, TypeError):
            return value
            
    # Context Processor to inject System Settings and user info to all templates
    @app.context_processor
    def inject_global_data():
        setting = SystemSetting.query.first()
        if not setting:
            setting = SystemSetting(
                institute_name="Hamkar Spinghar Technical & Vocational Training Center",
                currency="AFN",
                theme="light"
            )
        
        current_user_obj = None
        if 'user_id' in session:
            current_user_obj = User.query.get(session['user_id'])
            
        return {
            'system_settings': setting,
            'current_user_obj': current_user_obj,
            'today_date': date.today()
        }

    return app

app = create_app()

def seed_database():
    """Pre-populates the SQLite database with rich, professional setup data for all 11 departments."""
    with app.app_context():
        db.create_all()
        
        # 1. Seed System Settings
        if not SystemSetting.query.first():
            setting = SystemSetting(
                institute_name="Hamkar Spinghar Technical & Vocational Training Center",
                institute_logo="logo.png",
                address="Opposite Spinghar Hospital, Kabul, Afghanistan",
                phone="+93 789 456 123",
                email="info@hamkarspinghar.edu.af",
                website="www.hamkarspinghar.edu.af",
                session_year="2026",
                currency="AFN",
                theme="light"
            )
            db.session.add(setting)
            db.session.commit()
            print("System Settings seeded successfully!")

        # 2. Seed default users for all 4 Roles
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@hamkarspinghar.edu.af', role='Super Admin', full_name='Super Administrator', phone='+93 788 111 222', status='Active')
            admin.set_password('admin123')
            db.session.add(admin)
            
            accountant = User(username='accountant', email='finance@hamkarspinghar.edu.af', role='Accountant', full_name='Senior Accountant', phone='+93 788 333 444', status='Active')
            accountant.set_password('accountant123')
            db.session.add(accountant)
            
            receptionist = User(username='receptionist', email='reception@hamkarspinghar.edu.af', role='Receptionist / Admission Officer', full_name='Lead Admission Officer', phone='+93 788 555 666', status='Active')
            receptionist.set_password('receptionist123')
            db.session.add(receptionist)
            
            teacher = User(username='teacher', email='teacher@hamkarspinghar.edu.af', role='Teacher', full_name='Senior Instructor', phone='+93 788 777 888', status='Active')
            teacher.set_password('teacher123')
            db.session.add(teacher)
            db.session.commit()
            print("Default Users for all 4 roles seeded successfully!")

        # 3. Seed 11 Departments
        departments_list = [
            ("Electrical Department", "Domestic Wiring, Industrial Wiring, Panel Wiring, Motor Controls & Maintenance"),
            ("Solar Energy Department", "Solar PV Design, PV Installation, Battery Systems, Charge Controllers & Pumps"),
            ("Mobile Repairing Department", "Android/iPhone Repair, Micro Soldering, Hardware Repair & Software Flashing"),
            ("Computer Department", "Computer Basics, MS Office, Typing, Internet & File Management"),
            ("Computer Hardware Department", "PC Assembly, Laptop/Desktop repair, RAM Upgrades, SSD Installation & Diagnostics"),
            ("Networking Department", "Basic Networking, CCNA, Router/Switch Configuration, Wireless, LAN, WAN & IP Addressing"),
            ("Graphic Design Department", "Adobe Photoshop, Illustrator, CorelDRAW, Canva, Branding, Logo & Banner Design"),
            ("Web Development Department", "HTML, CSS, Bootstrap, JavaScript, Python Flask & Website Development"),
            ("Digital Marketing Department", "Facebook & Instagram Marketing, SEO, Google Ads, Content & Email Marketing"),
            ("Freelancing Department", "Fiverr, Upwork, Freelancer, Proposals, Clients Communication & Online Earning"),
            ("English Language Department", "Basic & Spoken English, Grammar, IELTS Preparation & Communication Skills")
        ]
        
        for dept_name, desc in departments_list:
            if not Department.query.filter_by(name=dept_name).first():
                dept = Department(name=dept_name, description=desc)
                db.session.add(dept)
        db.session.commit()
        print("11 Departments seeded successfully!")
        
        # 4. Seed rich staff details representing diverse instructors
        if not Staff.query.first():
            depts = {d.name: d.id for d in Department.query.all()}
            
            staff_data = [
                ("HSE-0001", "Engineer Ahmad Shah", "101-9988223-1", "+93 700 123 456", "ahmad.shah@hamkarspinghar.edu.af", "Electrical Department", "Teacher", "B.Sc. in Electrical Engineering", "5 Years wiring training", 25000.0),
                ("HSE-0002", "Professor Wali Mohammad", "101-7788445-2", "+93 700 654 321", "wali.m@hamkarspinghar.edu.af", "Solar Energy Department", "Teacher", "M.S. in Renewable Energy", "8 Years Solar Engineering", 30000.0),
                ("HSE-0003", "Kamaluddin Yousufi", "101-1122334-3", "+93 700 888 999", "kamal@hamkarspinghar.edu.af", "Computer Department", "Teacher", "BS in Computer Science", "3 Years office training", 18000.0),
                ("HSE-0004", "Ustad Habibullah", "101-4455667-4", "+93 777 111 222", "habib@hamkarspinghar.edu.af", "Mobile Repairing Department", "Teacher", "Master Micro-Soldering Specialist", "10 Years hardware repairs", 22000.0),
                ("HSE-0005", "Najiullah Noori", "101-8899001-5", "+93 799 444 555", "naji@hamkarspinghar.edu.af", "Web Development Department", "Teacher", "Senior Full-Stack Developer", "6 Years Web Dev training", 28000.0),
                ("HSE-0006", "Samiullah Safi", "101-3344552-6", "+93 708 777 666", "sami@hamkarspinghar.edu.af", "English Language Department", "Teacher", "MA in English Literature", "4 Years TOEFL/IELTS trainer", 20000.0)
            ]
            
            for code, name, cnic, phone, email, dept_name, desig, qual, exp, sal in staff_data:
                s = Staff(
                    employee_id_str=code,
                    full_name=name,
                    cnic=cnic,
                    phone=phone,
                    email=email,
                    address="Kabul, Afghanistan",
                    qualification=qual,
                    experience=exp,
                    joining_date=date(2025, 1, 15),
                    salary=sal,
                    department_id=depts.get(dept_name),
                    designation=desig,
                    status="Active"
                )
                db.session.add(s)
            
            db.session.commit()
            print("Instructors/Staff seeded successfully!")

        # 5. Seed diverse courses for major departments
        if not Course.query.first():
            depts = {d.name: d.id for d in Department.query.all()}
            teachers = {s.employee_id_str: s.id for s in Staff.query.all()}
            
            courses_data = [
                ("ELEC-101", "Domestic & Industrial Wiring", "Electrical Department", "HSE-0001", 3, 60, 120, 6000.0, 1000.0, 1500.0, 500.0, 200.0, 300.0, "Electrical safety, Domestic panel wiring, Three-phase motors", "Practical Electrical Guide", "Electrical Lab 1"),
                ("SOL-201", "Solar PV Installation & Design", "Solar Energy Department", "HSE-0002", 3, 50, 100, 8000.0, 1500.0, 2000.0, 800.0, 300.0, 400.0, "Off-grid configurations, Inverter setup, battery calculations", "Solar Energy Masterclass", "Solar PV Lab"),
                ("MOB-301", "Smartphone Hardware & Software Repair", "Mobile Repairing Department", "HSE-0004", 3, 40, 140, 5000.0, 500.0, 1500.0, 600.0, 200.0, 250.0, "IC reballing, SMD micro-soldering, Android/iPhone flashing", "Mobile Diagnostics Manual", "SMD Micro Repair Lab"),
                ("COMP-101", "CIT & Office Automation", "Computer Department", "HSE-0003", 3, 40, 80, 3000.0, 500.0, 700.0, 200.0, 100.0, 150.0, "MS Word, Excel, PowerPoint, Windows, scanning, printing", "MS Office Simplified", "Computer Lab A"),
                ("WEB-501", "Professional Web Development (Flask & JS)", "Web Development Department", "HSE-0005", 4, 80, 160, 10000.0, 2000.0, 2000.0, 1000.0, 400.0, 500.0, "HTML, CSS, Bootstrap, JS, Python, SQLite database, Flask app deployment", "Modern Full-Stack Development", "Coding Lab B"),
                ("ENG-601", "English Spoken & IELTS Prep", "English Language Department", "HSE-0006", 3, 120, 0, 4000.0, 500.0, 1000.0, 100.0, 200.0, 200.0, "English Grammar, Spoken fluency, IELTS listening/reading techniques", "IELTS Cambridge Guide", "Audio Visual Lab")
            ]
            
            for code, name, dept_name, tech_code, dur, th, pr, fee, adm, mon, lab, exam, cert, outline, books, lab_loc in courses_data:
                c = Course(
                    code=code,
                    name=name,
                    department_id=depts.get(dept_name),
                    duration_months=dur,
                    theory_hours=th,
                    practical_hours=pr,
                    instructor_id=teachers.get(tech_code),
                    course_fee=fee,
                    admission_fee=adm,
                    monthly_fee=mon,
                    lab_fee=lab,
                    exam_fee=exam,
                    certificate_fee=cert,
                    max_discount=20.0,
                    course_outline=outline,
                    books=books,
                    practical_lab=lab_loc,
                    status="Active"
                )
                db.session.add(c)
                
            db.session.commit()
            print("Diverse Courses seeded successfully!")

        # 6. Seed active training sessions (batches) for seeded courses
        if not Batch.query.first():
            courses = {c.code: c.id for c in Course.query.all()}
            teachers = {s.employee_id_str: s.id for s in Staff.query.all()}
            
            batches_data = [
                ("B-ELEC-01", "Electrical Wiring Morning Shift", "Morning Shift", "HSE-0001", "ELEC-101", "Wiring Lab A", 25),
                ("B-SOLAR-01", "Solar Energy Evening Shift", "Evening Shift", "HSE-0002", "SOL-201", "Renewable Solar Lab", 20),
                ("B-MOB-01", "Mobile Repairing Afternoon Shift", "Evening Shift", "HSE-0004", "MOB-301", "SMD Repair Cabin", 15),
                ("B-COMP-01", "CIT Office Morning Session", "Morning Shift", "HSE-0003", "COMP-101", "Computer Lab A", 30),
                ("B-WEB-01", "Full Stack Web Coding Weekend", "Weekend Shift", "HSE-0005", "WEB-501", "Coding Lab B", 20),
                ("B-ENG-01", "IELTS Preparation Morning", "Morning Shift", "HSE-0006", "ENG-601", "Seminar Room 1", 25)
            ]
            
            for code, name, shift, tech_code, course_code, room, cap in batches_data:
                b = Batch(
                    code=code,
                    name=name,
                    shift=shift,
                    teacher_id=teachers.get(tech_code),
                    course_id=courses.get(course_code),
                    room=room,
                    max_students=cap,
                    current_students=0,
                    start_date=date(2026, 8, 1),
                    end_date=date(2026, 11, 1),
                    status="Active"
                )
                db.session.add(b)
                
            db.session.commit()
            print("Diverse Batches seeded successfully!")

if __name__ == '__main__':
    from routes import bp
    
    seed_database()
    
    print("\n=======================================================")
    print(" Hamkar Spinghar Technical & Vocational Training Center")
    print("                Institute Management ERP")
    print("=======================================================")
    print("Running in fully offline production mode...")
    print("To access the panel, open your browser and navigate to:")
    print("--> http://127.0.0.1:5000")
    print("=======================================================\n")
    
    app.run(host='127.0.0.1', port=5000, debug=True)
