import os
import io
import shutil
from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file, current_app
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

from database import db
from models import (
    User, SystemSetting, Department, Course, Batch, Student, 
    Staff, Attendance, ExamResult, Certificate, FeePayment, 
    DiscountApproval, Expense, SalaryPayment, InventoryItem, 
    InventoryTransaction, LibraryBook, LibraryLoan, MobileRepair, ActivityLog
)
import pdf_generator

bp = Blueprint('main', __name__)

# ----------------------------------------------------
# AUTHENTICATION DECORATORS & HELPERS
# ----------------------------------------------------
def login_required(f):
    from functools import wraps
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

def roles_required(*roles):
    from functools import wraps
    def decorator(f):
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in first.', 'danger')
                return redirect(url_for('main.login'))
            user = User.query.get(session['user_id'])
            if not user or user.role not in roles:
                flash('Access Denied: You do not have permissions for this module.', 'danger')
                return redirect(url_for('main.dashboard'))
            return f(*args, **kwargs)
        decorated_function.__name__ = f.__name__
        return decorated_function
    return decorator

def log_activity(action, details):
    """Logs user activities for auditing."""
    try:
        user_id = session.get('user_id')
        username = session.get('username', 'System')
        ip_addr = request.remote_addr
        log = ActivityLog(
            user_id=user_id,
            username=username,
            ip_address=ip_addr,
            action=action,
            details=details
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        print(f"Error writing audit log: {e}")

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def handle_upload(file_input, folder):
    """Saves file with unique name and returns filename."""
    if not file_input or file_input.filename == '':
        return None
    if allowed_file(file_input.filename):
        filename = secure_filename(file_input.filename)
        # Create unique filename
        filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], folder)
        if not os.path.exists(upload_path):
            os.makedirs(upload_path)
        file_input.save(os.path.join(upload_path, filename))
        return filename
    return None

# ----------------------------------------------------
# AUTHENTICATION ROUTES
# ----------------------------------------------------
@bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('main.dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember')
        
        user = User.query.filter_by(username=username, status='Active').first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session['full_name'] = user.full_name
            
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            log_activity("User Login", f"Successful login from IP {request.remote_addr}")
            flash(f"Welcome back, {user.full_name}!", "success")
            return redirect(url_for('main.dashboard'))
        else:
            flash("Invalid username or password, or account is suspended.", "danger")
            
    return render_template('auth/login.html')

@bp.route('/logout')
def logout():
    log_activity("User Logout", f"User logged out manually.")
    session.clear()
    flash("You have successfully logged out.", "success")
    return redirect(url_for('main.login'))

@bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username')
        security_key = request.form.get('security_key')
        new_password = request.form.get('new_password')
        
        # In a fully offline setup, we can use a master key ('hamkar2026') for local password resets!
        if security_key == 'hamkar2026':
            user = User.query.filter_by(username=username).first()
            if user:
                user.set_password(new_password)
                db.session.commit()
                log_activity("Password Reset", f"Password reset for user: {username} using master key")
                flash("Password changed successfully! Please login with your new password.", "success")
                return redirect(url_for('main.login'))
            else:
                flash("Username not found.", "danger")
        else:
            flash("Invalid master security key. Please contact Super Admin.", "danger")
            
    return render_template('auth/forgot_password.html')

@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = User.query.get(session['user_id'])
    if request.method == 'POST':
        user.full_name = request.form.get('full_name')
        user.email = request.form.get('email')
        user.phone = request.form.get('phone')
        
        # Handle password change
        new_pass = request.form.get('new_password')
        if new_pass:
            user.set_password(new_pass)
            flash("Password changed successfully!", "success")
            
        # Handle profile picture
        pic = request.files.get('profile_pic')
        if pic:
            fname = handle_upload(pic, 'users')
            if fname:
                user.profile_pic = fname
                
        db.session.commit()
        session['full_name'] = user.full_name
        log_activity("Profile Update", "Updated personal profile information")
        flash("Profile updated successfully!", "success")
        return redirect(url_for('main.profile'))
        
    return render_template('auth/profile.html', user=user)

# ----------------------------------------------------
# DASHBOARD
# ----------------------------------------------------
@bp.route('/')
@login_required
def dashboard():
    # Statistics calculations
    total_students = Student.query.count()
    active_students = Student.query.filter_by(status='Active').count()
    completed_students = Student.query.filter_by(status='Completed').count()
    
    total_teachers = Staff.query.filter_by(designation='Teacher', status='Active').count()
    total_staff = Staff.query.filter_by(status='Active').count()
    
    total_courses = Course.query.filter_by(status='Active').count()
    
    today = date.today()
    today_attendance = Attendance.query.filter_by(date=today, status='Present').count()
    
    # Financial indicators
    today_income = db.session.query(db.func.sum(FeePayment.total_paid)).filter(FeePayment.date_paid == today).scalar() or 0.0
    
    # Month calculation
    start_of_month = today.replace(day=1)
    monthly_income = db.session.query(db.func.sum(FeePayment.total_paid)).filter(FeePayment.date_paid >= start_of_month).scalar() or 0.0
    monthly_expense = db.session.query(db.func.sum(Expense.amount)).filter(Expense.date >= start_of_month).scalar() or 0.0
    
    # Pending/Due fees
    pending_due = db.session.query(db.func.sum(FeePayment.remaining_due)).scalar() or 0.0
    
    # Recent elements
    recent_activities = ActivityLog.query.order_index = ActivityLog.timestamp.desc()
    recent_activities = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(7).all()
    
    # Upcoming Classes (within 30 days)
    upcoming_classes = Batch.query.filter(Batch.start_date >= today, Batch.status == 'Active').all()
    
    # Certificates issued count
    certificates_issued = Certificate.query.count()
    
    # Chart Data (Income vs Expense last 6 months)
    months = []
    income_chart_data = []
    expense_chart_data = []
    
    for i in range(5, -1, -1):
        test_date = today - timedelta(days=30 * i)
        m_start = test_date.replace(day=1)
        if m_start.month == 12:
            m_end = m_start.replace(year=m_start.year+1, month=1) - timedelta(days=1)
        else:
            m_end = m_start.replace(month=m_start.month+1) - timedelta(days=1)
            
        m_inc = db.session.query(db.func.sum(FeePayment.total_paid)).filter(FeePayment.date_paid >= m_start, FeePayment.date_paid <= m_end).scalar() or 0.0
        m_exp = db.session.query(db.func.sum(Expense.amount)).filter(Expense.date >= m_start, Expense.date <= m_end).scalar() or 0.0
        
        months.append(m_start.strftime("%b %Y"))
        income_chart_data.append(m_inc)
        expense_chart_data.append(m_exp)

    return render_template('dashboard.html',
                           total_students=total_students,
                           active_students=active_students,
                           completed_students=completed_students,
                           total_teachers=total_teachers,
                           total_staff=total_staff,
                           total_courses=total_courses,
                           today_attendance=today_attendance,
                           today_income=today_income,
                           monthly_income=monthly_income,
                           monthly_expense=monthly_expense,
                           pending_due=pending_due,
                           recent_activities=recent_activities,
                           upcoming_classes=upcoming_classes,
                           certificates_issued=certificates_issued,
                           months=months,
                           income_chart_data=income_chart_data,
                           expense_chart_data=expense_chart_data)

@bp.route('/toggle-theme', methods=['POST'])
@login_required
def toggle_theme():
    setting = SystemSetting.query.first()
    if setting:
        setting.theme = 'dark' if setting.theme == 'light' else 'light'
        db.session.commit()
        return {"status": "success", "theme": setting.theme}
    return {"status": "error"}

# ----------------------------------------------------
# SETTINGS, BACKUPS & AUDITING
# ----------------------------------------------------
@bp.route('/settings', methods=['GET', 'POST'])
@roles_required('Super Admin')
def settings():
    setting = SystemSetting.query.first()
    users = User.query.all()
    
    if request.method == 'POST':
        setting.institute_name = request.form.get('institute_name')
        setting.address = request.form.get('address')
        setting.phone = request.form.get('phone')
        setting.email = request.form.get('email')
        setting.website = request.form.get('website')
        setting.session_year = request.form.get('session_year')
        setting.currency = request.form.get('currency')
        
        # Logo upload
        logo = request.files.get('logo')
        if logo:
            fname = handle_upload(logo, 'logo')
            if fname:
                setting.institute_logo = fname
                
        db.session.commit()
        log_activity("Settings Update", "Updated global ERP system settings")
        flash("ERP Settings updated successfully!", "success")
        return redirect(url_for('main.settings'))
        
    return render_template('settings/settings.html', setting=setting, users=users)

@bp.route('/settings/users/add', methods=['POST'])
@roles_required('Super Admin')
def add_user():
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    role = request.form.get('role')
    full_name = request.form.get('full_name')
    phone = request.form.get('phone')
    
    if User.query.filter_by(username=username).first():
        flash("Username already exists!", "danger")
        return redirect(url_for('main.settings'))
        
    u = User(username=username, email=email, role=role, full_name=full_name, phone=phone, status='Active')
    u.set_password(password)
    db.session.add(u)
    db.session.commit()
    log_activity("User Creation", f"Created system user {username} with role {role}")
    flash(f"User {username} added successfully!", "success")
    return redirect(url_for('main.settings'))

@bp.route('/settings/users/delete/<int:id>', methods=['POST'])
@roles_required('Super Admin')
def delete_user(id):
    u = User.query.get_or_400(id)
    if u.username == 'admin':
        flash("Default super administrator cannot be deleted!", "danger")
        return redirect(url_for('main.settings'))
        
    db.session.delete(u)
    db.session.commit()
    log_activity("User Deletion", f"Deleted user {u.username}")
    flash("User deleted successfully!", "success")
    return redirect(url_for('main.settings'))

@bp.route('/settings/backup', methods=['POST'])
@roles_required('Super Admin')
def database_backup():
    try:
        source_db = current_app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
        backup_dir = current_app.config['BACKUP_DIR']
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(backup_dir, f"erp_backup_{timestamp}.db")
        shutil.copy2(source_db, backup_file)
        
        log_activity("Database Backup", f"Manual database clone generated: erp_backup_{timestamp}.db")
        flash("Offline database backup completed successfully!", "success")
    except Exception as e:
        flash(f"Backup failed: {str(e)}", "danger")
        
    return redirect(url_for('main.settings'))

@bp.route('/settings/restore', methods=['POST'])
@roles_required('Super Admin')
def database_restore():
    try:
        backup_dir = current_app.config['BACKUP_DIR']
        backup_file_name = request.form.get('backup_file')
        if not backup_file_name:
            flash("Please choose a valid backup file.", "danger")
            return redirect(url_for('main.settings'))
            
        source_db = current_app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
        target_backup_file = os.path.join(backup_dir, backup_file_name)
        
        if os.path.exists(target_backup_file):
            shutil.copy2(target_backup_file, source_db)
            log_activity("Database Restore", f"Restored active database from backup: {backup_file_name}")
            flash("Database restored successfully! Reloading session.", "success")
            session.clear()
            return redirect(url_for('main.login'))
        else:
            flash("Backup file not found.", "danger")
    except Exception as e:
        flash(f"Restore failed: {str(e)}", "danger")
        
    return redirect(url_for('main.settings'))

@bp.route('/settings/backups-list')
@roles_required('Super Admin')
def get_backups():
    # Helper endpoint to populate select dropdowns in templates
    backup_dir = current_app.config['BACKUP_DIR']
    files = []
    if os.path.exists(backup_dir):
        files = [f for f in os.listdir(backup_dir) if f.endswith('.db')]
        files.sort(reverse=True)
    return {"backups": files}

@bp.route('/settings/logs')
@roles_required('Super Admin')
def system_logs():
    logs = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).all()
    return render_template('settings/logs.html', logs=logs)

# ----------------------------------------------------
# STUDENT DEPARTMENT MODULES & CRUD
# ----------------------------------------------------
@bp.route('/students')
@login_required
def students_list():
    query = Student.query
    
    # Search & filters
    search = request.args.get('search', '').strip()
    dept_id = request.args.get('department_id', '')
    batch_id = request.args.get('batch_id', '')
    status = request.args.get('status', '')
    
    if search:
        query = query.filter(
            db.or_(
                Student.name.like(f"%{search}%"),
                Student.student_id_str.like(f"%{search}%"),
                Student.cnic.like(f"%{search}%"),
                Student.phone.like(f"%{search}%")
            )
        )
    if dept_id:
        query = query.filter(Student.department_id == dept_id)
    if batch_id:
        query = query.filter(Student.batch_id == batch_id)
    if status:
        query = query.filter(Student.status == status)
        
    students = query.order_by(Student.id.desc()).all()
    departments = Department.query.all()
    batches = Batch.query.filter_by(status='Active').all()
    
    return render_template('students/index.html', 
                           students=students, 
                           departments=departments, 
                           batches=batches,
                           search=search,
                           selected_dept=dept_id,
                           selected_batch=batch_id,
                           selected_status=status)

@bp.route('/students/add', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Receptionist / Admission Officer')
def add_student():
    if request.method == 'POST':
        # Generate custom Student ID (e.g. HS-2026-0001)
        year = date.today().year
        last_student = Student.query.order_by(Student.id.desc()).first()
        next_num = 1
        if last_student:
            last_id_str = last_student.student_id_str
            try:
                # E.g., HS-2026-0005 -> 5
                parts = last_id_str.split('-')
                if len(parts) == 3:
                    next_num = int(parts[2]) + 1
            except ValueError:
                pass
        
        student_id_str = f"HS-{year}-{next_num:04d}"
        admission_no = f"ADM-{year}-{next_num:04d}"
        
        # Handle student photo
        photo_file = request.files.get('photo')
        photo_name = handle_upload(photo_file, 'students') or 'default_student.png'
        
        student = Student(
            student_id_str=student_id_str,
            admission_no=admission_no,
            photo=photo_name,
            name=request.form.get('name'),
            father_name=request.form.get('father_name'),
            grand_father_name=request.form.get('grand_father_name'),
            cnic=request.form.get('cnic'),
            dob=datetime.strptime(request.form.get('dob'), '%Y-%m-%d').date() if request.form.get('dob') else None,
            gender=request.form.get('gender'),
            blood_group=request.form.get('blood_group'),
            nationality=request.form.get('nationality', 'Afghan'),
            phone=request.form.get('phone'),
            whatsapp=request.form.get('whatsapp'),
            email=request.form.get('email'),
            current_address=request.form.get('current_address'),
            permanent_address=request.form.get('permanent_address'),
            guardian_name=request.form.get('guardian_name'),
            guardian_phone=request.form.get('guardian_phone'),
            emergency_contact=request.form.get('emergency_contact'),
            qualification=request.form.get('qualification'),
            previous_institute=request.form.get('previous_institute'),
            admission_date=datetime.strptime(request.form.get('admission_date'), '%Y-%m-%d').date() if request.form.get('admission_date') else date.today(),
            department_id=request.form.get('department_id') or None,
            course_id=request.form.get('course_id') or None,
            batch_id=request.form.get('batch_id') or None,
            shift=request.form.get('shift'),
            roll_number=request.form.get('roll_number'),
            status='Active'
        )
        
        # Update batch current students count
        if student.batch_id:
            batch = Batch.query.get(student.batch_id)
            if batch:
                batch.current_students += 1
                
        db.session.add(student)
        db.session.commit()
        log_activity("Add Student", f"Registered student: {student.name} with ID {student.student_id_str}")
        flash(f"Student registered successfully! Student ID: {student.student_id_str}", "success")
        return redirect(url_for('main.students_list'))
        
    departments = Department.query.all()
    courses = Course.query.filter_by(status='Active').all()
    batches = Batch.query.filter_by(status='Active').all()
    return render_template('students/add.html', departments=departments, courses=courses, batches=batches)

@bp.route('/students/edit/<int:id>', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Receptionist / Admission Officer')
def edit_student(id):
    student = Student.query.get_or_404(id)
    old_batch_id = student.batch_id
    
    if request.method == 'POST':
        student.name = request.form.get('name')
        student.father_name = request.form.get('father_name')
        student.grand_father_name = request.form.get('grand_father_name')
        student.cnic = request.form.get('cnic')
        student.dob = datetime.strptime(request.form.get('dob'), '%Y-%m-%d').date() if request.form.get('dob') else None
        student.gender = request.form.get('gender')
        student.blood_group = request.form.get('blood_group')
        student.nationality = request.form.get('nationality')
        student.phone = request.form.get('phone')
        student.whatsapp = request.form.get('whatsapp')
        student.email = request.form.get('email')
        student.current_address = request.form.get('current_address')
        student.permanent_address = request.form.get('permanent_address')
        student.guardian_name = request.form.get('guardian_name')
        student.guardian_phone = request.form.get('guardian_phone')
        student.emergency_contact = request.form.get('emergency_contact')
        student.qualification = request.form.get('qualification')
        student.previous_institute = request.form.get('previous_institute')
        student.roll_number = request.form.get('roll_number')
        student.shift = request.form.get('shift')
        student.status = request.form.get('status')
        
        # Track dates
        if request.form.get('completion_date'):
            student.completion_date = datetime.strptime(request.form.get('completion_date'), '%Y-%m-%d').date()
            
        new_batch_id = request.form.get('batch_id') or None
        if new_batch_id:
            new_batch_id = int(new_batch_id)
            
        if old_batch_id != new_batch_id:
            if old_batch_id:
                old_b = Batch.query.get(old_batch_id)
                if old_b and old_b.current_students > 0:
                    old_b.current_students -= 1
            if new_batch_id:
                new_b = Batch.query.get(new_batch_id)
                if new_b:
                    new_b.current_students += 1
            student.batch_id = new_batch_id
            
        student.course_id = request.form.get('course_id') or None
        student.department_id = request.form.get('department_id') or None
        
        # Photo upload
        photo_file = request.files.get('photo')
        if photo_file:
            photo_name = handle_upload(photo_file, 'students')
            if photo_name:
                student.photo = photo_name
                
        db.session.commit()
        log_activity("Edit Student", f"Updated student profile: {student.name}")
        flash("Student profile updated successfully!", "success")
        return redirect(url_for('main.students_list'))
        
    departments = Department.query.all()
    courses = Course.query.filter_by(status='Active').all()
    batches = Batch.query.filter_by(status='Active').all()
    return render_template('students/edit.html', student=student, departments=departments, courses=courses, batches=batches)

@bp.route('/students/delete/<int:id>', methods=['POST'])
@roles_required('Super Admin')
def delete_student(id):
    student = Student.query.get_or_404(id)
    if student.batch_id:
        b = Batch.query.get(student.batch_id)
        if b and b.current_students > 0:
            b.current_students -= 1
            
    db.session.delete(student)
    db.session.commit()
    log_activity("Delete Student", f"Permanently removed student {student.name}")
    flash("Student record permanently deleted.", "warning")
    return redirect(url_for('main.students_list'))

@bp.route('/students/profile/<int:id>')
@login_required
def student_profile(id):
    student = Student.query.get_or_404(id)
    results = ExamResult.query.filter_by(student_id=id).all()
    payments = FeePayment.query.filter_by(student_id=id).all()
    certificates = Certificate.query.filter_by(student_id=id).all()
    
    # Calculate attendance percentages
    total_attended = Attendance.query.filter_by(user_type='Student', target_id=id).count()
    present_days = Attendance.query.filter_by(user_type='Student', target_id=id, status='Present').count()
    attendance_rate = 0.0
    if total_attended > 0:
        attendance_rate = (present_days / total_attended) * 100
        
    return render_template('students/profile.html', 
                           student=student, 
                           results=results, 
                           payments=payments, 
                           certificates=certificates,
                           attendance_rate=attendance_rate)

@bp.route('/students/card/<int:id>')
@login_required
def student_card_pdf(id):
    student = Student.query.get_or_404(id)
    setting = SystemSetting.query.first()
    buffer = pdf_generator.generate_student_card(student, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"student_card_{student.student_id_str}.pdf")

@bp.route('/students/fee-card/<int:id>')
@login_required
def student_fee_card_pdf(id):
    student = Student.query.get_or_404(id)
    payments = FeePayment.query.filter_by(student_id=id).all()
    setting = SystemSetting.query.first()
    buffer = pdf_generator.generate_fee_card(student, payments, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"Fee_Card_{student.student_id_str}.pdf")

@bp.route('/students/print-admission/<int:id>')
@login_required
def print_admission_form(id):
    student = Student.query.get_or_404(id)
    setting = SystemSetting.query.first()
    # General A4 printable form
    headers = ["Fields", "Details"]
    data = [
        ["Registration ID", student.student_id_str],
        ["Admission Reference", student.admission_no],
        ["Full Name", student.name],
        ["Father's Name", student.father_name],
        ["Grandfather's Name", student.grand_father_name or 'N/A'],
        ["CNIC/Tazkira No", student.cnic],
        ["Contact No", student.phone],
        ["WhatsApp No", student.whatsapp or 'N/A'],
        ["Email ID", student.email or 'N/A'],
        ["Course Admitted", student.course.name if student.course else 'N/A'],
        ["Assigned Batch", student.batch.name if student.batch else 'N/A'],
        ["Timings & Shift", student.shift or 'N/A'],
        ["Registration Date", str(student.admission_date)],
    ]
    buffer = pdf_generator.generate_report_pdf(f"Admission Registration Form", headers, data, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"Admission_Form_{student.student_id_str}.pdf")

@bp.route('/students/export/excel')
@login_required
def export_students_excel():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Student Roster"
    
    # Set headers
    headers = ["ID", "Admission No", "Name", "Father Name", "CNIC", "Phone", "Email", "Department", "Course", "Batch", "Status"]
    ws.append(headers)
    
    # Styling
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
        
    students = Student.query.all()
    for s in students:
        ws.append([
            s.student_id_str,
            s.admission_no,
            s.name,
            s.father_name,
            s.cnic,
            s.phone,
            s.email or '',
            s.department.name if s.department else '',
            s.course.name if s.course else '',
            s.batch.name if s.batch else '',
            s.status
        ])
        
    # Auto column width adjustment
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max(max_len + 3, 10)
        
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return send_file(buffer, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name="Students_List.xlsx")

# ----------------------------------------------------
# COURSE CRUD
# ----------------------------------------------------
@bp.route('/courses', methods=['GET', 'POST'])
@login_required
def courses():
    if request.method == 'POST':
        # Admin / Accountant access
        if session.get('role') not in ['Super Admin', 'Accountant']:
            flash("You do not have permissions to manage courses.", "danger")
            return redirect(url_for('main.courses'))
            
        code = request.form.get('code')
        name = request.form.get('name')
        if Course.query.filter_by(code=code).first():
            flash("Course Code already exists!", "danger")
            return redirect(url_for('main.courses'))
            
        c = Course(
            code=code,
            name=name,
            department_id=request.form.get('department_id'),
            duration_months=int(request.form.get('duration_months')),
            theory_hours=int(request.form.get('theory_hours') or 0),
            practical_hours=int(request.form.get('practical_hours') or 0),
            instructor_id=request.form.get('instructor_id') or None,
            course_fee=float(request.form.get('course_fee')),
            admission_fee=float(request.form.get('admission_fee')),
            monthly_fee=float(request.form.get('monthly_fee')),
            lab_fee=float(request.form.get('lab_fee') or 0.0),
            exam_fee=float(request.form.get('exam_fee') or 0.0),
            certificate_fee=float(request.form.get('certificate_fee') or 0.0),
            max_discount=float(request.form.get('max_discount') or 0.0),
            course_outline=request.form.get('course_outline'),
            books=request.form.get('books'),
            practical_lab=request.form.get('practical_lab'),
            status='Active'
        )
        db.session.add(c)
        db.session.commit()
        log_activity("Add Course", f"Created course {c.name} ({c.code})")
        flash("New Technical Course added successfully!", "success")
        return redirect(url_for('main.courses'))
        
    courses = Course.query.all()
    departments = Department.query.all()
    instructors = Staff.query.filter_by(designation='Teacher', status='Active').all()
    return render_template('courses/index.html', courses=courses, departments=departments, instructors=instructors)

@bp.route('/courses/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_course(id):
    course = Course.query.get_or_404(id)
    if request.method == 'POST':
        if session.get('role') not in ['Super Admin', 'Accountant']:
            flash("No permission.", "danger")
            return redirect(url_for('main.courses'))
            
        course.name = request.form.get('name')
        course.department_id = request.form.get('department_id')
        course.duration_months = int(request.form.get('duration_months'))
        course.theory_hours = int(request.form.get('theory_hours') or 0)
        course.practical_hours = int(request.form.get('practical_hours') or 0)
        course.instructor_id = request.form.get('instructor_id') or None
        course.course_fee = float(request.form.get('course_fee'))
        course.admission_fee = float(request.form.get('admission_fee'))
        course.monthly_fee = float(request.form.get('monthly_fee'))
        course.lab_fee = float(request.form.get('lab_fee') or 0.0)
        course.exam_fee = float(request.form.get('exam_fee') or 0.0)
        course.certificate_fee = float(request.form.get('certificate_fee') or 0.0)
        course.max_discount = float(request.form.get('max_discount') or 0.0)
        course.course_outline = request.form.get('course_outline')
        course.books = request.form.get('books')
        course.practical_lab = request.form.get('practical_lab')
        course.status = request.form.get('status')
        
        db.session.commit()
        log_activity("Edit Course", f"Updated course details for {course.code}")
        flash("Course information updated successfully!", "success")
        return redirect(url_for('main.courses'))
        
    departments = Department.query.all()
    instructors = Staff.query.filter_by(designation='Teacher', status='Active').all()
    return render_template('courses/edit.html', course=course, departments=departments, instructors=instructors)

@bp.route('/courses/delete/<int:id>', methods=['POST'])
@roles_required('Super Admin')
def delete_course(id):
    c = Course.query.get_or_404(id)
    db.session.delete(c)
    db.session.commit()
    log_activity("Delete Course", f"Removed course {c.code}")
    flash("Course deleted successfully.", "warning")
    return redirect(url_for('main.courses'))

# ----------------------------------------------------
# BATCH CRUD
# ----------------------------------------------------
@bp.route('/batches', methods=['GET', 'POST'])
@login_required
def batches():
    if request.method == 'POST':
        code = request.form.get('code')
        if Batch.query.filter_by(code=code).first():
            flash("Batch Code already exists!", "danger")
            return redirect(url_for('main.batches'))
            
        b = Batch(
            code=code,
            name=request.form.get('name'),
            shift=request.form.get('shift'),
            teacher_id=request.form.get('teacher_id') or None,
            course_id=request.form.get('course_id'),
            room=request.form.get('room'),
            max_students=int(request.form.get('max_students')),
            start_date=datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date() if request.form.get('start_date') else None,
            end_date=datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date() if request.form.get('end_date') else None,
            status='Active'
        )
        db.session.add(b)
        db.session.commit()
        log_activity("Add Batch", f"Created batch: {b.name} ({b.code})")
        flash("Technical Batch registered successfully!", "success")
        return redirect(url_for('main.batches'))
        
    batches = Batch.query.all()
    courses = Course.query.filter_by(status='Active').all()
    teachers = Staff.query.filter_by(designation='Teacher', status='Active').all()
    return render_template('batches/index.html', batches=batches, courses=courses, teachers=teachers)

@bp.route('/batches/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_batch(id):
    batch = Batch.query.get_or_404(id)
    if request.method == 'POST':
        batch.name = request.form.get('name')
        batch.shift = request.form.get('shift')
        batch.teacher_id = request.form.get('teacher_id') or None
        batch.course_id = request.form.get('course_id')
        batch.room = request.form.get('room')
        batch.max_students = int(request.form.get('max_students'))
        batch.status = request.form.get('status')
        
        if request.form.get('start_date'):
            batch.start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
        if request.form.get('end_date'):
            batch.end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
            
        db.session.commit()
        log_activity("Edit Batch", f"Updated batch: {batch.code}")
        flash("Batch parameters updated successfully!", "success")
        return redirect(url_for('main.batches'))
        
    courses = Course.query.filter_by(status='Active').all()
    teachers = Staff.query.filter_by(designation='Teacher', status='Active').all()
    return render_template('batches/edit.html', batch=batch, courses=courses, teachers=teachers)

@bp.route('/batches/delete/<int:id>', methods=['POST'])
@roles_required('Super Admin')
def delete_batch(id):
    b = Batch.query.get_or_404(id)
    db.session.delete(b)
    db.session.commit()
    log_activity("Delete Batch", f"Removed batch {b.code}")
    flash("Batch records deleted successfully.", "warning")
    return redirect(url_for('main.batches'))

# ----------------------------------------------------
# STAFF & TEACHER MANAGEMENT
# ----------------------------------------------------
@bp.route('/staff', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Receptionist / Admission Officer')
def staff_list():
    if request.method == 'POST':
        # Generate custom Employee ID
        last_staff = Staff.query.order_by(Staff.id.desc()).first()
        next_num = 1
        if last_staff:
            try:
                parts = last_staff.employee_id_str.split('-')
                if len(parts) == 2:
                    next_num = int(parts[1]) + 1
            except ValueError:
                pass
        emp_id_str = f"HSE-{next_num:04d}"
        
        photo_file = request.files.get('photo')
        photo_name = handle_upload(photo_file, 'staff') or 'default_staff.png'
        
        s = Staff(
            employee_id_str=emp_id_str,
            photo=photo_name,
            full_name=request.form.get('full_name'),
            cnic=request.form.get('cnic'),
            phone=request.form.get('phone'),
            email=request.form.get('email'),
            address=request.form.get('address'),
            qualification=request.form.get('qualification'),
            experience=request.form.get('experience'),
            joining_date=datetime.strptime(request.form.get('joining_date'), '%Y-%m-%d').date() if request.form.get('joining_date') else date.today(),
            salary=float(request.form.get('salary')),
            department_id=request.form.get('department_id') or None,
            designation=request.form.get('designation'),
            status='Active'
        )
        db.session.add(s)
        db.session.commit()
        log_activity("Add Staff", f"Registered employee: {s.full_name} ({s.employee_id_str})")
        flash(f"Staff member added successfully! Employee ID: {s.employee_id_str}", "success")
        return redirect(url_for('main.staff_list'))
        
    staff = Staff.query.all()
    departments = Department.query.all()
    return render_template('staff/index.html', staff=staff, departments=departments)

@bp.route('/staff/edit/<int:id>', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Receptionist / Admission Officer')
def edit_staff(id):
    staff = Staff.query.get_or_404(id)
    if request.method == 'POST':
        staff.full_name = request.form.get('full_name')
        staff.cnic = request.form.get('cnic')
        staff.phone = request.form.get('phone')
        staff.email = request.form.get('email')
        staff.address = request.form.get('address')
        staff.qualification = request.form.get('qualification')
        staff.experience = request.form.get('experience')
        staff.salary = float(request.form.get('salary'))
        staff.department_id = request.form.get('department_id') or None
        staff.designation = request.form.get('designation')
        staff.status = request.form.get('status')
        
        if request.form.get('joining_date'):
            staff.joining_date = datetime.strptime(request.form.get('joining_date'), '%Y-%m-%d').date()
            
        photo_file = request.files.get('photo')
        if photo_file:
            photo_name = handle_upload(photo_file, 'staff')
            if photo_name:
                staff.photo = photo_name
                
        db.session.commit()
        log_activity("Edit Staff", f"Updated details for staff: {staff.full_name}")
        flash("Employee records updated successfully!", "success")
        return redirect(url_for('main.staff_list'))
        
    departments = Department.query.all()
    return render_template('staff/edit.html', staff=staff, departments=departments)

@bp.route('/staff/delete/<int:id>', methods=['POST'])
@roles_required('Super Admin')
def delete_staff(id):
    s = Staff.query.get_or_404(id)
    db.session.delete(s)
    db.session.commit()
    log_activity("Delete Staff", f"Permanently deleted employee: {s.full_name}")
    flash("Staff records removed.", "warning")
    return redirect(url_for('main.staff_list'))

@bp.route('/staff/card/<int:id>')
@login_required
def staff_card_pdf(id):
    staff = Staff.query.get_or_404(id)
    setting = SystemSetting.query.first()
    buffer = pdf_generator.generate_staff_card(staff, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"employee_card_{staff.employee_id_str}.pdf")

# ----------------------------------------------------
# ATTENDANCE SYSTEM
# ----------------------------------------------------
@bp.route('/attendance/student', methods=['GET', 'POST'])
@login_required
def student_attendance():
    batches = Batch.query.filter_by(status='Active').all()
    students = []
    selected_batch_id = request.args.get('batch_id') or request.form.get('batch_id')
    att_date = request.args.get('date') or request.form.get('date') or date.today().strftime('%Y-%m-%d')
    parsed_date = datetime.strptime(att_date, '%Y-%m-%d').date()
    
    if selected_batch_id:
        students = Student.query.filter_by(batch_id=selected_batch_id, status='Active').all()
        
    if request.method == 'POST' and selected_batch_id:
        # Check if attendance already recorded for this batch and date
        # Clear existing logs for this batch/date to avoid duplicate records on edits
        exist_att = Attendance.query.filter_by(date=parsed_date, user_type='Student').all()
        # Keep track of student IDs to filter
        stu_ids = [s.id for s in students]
        for att in exist_att:
            if att.target_id in stu_ids:
                db.session.delete(att)
        
        # Save new records
        for s in students:
            status_val = request.form.get(f"status_{s.id}") or "Present"
            remarks_val = request.form.get(f"remarks_{s.id}") or ""
            att_rec = Attendance(
                date=parsed_date,
                user_type='Student',
                target_id=s.id,
                status=status_val,
                remarks=remarks_val,
                created_by=session.get('username')
            )
            db.session.add(att_rec)
            
        db.session.commit()
        log_activity("Record Student Attendance", f"Saved attendance sheet for batch {selected_batch_id} on {att_date}")
        flash("Student attendance roster recorded successfully!", "success")
        return redirect(url_for('main.student_attendance', batch_id=selected_batch_id, date=att_date))
        
    # Get recorded values to pre-populate template fields
    recorded_statuses = {}
    recorded_remarks = {}
    if selected_batch_id and students:
        stu_ids = [s.id for s in students]
        saved_logs = Attendance.query.filter(
            Attendance.date == parsed_date,
            Attendance.user_type == 'Student',
            Attendance.target_id.in_(stu_ids)
        ).all()
        for s_log in saved_logs:
            recorded_statuses[s_log.target_id] = s_log.status
            recorded_remarks[s_log.target_id] = s_log.remarks
            
    return render_template('attendance/student.html', 
                           batches=batches, 
                           students=students, 
                           selected_batch_id=int(selected_batch_id) if selected_batch_id else None,
                           att_date=att_date,
                           recorded_statuses=recorded_statuses,
                           recorded_remarks=recorded_remarks)

@bp.route('/attendance/staff', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Receptionist / Admission Officer')
def staff_attendance():
    staff = Staff.query.filter_by(status='Active').all()
    att_date = request.args.get('date') or request.form.get('date') or date.today().strftime('%Y-%m-%d')
    parsed_date = datetime.strptime(att_date, '%Y-%m-%d').date()
    
    if request.method == 'POST':
        # Flush existing records
        exist_att = Attendance.query.filter_by(date=parsed_date, user_type='Staff').all()
        for att in exist_att:
            db.session.delete(att)
            
        for s in staff:
            status_val = request.form.get(f"status_{s.id}") or "Present"
            remarks_val = request.form.get(f"remarks_{s.id}") or ""
            att_rec = Attendance(
                date=parsed_date,
                user_type='Staff',
                target_id=s.id,
                status=status_val,
                remarks=remarks_val,
                created_by=session.get('username')
            )
            db.session.add(att_rec)
            
        db.session.commit()
        log_activity("Record Staff Attendance", f"Saved employee attendance roster on {att_date}")
        flash("Employee attendance recorded successfully!", "success")
        return redirect(url_for('main.staff_attendance', date=att_date))
        
    recorded_statuses = {}
    recorded_remarks = {}
    saved_logs = Attendance.query.filter_by(date=parsed_date, user_type='Staff').all()
    for s_log in saved_logs:
        recorded_statuses[s_log.target_id] = s_log.status
        recorded_remarks[s_log.target_id] = s_log.remarks
        
    return render_template('attendance/staff.html', 
                           staff=staff, 
                           att_date=att_date,
                           recorded_statuses=recorded_statuses,
                           recorded_remarks=recorded_remarks)

@bp.route('/attendance/reports')
@login_required
def attendance_reports():
    user_type = request.args.get('user_type', 'Student')
    month = request.args.get('month') or datetime.now().strftime('%m')
    year = request.args.get('year') or datetime.now().strftime('%Y')
    
    # Filter parsing
    start_date = date(int(year), int(month), 1)
    if int(month) == 12:
        end_date = date(int(year) + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(int(year), int(month) + 1, 1) - timedelta(days=1)
        
    # Generate calendar days list for matrix report
    days_count = (end_date - start_date).days + 1
    days_list = [start_date + timedelta(days=i) for i in range(days_count)]
    
    # Get attendance mapping
    attendance_map = {}
    if user_type == 'Student':
        targets = Student.query.filter_by(status='Active').all()
        target_name_field = 'name'
    else:
        targets = Staff.query.filter_by(status='Active').all()
        target_name_field = 'full_name'
        
    target_ids = [t.id for t in targets]
    
    att_logs = Attendance.query.filter(
        Attendance.user_type == user_type,
        Attendance.date >= start_date,
        Attendance.date <= end_date,
        Attendance.target_id.in_(target_ids)
    ).all()
    
    for log in att_logs:
        if log.target_id not in attendance_map:
            attendance_map[log.target_id] = {}
        attendance_map[log.target_id][log.date.day] = log.status
        
    return render_template('attendance/reports.html',
                           targets=targets,
                           days_list=days_list,
                           attendance_map=attendance_map,
                           user_type=user_type,
                           month=month,
                           year=year)

# ----------------------------------------------------
# EXAMINATIONS MODULE
# ----------------------------------------------------
@bp.route('/exams', methods=['GET', 'POST'])
@login_required
def exams():
    batches = Batch.query.filter_by(status='Active').all()
    selected_batch_id = request.args.get('batch_id') or request.form.get('batch_id')
    exam_name = request.args.get('exam_name') or request.form.get('exam_name') or "Final Exam"
    
    students = []
    course = None
    if selected_batch_id:
        batch = Batch.query.get(selected_batch_id)
        if batch:
            course = batch.course
            students = Student.query.filter_by(batch_id=selected_batch_id, status='Active').all()
            
    if request.method == 'POST' and selected_batch_id and course:
        # Flush existing results for this batch, course, exam to allow edits
        exist_results = ExamResult.query.filter_by(batch_id=selected_batch_id, course_id=course.id, exam_name=exam_name).all()
        for r in exist_results:
            db.session.delete(r)
            
        for s in students:
            t_m = float(request.form.get(f"theory_marks_{s.id}") or 0.0)
            p_m = float(request.form.get(f"practical_marks_{s.id}") or 0.0)
            a_m = float(request.form.get(f"assignment_marks_{s.id}") or 0.0)
            q_m = float(request.form.get(f"quiz_marks_{s.id}") or 0.0)
            
            tot = t_m + p_m + a_m + q_m
            
            # Basic Grading logic
            if tot >= 90: grade = 'A+'
            elif tot >= 80: grade = 'A'
            elif tot >= 70: grade = 'B'
            elif tot >= 60: grade = 'C'
            elif tot >= 50: grade = 'D'
            else: grade = 'F'
            
            status = 'Passed' if tot >= 50.0 else 'Failed'
            
            res_rec = ExamResult(
                student_id=s.id,
                course_id=course.id,
                batch_id=batch.id,
                exam_name=exam_name,
                theory_marks=t_m,
                practical_marks=p_m,
                assignment_marks=a_m,
                quiz_marks=q_m,
                total_marks=tot,
                grade=grade,
                status=status,
                date=date.today(),
                created_by=session.get('username')
            )
            db.session.add(res_rec)
            
        db.session.commit()
        log_activity("Save Exam Results", f"Saved marks sheet for Batch {batch.code} - Exam: {exam_name}")
        flash("Examination results recorded successfully!", "success")
        return redirect(url_for('main.exams', batch_id=selected_batch_id, exam_name=exam_name))
        
    recorded_marks = {}
    if selected_batch_id and students:
        saved_marks = ExamResult.query.filter_by(batch_id=selected_batch_id, exam_name=exam_name).all()
        for sm in saved_marks:
            recorded_marks[sm.student_id] = {
                'theory': sm.theory_marks,
                'practical': sm.practical_marks,
                'assignment': sm.assignment_marks,
                'quiz': sm.quiz_marks,
                'total': sm.total_marks,
                'grade': sm.grade
            }
            
    return render_template('exams/index.html',
                           batches=batches,
                           students=students,
                           course=course,
                           selected_batch_id=int(selected_batch_id) if selected_batch_id else None,
                           exam_name=exam_name,
                           recorded_marks=recorded_marks)

@bp.route('/exams/result/<int:id>')
@login_required
def print_result_card(id):
    student = Student.query.get_or_404(id)
    results = ExamResult.query.filter_by(student_id=id).all()
    setting = SystemSetting.query.first()
    
    # Simple landscape card generator or ReportLab PDF transcript
    headers = ["Course Title", "Exam Type", "Theory", "Practical", "Quiz/Assig", "Total Marks", "Grade", "Status"]
    data = []
    for r in results:
        data.append([
            r.course.name if r.course else 'N/A',
            r.exam_name,
            f"{r.theory_marks:.1f}",
            f"{r.practical_marks:.1f}",
            f"{r.assignment_marks + r.quiz_marks:.1f}",
            f"{r.total_marks:.1f}",
            r.grade or 'N/A',
            r.status
        ])
    buffer = pdf_generator.generate_report_pdf(f"Transcript & Result Card - {student.name}", headers, data, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"Result_Card_{student.student_id_str}.pdf")

# ----------------------------------------------------
# CERTIFICATES SYSTEM
# ----------------------------------------------------
@bp.route('/certificates', methods=['GET', 'POST'])
@login_required
def certificates():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        course_id = request.form.get('course_id')
        dept_id = request.form.get('department_id')
        cert_num = f"CERT-{datetime.utcnow().strftime('%Y')}-{datetime.utcnow().strftime('%f')[:4]}"
        
        # Check if already issued
        exists = Certificate.query.filter_by(student_id=student_id, course_id=course_id).first()
        if exists:
            flash("Certificate already issued to this student for this course!", "warning")
            return redirect(url_for('main.certificates'))
            
        cert = Certificate(
            certificate_number=cert_num,
            student_id=student_id,
            department_id=dept_id,
            course_id=course_id,
            date_issued=date.today(),
            status='Original',
            created_by=session.get('username')
        )
        db.session.add(cert)
        db.session.commit()
        log_activity("Generate Certificate", f"Issued certificate {cert_num} to student ID {student_id}")
        flash(f"Professional Certificate issued successfully! Certificate No: {cert_num}", "success")
        return redirect(url_for('main.certificates'))
        
    certs = Certificate.query.all()
    students = Student.query.filter_by(status='Active').all()
    courses = Course.query.filter_by(status='Active').all()
    departments = Department.query.all()
    return render_template('certificates/index.html', certs=certs, students=students, courses=courses, departments=departments)

@bp.route('/certificates/print/<int:id>')
@login_required
def print_certificate(id):
    cert = Certificate.query.get_or_404(id)
    student = Student.query.get(cert.student_id)
    course = Course.query.get(cert.course_id)
    setting = SystemSetting.query.first()
    
    buffer = pdf_generator.generate_certificate(student, course, cert.certificate_number, cert.date_issued, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"Certificate_{cert.certificate_number}.pdf")

@bp.route('/certificates/duplicate/<int:id>', methods=['POST'])
@roles_required('Super Admin')
def issue_duplicate_certificate(id):
    cert = Certificate.query.get_or_404(id)
    cert.status = 'Duplicate'
    cert.history = (cert.history or '') + f"\nDuplicate issued by {session.get('username')} on {date.today()}"
    db.session.commit()
    log_activity("Duplicate Certificate", f"Issued duplicate certificate for No: {cert.certificate_number}")
    flash(f"Certificate status flagged as Duplicate.", "warning")
    return redirect(url_for('main.certificates'))

# ----------------------------------------------------
# ACCOUNTANT MODULE (FEE, DISCOUNTS, SALARY, CASH BOOK)
# ----------------------------------------------------
@bp.route('/fees', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Accountant')
def student_fees():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        course_id = request.form.get('course_id')
        
        # Receipt Numbering
        receipt_count = FeePayment.query.count() + 1
        receipt_no = f"REC-HS-{date.today().year}-{receipt_count:05d}"
        
        # Fields Parsing
        p_rec = FeePayment(
            receipt_no=receipt_no,
            student_id=student_id,
            course_id=course_id,
            date_paid=datetime.strptime(request.form.get('date_paid'), '%Y-%m-%d').date() if request.form.get('date_paid') else date.today(),
            admission_fee_paid=float(request.form.get('admission_fee_paid') or 0.0),
            monthly_fee_paid=float(request.form.get('monthly_fee_paid') or 0.0),
            lab_fee_paid=float(request.form.get('lab_fee_paid') or 0.0),
            exam_fee_paid=float(request.form.get('exam_fee_paid') or 0.0),
            certificate_fee_paid=float(request.form.get('certificate_fee_paid') or 0.0),
            library_fee_paid=float(request.form.get('library_fee_paid') or 0.0),
            registration_fee_paid=float(request.form.get('registration_fee_paid') or 0.0),
            other_charges_paid=float(request.form.get('other_charges_paid') or 0.0),
            scholarship_applied=float(request.form.get('scholarship_applied') or 0.0),
            discount_applied=float(request.form.get('discount_applied') or 0.0),
            fine_applied=float(request.form.get('fine_applied') or 0.0),
            payment_mode=request.form.get('payment_mode', 'Cash'),
            remaining_due=float(request.form.get('remaining_due') or 0.0),
            remarks=request.form.get('remarks'),
            created_by=session.get('username')
        )
        
        total_calc = (
            p_rec.admission_fee_paid + p_rec.monthly_fee_paid + p_rec.lab_fee_paid +
            p_rec.exam_fee_paid + p_rec.certificate_fee_paid + p_rec.library_fee_paid +
            p_rec.registration_fee_paid + p_rec.other_charges_paid + p_rec.fine_applied -
            p_rec.scholarship_applied - p_rec.discount_applied
        )
        p_rec.total_paid = max(total_calc, 0.0)
        p_rec.status = 'Paid' if p_rec.remaining_due <= 0 else 'Partial'
        
        db.session.add(p_rec)
        db.session.commit()
        log_activity("Collect Fee", f"Processed payment receipt: {receipt_no} for student ID {student_id}")
        flash(f"Fee collected successfully! Receipt No: {receipt_no}", "success")
        return redirect(url_for('main.student_fees'))
        
    payments = FeePayment.query.all()
    students = Student.query.filter_by(status='Active').all()
    courses = Course.query.filter_by(status='Active').all()
    return render_template('accounting/fees.html', payments=payments, students=students, courses=courses)

@bp.route('/fees/receipt/<int:id>')
@login_required
def print_receipt(id):
    payment = FeePayment.query.get_or_404(id)
    student = Student.query.get(payment.student_id)
    setting = SystemSetting.query.first()
    
    buffer = pdf_generator.generate_fee_receipt(payment, student, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"Receipt_{payment.receipt_no}.pdf")

@bp.route('/fees/reports')
@roles_required('Super Admin', 'Accountant')
def fees_reports():
    # Dynamic collections queries
    today = date.today()
    day_col = db.session.query(db.func.sum(FeePayment.total_paid)).filter(FeePayment.date_paid == today).scalar() or 0.0
    week_col = db.session.query(db.func.sum(FeePayment.total_paid)).filter(FeePayment.date_paid >= today - timedelta(days=7)).scalar() or 0.0
    month_col = db.session.query(db.func.sum(FeePayment.total_paid)).filter(FeePayment.date_paid >= today.replace(day=1)).scalar() or 0.0
    year_col = db.session.query(db.func.sum(FeePayment.total_paid)).filter(FeePayment.date_paid >= today.replace(month=1, day=1)).scalar() or 0.0
    
    # Details of collections
    collections = FeePayment.query.order_by(FeePayment.id.desc()).all()
    return render_template('accounting/fee_reports.html', 
                           day_col=day_col, 
                           week_col=week_col, 
                           month_col=month_col, 
                           year_col=year_col, 
                           collections=collections)

@bp.route('/discounts', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Accountant')
def discount_approvals():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        dt = request.form.get('discount_type')
        unit = request.form.get('discount_type_unit')
        val = float(request.form.get('discount_value'))
        
        da = DiscountApproval(
            student_id=student_id,
            discount_type=dt,
            discount_type_unit=unit,
            discount_value=val,
            status='Pending'
        )
        db.session.add(da)
        db.session.commit()
        log_activity("Submit Discount Request", f"Requested discount of {val} ({unit}) for student ID {student_id}")
        flash("Discount request submitted to Super Admin for approval.", "success")
        return redirect(url_for('main.discount_approvals'))
        
    discounts = DiscountApproval.query.all()
    students = Student.query.filter_by(status='Active').all()
    return render_template('accounting/discounts.html', discounts=discounts, students=students)

@bp.route('/discounts/approve/<int:id>', methods=['POST'])
@roles_required('Super Admin')
def approve_discount(id):
    da = DiscountApproval.query.get_or_404(id)
    da.status = 'Approved'
    da.approved_by = session.get('username')
    da.approved_date = date.today()
    db.session.commit()
    log_activity("Approve Discount", f"Approved discount ID: {da.id}")
    flash("Discount approved successfully!", "success")
    return redirect(url_for('main.discount_approvals'))

@bp.route('/discounts/reject/<int:id>', methods=['POST'])
@roles_required('Super Admin')
def reject_discount(id):
    da = DiscountApproval.query.get_or_404(id)
    da.status = 'Rejected'
    da.approved_by = session.get('username')
    da.approved_date = date.today()
    db.session.commit()
    log_activity("Reject Discount", f"Rejected discount ID: {da.id}")
    flash("Discount request rejected.", "warning")
    return redirect(url_for('main.discount_approvals'))

@bp.route('/dues')
@roles_required('Super Admin', 'Accountant')
def dues_list():
    # Group dues calculations
    due_payments = FeePayment.query.filter(FeePayment.remaining_due > 0).all()
    return render_template('accounting/dues.html', due_payments=due_payments)

@bp.route('/expenses', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Accountant')
def expenses():
    if request.method == 'POST':
        exp_amount = float(request.form.get('amount'))
        exp = Expense(
            date=datetime.strptime(request.form.get('date'), '%Y-%m-%d').date() if request.form.get('date') else date.today(),
            title=request.form.get('title'),
            category=request.form.get('category'),
            amount=exp_amount,
            payment_mode=request.form.get('payment_mode', 'Cash'),
            voucher_no=request.form.get('voucher_no'),
            description=request.form.get('description'),
            created_by=session.get('username')
        )
        db.session.add(exp)
        db.session.commit()
        log_activity("Record Expense", f"Logged expense of {exp_amount} AFN: {exp.title}")
        flash("Expense voucher recorded successfully!", "success")
        return redirect(url_for('main.expenses'))
        
    exps = Expense.query.order_by(Expense.date.desc()).all()
    return render_template('accounting/expenses.html', expenses=exps)

@bp.route('/salary', methods=['GET', 'POST'])
@roles_required('Super Admin', 'Accountant')
def salaries():
    if request.method == 'POST':
        staff_id = request.form.get('staff_id')
        base_sal = float(request.form.get('base_salary') or 0.0)
        allow = float(request.form.get('allowances') or 0.0)
        bonus = float(request.form.get('bonus') or 0.0)
        deduct = float(request.form.get('deductions') or 0.0)
        ot = float(request.form.get('overtime') or 0.0)
        
        tot = base_sal + allow + bonus + ot - deduct
        slip_num = f"SLIP-HSE-{date.today().year}-{date.today().month}-{datetime.utcnow().strftime('%f')[:4]}"
        
        sal = SalaryPayment(
            staff_id=staff_id,
            date=date.today(),
            base_salary=base_sal,
            allowances=allow,
            bonus=bonus,
            deductions=deduct,
            overtime=ot,
            total_paid=tot,
            month=request.form.get('month'),
            year=request.form.get('year', str(date.today().year)),
            payment_mode=request.form.get('payment_mode', 'Cash'),
            salary_slip_no=slip_num,
            remarks=request.form.get('remarks'),
            created_by=session.get('username')
        )
        
        # Also auto log this salary as system Expense under category 'Salary'!
        exp = Expense(
            date=date.today(),
            title=f"Salary Payment: {sal.staff.full_name if sal.staff else 'Employee'} ({sal.month}/{sal.year})",
            category='Salary',
            amount=tot,
            payment_mode=sal.payment_mode,
            voucher_no=slip_num,
            description=f"Automated system payroll sync for staff ID {staff_id}",
            created_by='Payroll Sync'
        )
        
        db.session.add(sal)
        db.session.add(exp)
        db.session.commit()
        log_activity("Payroll Processed", f"Issued salary slip {slip_num} to employee ID {staff_id}")
        flash(f"Payroll processed successfully! Slip No: {slip_num}", "success")
        return redirect(url_for('main.salaries'))
        
    sal_history = SalaryPayment.query.order_by(SalaryPayment.id.desc()).all()
    staff = Staff.query.filter_by(status='Active').all()
    return render_template('accounting/salary.html', salary_payments=sal_history, staff=staff)

@bp.route('/salary/slip/<int:id>')
@login_required
def print_salary_slip(id):
    sal = SalaryPayment.query.get_or_404(id)
    setting = SystemSetting.query.first()
    
    headers = ["Payroll Field", "Details / Breakdown Amount"]
    data = [
        ["Salary Slip No", sal.salary_slip_no],
        ["Employee ID & Name", f"{sal.staff.employee_id_str if sal.staff else 'N/A'} - {sal.staff.full_name if sal.staff else 'N/A'}"],
        ["Designation", sal.staff.designation if sal.staff else 'N/A'],
        ["Payroll Period", f"{sal.month} / {sal.year}"],
        ["Base Salary", f"{sal.base_salary:,.2f} {setting.currency}"],
        ["Allowances (+)", f"{sal.allowances:,.2f} {setting.currency}"],
        ["Bonus (+)", f"{sal.bonus:,.2f} {setting.currency}"],
        ["Overtime (+)", f"{sal.overtime:,.2f} {setting.currency}"],
        ["Deductions (-)", f"{sal.deductions:,.2f} {setting.currency}"],
        ["Net Salary Disbursed", f"<b>{sal.total_paid:,.2f} {setting.currency}</b>"],
        ["Disbursal Date & Mode", f"{sal.date} via {sal.payment_mode}"],
        ["Voucher Audit Status", "PAID AND RECORDED UNDER CASH BOOK VOUCHERS"],
    ]
    buffer = pdf_generator.generate_report_pdf(f"Salary Pay Slip", headers, data, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"Salary_Slip_{sal.salary_slip_no}.pdf")

@bp.route('/accounting')
@roles_required('Super Admin', 'Accountant')
def general_accounting():
    # Balance Sheet, Ledger & Cashbook data
    total_revenue = db.session.query(db.func.sum(FeePayment.total_paid)).scalar() or 0.0
    total_repair_revenue = db.session.query(db.func.sum(MobileRepair.final_cost)).filter_by(status='Delivered').scalar() or 0.0
    gross_revenue = total_revenue + total_repair_revenue
    
    total_expenses = db.session.query(db.func.sum(Expense.amount)).scalar() or 0.0
    net_profit = gross_revenue - total_expenses
    
    # Fetch chronological general ledger entries combining payments and expenses!
    fee_ledg = FeePayment.query.all()
    exp_ledg = Expense.query.all()
    repair_ledg = MobileRepair.query.filter_by(status='Delivered').all()
    
    ledger_entries = []
    for f in fee_ledg:
        ledger_entries.append({
            'date': f.date_paid,
            'type': 'Revenue (Fees)',
            'desc': f"Fee collection for student {f.student.name if f.student else 'N/A'} (Receipt: {f.receipt_no})",
            'debit': f.total_paid,
            'credit': 0.0,
            'reference': f.receipt_no
        })
    for r in repair_ledg:
        ledger_entries.append({
            'date': r.delivery_date or date.today(),
            'type': 'Revenue (Repairs)',
            'desc': f"Device repair delivered for {r.customer_name} (Repair No: {r.repair_no})",
            'debit': r.final_cost,
            'credit': 0.0,
            'reference': r.repair_no
        })
    for e in exp_ledg:
        ledger_entries.append({
            'date': e.date,
            'type': f"Expense ({e.category})",
            'desc': f"{e.title} - Voucher No: {e.voucher_no or '-'}",
            'debit': 0.0,
            'credit': e.amount,
            'reference': e.voucher_no or f"EXP-{e.id}"
        })
        
    ledger_entries.sort(key=lambda x: x['date'], reverse=True)
    
    return render_template('accounting/general.html',
                           gross_revenue=gross_revenue,
                           total_expenses=total_expenses,
                           net_profit=net_profit,
                           ledger_entries=ledger_entries)

# ----------------------------------------------------
# INVENTORY MANAGEMENT
# ----------------------------------------------------
@bp.route('/inventory', methods=['GET', 'POST'])
@login_required
def inventory():
    # Admin & Receptionist / Staff access
    if request.method == 'POST':
        code = request.form.get('code')
        if InventoryItem.query.filter_by(code=code).first():
            flash("Inventory Item Code already exists!", "danger")
            return redirect(url_for('main.inventory'))
            
        qty = int(request.form.get('quantity') or 0)
        item = InventoryItem(
            name=request.form.get('name'),
            department=request.form.get('department'),
            code=code,
            category=request.form.get('category'),
            sku=request.form.get('sku'),
            quantity=qty,
            minimum_stock=int(request.form.get('minimum_stock') or 5),
            supplier_name=request.form.get('supplier_name'),
            supplier_phone=request.form.get('supplier_phone'),
            location=request.form.get('location'),
            status='In Stock' if qty > 0 else 'Out of Stock'
        )
        db.session.add(item)
        db.session.commit()
        log_activity("Add Inventory Item", f"Added item {item.name} with {qty} units in stock.")
        flash("Inventory equipment item cataloged successfully!", "success")
        return redirect(url_for('main.inventory'))
        
    items = InventoryItem.query.all()
    # Check minimum stock alert
    alerts = [it for it in items if it.quantity <= it.minimum_stock]
    return render_template('inventory/index.html', items=items, alerts=alerts)

@bp.route('/inventory/transaction', methods=['POST'])
@login_required
def inventory_transaction():
    item_id = int(request.form.get('item_id'))
    qty = int(request.form.get('quantity'))
    tx_type = request.form.get('type')  # Stock In, Stock Out, Issue, Return
    
    item = InventoryItem.query.get_or_404(item_id)
    if tx_type in ['Stock Out', 'Issue'] and item.quantity < qty:
        flash("Insufficient stock level for this transaction!", "danger")
        return redirect(url_for('main.inventory'))
        
    if tx_type in ['Stock In', 'Return']:
        item.quantity += qty
    else:
        item.quantity -= qty
        
    # Re-evaluate statuses
    if item.quantity <= 0: item.status = 'Out of Stock'
    elif item.quantity <= item.minimum_stock: item.status = 'Low Stock'
    else: item.status = 'In Stock'
    
    tx = InventoryTransaction(
        item_id=item_id,
        date=date.today(),
        type=tx_type,
        quantity=qty,
        target_user_type=request.form.get('target_user_type'),
        target_user_id=request.form.get('target_user_id') or None,
        authorized_by=session.get('username'),
        remarks=request.form.get('remarks')
    )
    db.session.add(tx)
    db.session.commit()
    log_activity("Inventory Transaction", f"Processed stock TX ({tx_type}) for item {item.name}")
    flash(f"Stock transaction ledger recorded: {tx_type} {qty} units.", "success")
    return redirect(url_for('main.inventory'))

# ----------------------------------------------------
# LIBRARY MANAGEMENT
# ----------------------------------------------------
@bp.route('/library', methods=['GET', 'POST'])
@login_required
def library_books():
    if request.method == 'POST':
        isbn = request.form.get('code_isbn')
        if LibraryBook.query.filter_by(code_isbn=isbn).first():
            flash("Book with this ISBN/Code already cataloged!", "danger")
            return redirect(url_for('main.library_books'))
            
        copies = int(request.form.get('total_copies'))
        b = LibraryBook(
            title=request.form.get('title'),
            code_isbn=isbn,
            category=request.form.get('category'),
            author=request.form.get('author'),
            publisher=request.form.get('publisher'),
            total_copies=copies,
            available_copies=copies,
            location=request.form.get('location')
        )
        db.session.add(b)
        db.session.commit()
        log_activity("Catalog Book", f"Added library book: {b.title}")
        flash("Academic reference book cataloged successfully!", "success")
        return redirect(url_for('main.library_books'))
        
    books = LibraryBook.query.all()
    loans = LibraryLoan.query.all()
    students = Student.query.filter_by(status='Active').all()
    staff = Staff.query.filter_by(status='Active').all()
    return render_template('library/index.html', books=books, loans=loans, students=students, staff=staff)

@bp.route('/library/issue', methods=['POST'])
@login_required
def issue_book():
    book_id = int(request.form.get('book_id'))
    ut = request.form.get('user_type')
    uid = int(request.form.get('user_id'))
    due_days = int(request.form.get('due_days') or 14)
    
    book = LibraryBook.query.get_or_404(book_id)
    if book.available_copies <= 0:
        flash("No available copies of this reference book!", "danger")
        return redirect(url_for('main.library_books'))
        
    book.available_copies -= 1
    loan = LibraryLoan(
        book_id=book_id,
        user_type=ut,
        user_id=uid,
        issue_date=date.today(),
        due_date=date.today() + timedelta(days=due_days),
        status='Issued'
    )
    db.session.add(loan)
    db.session.commit()
    log_activity("Issue Library Book", f"Loaned book: {book.title} to {ut} ID {uid}")
    flash(f"Book issued successfully! Return deadline: {loan.due_date}", "success")
    return redirect(url_for('main.library_books'))

@bp.route('/library/return/<int:id>', methods=['POST'])
@login_required
def return_book(id):
    loan = LibraryLoan.query.get_or_404(id)
    book = LibraryBook.query.get(loan.book_id)
    
    book.available_copies += 1
    loan.return_date = date.today()
    loan.status = 'Returned'
    
    # Simple fine calculation (e.g. 5 AFN per day overdue)
    overdue_days = (date.today() - loan.due_date).days
    if overdue_days > 0:
        loan.fine_amount = float(overdue_days * 5)
        
    db.session.commit()
    log_activity("Return Library Book", f"Returned book: {book.title} with fine: {loan.fine_amount} AFN")
    flash(f"Book returned successfully! Overdue fine assessed: {loan.fine_amount} AFN", "success")
    return redirect(url_for('main.library_books'))

# ----------------------------------------------------
# MOBILE REPAIR DEPARTMENT (CRM)
# ----------------------------------------------------
@bp.route('/mobile-repair', methods=['GET', 'POST'])
@login_required
def mobile_repair():
    if request.method == 'POST':
        # Repair Ticket Registry
        rep_count = MobileRepair.query.count() + 1
        rep_no = f"REP-HS-{date.today().year}-{rep_count:05d}"
        
        rep = MobileRepair(
            repair_no=rep_no,
            customer_name=request.form.get('customer_name'),
            phone=request.form.get('phone'),
            brand=request.form.get('brand'),
            model=request.form.get('model'),
            imei=request.form.get('imei'),
            accessories=request.form.get('accessories'),
            problem=request.form.get('problem'),
            technician_id=request.form.get('technician_id') or None,
            estimated_cost=float(request.form.get('estimated_cost') or 0.0),
            final_cost=float(request.form.get('final_cost') or 0.0),
            parts_used=request.form.get('parts_used'),
            status='Pending',
            warranty_months=int(request.form.get('warranty_months') or 0),
            created_by=session.get('username')
        )
        db.session.add(rep)
        db.session.commit()
        log_activity("Register Repair Device", f"Logged repair card {rep_no} for customer {rep.customer_name}")
        flash(f"Device repair registered! Job Sheet Ticket: {rep_no}", "success")
        return redirect(url_for('main.mobile_repair'))
        
    repairs = MobileRepair.query.all()
    technicians = Staff.query.filter_by(designation='Teacher', status='Active').all()  # Instructors from repairing dept act as seniors
    return render_template('mobile_repair/index.html', repairs=repairs, technicians=technicians)

@bp.route('/mobile-repair/update/<int:id>', methods=['POST'])
@login_required
def update_repair_status(id):
    rep = MobileRepair.query.get_or_404(id)
    rep.status = request.form.get('status')
    rep.final_cost = float(request.form.get('final_cost') or rep.estimated_cost)
    rep.parts_used = request.form.get('parts_used')
    
    if rep.status == 'Delivered':
        rep.delivery_date = date.today()
        # Log device delivery payment inside General Ledger income streams
        # Recorded via Profit & Loss dynamically from routes
        
    db.session.commit()
    log_activity("Update Repair Status", f"Updated repair status to {rep.status} for ticket {rep.repair_no}")
    flash(f"Repair Job status updated successfully!", "success")
    return redirect(url_for('main.mobile_repair'))

@bp.route('/mobile-repair/invoice/<int:id>')
@login_required
def repair_invoice_pdf(id):
    rep = MobileRepair.query.get_or_404(id)
    setting = SystemSetting.query.first()
    buffer = pdf_generator.generate_repair_invoice(rep, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"Repair_Invoice_{rep.repair_no}.pdf")

# ----------------------------------------------------
# SYSTEM-WIDE CENTRAL PRINTABLE REPORT VIEWER
# ----------------------------------------------------
@bp.route('/reports/export/<string:module>')
@login_required
def print_general_report(module):
    setting = SystemSetting.query.first()
    headers = []
    data = []
    title = f"{module.replace('_', ' ').capitalize()} Report"
    
    if module == 'students':
        headers = ["Student ID", "Full Name", "CNIC", "Phone", "Course", "Status"]
        rows = Student.query.all()
        for r in rows:
            data.append([r.student_id_str, r.name, r.cnic, r.phone, r.course.name if r.course else 'N/A', r.status])
            
    elif module == 'staff':
        headers = ["Emp ID", "Full Name", "CNIC", "Phone", "Designation", "Salary"]
        rows = Staff.query.all()
        for r in rows:
            data.append([r.employee_id_str, r.full_name, r.cnic, r.phone, r.designation, f"{r.salary:,.0f} {setting.currency}"])
            
    elif module == 'fee_collections':
        headers = ["Receipt No", "Student Name", "Date Paid", "Paid Amount", "Remaining Balance"]
        rows = FeePayment.query.all()
        for r in rows:
            data.append([r.receipt_no, r.student.name if r.student else 'N/A', str(r.date_paid), f"{r.total_paid:,.0f} {setting.currency}", f"{r.remaining_due:,.0f} {setting.currency}"])
            
    elif module == 'inventory_equipment':
        headers = ["Item Code", "Item Name", "Department", "Qty in Stock", "Status"]
        rows = InventoryItem.query.all()
        for r in rows:
            data.append([r.code, r.name, r.department, r.quantity, r.status])
            
    elif module == 'mobile_repairs':
        headers = ["Ticket No", "Customer", "Phone", "Device Model", "Final Cost", "Status"]
        rows = MobileRepair.query.all()
        for r in rows:
            data.append([r.repair_no, r.customer_name, r.phone, f"{r.brand} {r.model}", f"{r.final_cost:,.0f} {setting.currency}", r.status])
            
    else:
        # Fallback basic
        headers = ["Audit Action", "User Details", "Timestamp"]
        rows = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(20).all()
        for r in rows:
            data.append([r.action, r.username, str(r.timestamp)])
            
    buffer = pdf_generator.generate_report_pdf(title, headers, data, setting)
    return send_file(buffer, mimetype='application/pdf', as_attachment=False, download_name=f"Report_{module}.pdf")
