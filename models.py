from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from database import db

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False, index=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # Super Admin, Accountant, Receptionist, Teacher
    full_name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(50), nullable=True)
    profile_pic = db.Column(db.String(200), nullable=True, default='default_user.png')
    last_login = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Active')  # Active, Inactive
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class SystemSetting(db.Model):
    __tablename__ = 'system_settings'
    id = db.Column(db.Integer, primary_key=True)
    institute_name = db.Column(db.String(200), nullable=False, default='Hamkar Spinghar Technical & Vocational Training Center')
    institute_logo = db.Column(db.String(200), nullable=True, default='logo.png')
    address = db.Column(db.Text, nullable=True, default='Kabul, Afghanistan')
    phone = db.Column(db.String(100), nullable=True, default='+93 700 000 000')
    email = db.Column(db.String(100), nullable=True, default='info@hamkarspinghar.edu.af')
    website = db.Column(db.String(100), nullable=True, default='www.hamkarspinghar.edu.af')
    session_year = db.Column(db.String(50), nullable=True, default='2026')
    currency = db.Column(db.String(20), nullable=True, default='AFN')
    theme = db.Column(db.String(20), nullable=True, default='light')


class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    courses = db.relationship('Course', backref='department', lazy=True, cascade="all, delete-orphan")


class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='CASCADE'), nullable=False)
    duration_months = db.Column(db.Integer, nullable=False, default=3)
    theory_hours = db.Column(db.Integer, nullable=True, default=0)
    practical_hours = db.Column(db.Integer, nullable=True, default=0)
    instructor_id = db.Column(db.Integer, db.ForeignKey('staff.id', ondelete='SET NULL'), nullable=True)
    course_fee = db.Column(db.Float, nullable=False, default=0.0)
    admission_fee = db.Column(db.Float, nullable=False, default=0.0)
    monthly_fee = db.Column(db.Float, nullable=False, default=0.0)
    lab_fee = db.Column(db.Float, nullable=False, default=0.0)
    exam_fee = db.Column(db.Float, nullable=False, default=0.0)
    certificate_fee = db.Column(db.Float, nullable=False, default=0.0)
    max_discount = db.Column(db.Float, nullable=True, default=0.0)
    course_outline = db.Column(db.Text, nullable=True)
    books = db.Column(db.Text, nullable=True)
    practical_lab = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Active')  # Active, Inactive, Completed

    batches = db.relationship('Batch', backref='course', lazy=True, cascade="all, delete-orphan")
    students = db.relationship('Student', backref='course', lazy=True)


class Batch(db.Model):
    __tablename__ = 'batches'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    shift = db.Column(db.String(50), nullable=False)  # Morning, Evening, Weekend
    teacher_id = db.Column(db.Integer, db.ForeignKey('staff.id', ondelete='SET NULL'), nullable=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False)
    room = db.Column(db.String(50), nullable=True)
    max_students = db.Column(db.Integer, nullable=False, default=30)
    current_students = db.Column(db.Integer, nullable=False, default=0)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Active')  # Active, Inactive, Completed

    students = db.relationship('Student', backref='batch', lazy=True)


class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    student_id_str = db.Column(db.String(50), unique=True, nullable=False, index=True) # E.g., HS-2026-0001
    admission_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    photo = db.Column(db.String(200), nullable=True, default='default_student.png')
    name = db.Column(db.String(150), nullable=False, index=True)
    father_name = db.Column(db.String(150), nullable=False)
    grand_father_name = db.Column(db.String(150), nullable=True)
    cnic = db.Column(db.String(50), nullable=False, index=True)  # CNIC / Tazkira / B-Form
    dob = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(20), nullable=True)
    blood_group = db.Column(db.String(20), nullable=True)
    nationality = db.Column(db.String(50), nullable=True, default='Afghan')
    phone = db.Column(db.String(50), nullable=False, index=True)
    whatsapp = db.Column(db.String(50), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    current_address = db.Column(db.Text, nullable=True)
    permanent_address = db.Column(db.Text, nullable=True)
    guardian_name = db.Column(db.String(150), nullable=True)
    guardian_phone = db.Column(db.String(50), nullable=True)
    emergency_contact = db.Column(db.String(50), nullable=True)
    qualification = db.Column(db.String(100), nullable=True)
    previous_institute = db.Column(db.String(150), nullable=True)
    admission_date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    completion_date = db.Column(db.Date, nullable=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'), nullable=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='SET NULL'), nullable=True)
    batch_id = db.Column(db.Integer, db.ForeignKey('batches.id', ondelete='SET NULL'), nullable=True)
    shift = db.Column(db.String(50), nullable=True)
    roll_number = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(50), nullable=False, default='Active')  # Active, Completed, Dropped, Suspended, Transferred

    # Relationships
    payments = db.relationship('FeePayment', backref='student', lazy=True, cascade="all, delete-orphan")
    exam_results = db.relationship('ExamResult', backref='student', lazy=True, cascade="all, delete-orphan")
    certificates = db.relationship('Certificate', backref='student', lazy=True, cascade="all, delete-orphan")
    discounts = db.relationship('DiscountApproval', backref='student', lazy=True, cascade="all, delete-orphan")


class Staff(db.Model):
    __tablename__ = 'staff'
    id = db.Column(db.Integer, primary_key=True)
    employee_id_str = db.Column(db.String(50), unique=True, nullable=False, index=True) # E.g., HSE-0001
    photo = db.Column(db.String(200), nullable=True, default='default_staff.png')
    full_name = db.Column(db.String(150), nullable=False, index=True)
    cnic = db.Column(db.String(50), nullable=False, unique=True, index=True)
    phone = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), nullable=True)
    address = db.Column(db.Text, nullable=True)
    qualification = db.Column(db.String(150), nullable=True)
    experience = db.Column(db.String(150), nullable=True)
    joining_date = db.Column(db.Date, nullable=False)
    salary = db.Column(db.Float, nullable=False, default=0.0)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'), nullable=True)
    designation = db.Column(db.String(100), nullable=False)  # Teacher, Receptionist, Accountant, Lab Assistant, Store Keeper, Office Staff, Security Guard, Cleaner, HR
    status = db.Column(db.String(20), nullable=False, default='Active')  # Active, Inactive, Terminated

    courses = db.relationship('Course', backref='instructor', lazy=True)
    batches = db.relationship('Batch', backref='teacher', lazy=True)
    salaries = db.relationship('SalaryPayment', backref='staff', lazy=True, cascade="all, delete-orphan")


class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True)
    user_type = db.Column(db.String(50), nullable=False)  # Student, Teacher, Staff
    target_id = db.Column(db.Integer, nullable=False, index=True)  # Student.id or Staff.id
    status = db.Column(db.String(50), nullable=False)  # Present, Absent, Late, Leave, Half Day
    remarks = db.Column(db.String(200), nullable=True)
    created_by = db.Column(db.String(100), nullable=True)


class ExamResult(db.Model):
    __tablename__ = 'exam_results'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False)
    batch_id = db.Column(db.Integer, db.ForeignKey('batches.id', ondelete='CASCADE'), nullable=False)
    exam_name = db.Column(db.String(100), nullable=False)  # Final Exam, Mid Exam, Assignment, Quiz
    theory_marks = db.Column(db.Float, nullable=False, default=0.0)
    practical_marks = db.Column(db.Float, nullable=False, default=0.0)
    assignment_marks = db.Column(db.Float, nullable=False, default=0.0)
    quiz_marks = db.Column(db.Float, nullable=False, default=0.0)
    total_marks = db.Column(db.Float, nullable=False, default=0.0)
    grade = db.Column(db.String(10), nullable=True)
    position = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Passed')  # Passed, Failed
    date = db.Column(db.Date, default=datetime.utcnow)
    created_by = db.Column(db.String(100), nullable=True)


class Certificate(db.Model):
    __tablename__ = 'certificates'
    id = db.Column(db.Integer, primary_key=True)
    certificate_number = db.Column(db.String(100), unique=True, nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='CASCADE'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False)
    date_issued = db.Column(db.Date, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default='Original')  # Original, Duplicate
    history = db.Column(db.Text, nullable=True)  # Audit info
    created_by = db.Column(db.String(100), nullable=True)


class FeePayment(db.Model):
    __tablename__ = 'fee_payments'
    id = db.Column(db.Integer, primary_key=True)
    receipt_no = db.Column(db.String(100), unique=True, nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False)
    date_paid = db.Column(db.Date, default=datetime.utcnow, index=True)
    admission_fee_paid = db.Column(db.Float, default=0.0)
    monthly_fee_paid = db.Column(db.Float, default=0.0)
    lab_fee_paid = db.Column(db.Float, default=0.0)
    exam_fee_paid = db.Column(db.Float, default=0.0)
    certificate_fee_paid = db.Column(db.Float, default=0.0)
    library_fee_paid = db.Column(db.Float, default=0.0)
    registration_fee_paid = db.Column(db.Float, default=0.0)
    other_charges_paid = db.Column(db.Float, default=0.0)
    scholarship_applied = db.Column(db.Float, default=0.0)
    discount_applied = db.Column(db.Float, default=0.0)
    fine_applied = db.Column(db.Float, default=0.0)
    total_paid = db.Column(db.Float, nullable=False, default=0.0)
    payment_mode = db.Column(db.String(50), default='Cash')  # Cash, Bank Transfer, Cheque
    status = db.Column(db.String(50), default='Paid')  # Paid, Partial, Unpaid
    remaining_due = db.Column(db.Float, default=0.0)
    remarks = db.Column(db.String(200), nullable=True)
    created_by = db.Column(db.String(100), nullable=True)


class DiscountApproval(db.Model):
    __tablename__ = 'discount_approvals'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id', ondelete='CASCADE'), nullable=False)
    discount_type = db.Column(db.String(100), nullable=False)  # Need-Based, Merit-Based, Special, Employee Child
    discount_type_unit = db.Column(db.String(50), nullable=False)  # Percentage, Fixed
    discount_value = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(50), nullable=False, default='Pending')  # Pending, Approved, Rejected
    approved_by = db.Column(db.String(150), nullable=True)
    approved_date = db.Column(db.Date, nullable=True)
    history = db.Column(db.Text, nullable=True)


class Expense(db.Model):
    __tablename__ = 'expenses'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, default=datetime.utcnow, index=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100), nullable=False)  # Salary, Rent, Utilities, Lab, Stationary, Marketing, Other
    amount = db.Column(db.Float, nullable=False, default=0.0)
    payment_mode = db.Column(db.String(50), default='Cash')
    voucher_no = db.Column(db.String(100), nullable=True, index=True)
    description = db.Column(db.Text, nullable=True)
    created_by = db.Column(db.String(100), nullable=True)


class SalaryPayment(db.Model):
    __tablename__ = 'salary_payments'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, default=datetime.utcnow, index=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.id', ondelete='CASCADE'), nullable=False)
    base_salary = db.Column(db.Float, nullable=False, default=0.0)
    allowances = db.Column(db.Float, default=0.0)
    bonus = db.Column(db.Float, default=0.0)
    deductions = db.Column(db.Float, default=0.0)
    overtime = db.Column(db.Float, default=0.0)
    total_paid = db.Column(db.Float, nullable=False, default=0.0)
    month = db.Column(db.String(50), nullable=False)
    year = db.Column(db.String(50), nullable=False)
    payment_mode = db.Column(db.String(50), default='Cash')
    salary_slip_no = db.Column(db.String(100), unique=True, nullable=False, index=True)
    remarks = db.Column(db.String(200), nullable=True)
    created_by = db.Column(db.String(100), nullable=True)


class InventoryItem(db.Model):
    __tablename__ = 'inventory_items'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    department = db.Column(db.String(100), nullable=False)  # Electrical, Solar, Computer, Network, Mobile, Furniture, Office, Stationary, Lab, General
    code = db.Column(db.String(100), unique=True, nullable=False, index=True)
    category = db.Column(db.String(100), nullable=True)
    sku = db.Column(db.String(100), nullable=True)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    minimum_stock = db.Column(db.Integer, nullable=False, default=5)
    supplier_name = db.Column(db.String(150), nullable=True)
    supplier_phone = db.Column(db.String(50), nullable=True)
    location = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(50), default='In Stock')  # In Stock, Low Stock, Out of Stock


class InventoryTransaction(db.Model):
    __tablename__ = 'inventory_transactions'
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('inventory_items.id', ondelete='CASCADE'), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow)
    type = db.Column(db.String(50), nullable=False)  # Stock In, Stock Out, Issue, Return
    quantity = db.Column(db.Integer, nullable=False)
    target_user_type = db.Column(db.String(50), nullable=True)  # Student / Staff
    target_user_id = db.Column(db.Integer, nullable=True)
    authorized_by = db.Column(db.String(150), nullable=True)
    remarks = db.Column(db.String(200), nullable=True)

    item = db.relationship('InventoryItem', backref=db.backref('transactions', cascade="all, delete-orphan"))


class LibraryBook(db.Model):
    __tablename__ = 'library_books'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    code_isbn = db.Column(db.String(100), unique=True, nullable=False, index=True)
    category = db.Column(db.String(100), nullable=True)
    author = db.Column(db.String(150), nullable=False, index=True)
    publisher = db.Column(db.String(150), nullable=True)
    total_copies = db.Column(db.Integer, nullable=False, default=1)
    available_copies = db.Column(db.Integer, nullable=False, default=1)
    location = db.Column(db.String(100), nullable=True)


class LibraryLoan(db.Model):
    __tablename__ = 'library_loans'
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('library_books.id', ondelete='CASCADE'), nullable=False)
    user_type = db.Column(db.String(50), nullable=False)  # Student / Staff
    user_id = db.Column(db.Integer, nullable=False)  # ID of Student or Staff
    issue_date = db.Column(db.Date, default=datetime.utcnow)
    due_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date, nullable=True)
    fine_amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(50), default='Issued')  # Issued, Returned, Overdue

    book = db.relationship('LibraryBook', backref=db.backref('loans', cascade="all, delete-orphan"))


class MobileRepair(db.Model):
    __tablename__ = 'mobile_repairs'
    id = db.Column(db.Integer, primary_key=True)
    repair_no = db.Column(db.String(100), unique=True, nullable=False, index=True)
    customer_name = db.Column(db.String(150), nullable=False, index=True)
    phone = db.Column(db.String(50), nullable=False, index=True)
    brand = db.Column(db.String(100), nullable=False)
    model = db.Column(db.String(100), nullable=False)
    imei = db.Column(db.String(100), nullable=True)
    accessories = db.Column(db.String(200), nullable=True)
    problem = db.Column(db.Text, nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey('staff.id', ondelete='SET NULL'), nullable=True)
    estimated_cost = db.Column(db.Float, default=0.0)
    final_cost = db.Column(db.Float, default=0.0)
    parts_used = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default='Pending')  # Pending, In Progress, Completed, Delivered
    delivery_date = db.Column(db.Date, nullable=True)
    warranty_months = db.Column(db.Integer, default=0)
    invoice_path = db.Column(db.String(250), nullable=True)
    created_by = db.Column(db.String(100), nullable=True)


class ActivityLog(db.Model):
    __tablename__ = 'activity_logs'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=True)
    username = db.Column(db.String(150), nullable=True)
    ip_address = db.Column(db.String(50), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
