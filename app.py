import os
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from dotenv import load_dotenv
import bcrypt
from datetime import datetime, timedelta
from functools import wraps

load_dotenv()

app = Flask(__name__)
app.config.from_object(f"config.{os.getenv('FLASK_ENV', 'development').capitalize()}Config")

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# ==================== MODELS ====================

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    level = db.Column(db.Integer, nullable=True)
    student_id = db.Column(db.String(50), unique=True, nullable=False)
    timezone = db.Column(db.String(50), default='UTC')
    phone = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

class Teacher(db.Model):
    __tablename__ = 'teachers'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

class Admin(db.Model):
    __tablename__ = 'admins'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

class Class(db.Model):
    __tablename__ = 'classes'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    level = db.Column(db.Integer, nullable=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=True)
    day_of_week = db.Column(db.Integer, nullable=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    max_students = db.Column(db.Integer, default=8)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class StudentSchedule(db.Model):
    __tablename__ = 'student_schedules'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    recurring = db.Column(db.Boolean, default=True)
    start_date = db.Column(db.Date, default=datetime.utcnow().date())
    end_date = db.Column(db.Date)
    status = db.Column(db.String(50), default='active')
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    class_rel = db.relationship('Class', backref='schedules')

class Update(db.Model):
    __tablename__ = 'updates'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text, nullable=False)
    level = db.Column(db.Integer, nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('admins.id'), nullable=True)
    is_published = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# ==================== DECORATORS ====================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== ROUTES ====================

@app.route('/')
def landing():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        email = data.get('email')
        password = data.get('password')

        student = Student.query.filter_by(email=email).first()
        
        if student and student.check_password(password) and student.is_active:
            session['user_id'] = student.id
            session['user_name'] = student.full_name
            session['user_level'] = student.level
            return jsonify({'success': True, 'redirect': url_for('dashboard')})
        
        return jsonify({'success': False, 'message': 'Invalid email or password'}), 401

    return render_template('login.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        email = data.get('email')
        password = data.get('password')

        admin = Admin.query.filter_by(email=email).first()
        
        if admin and admin.check_password(password) and admin.is_active:
            session['admin_id'] = admin.id
            session['admin_name'] = admin.full_name
            return jsonify({'success': True, 'redirect': url_for('admin_dashboard')})
        
        return jsonify({'success': False, 'message': 'Invalid email or password'}), 401

    return render_template('admin_login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    student_id = session.get('user_id')
    student = Student.query.get(student_id)
    
    # Get student's schedules with class details
    schedules = db.session.query(StudentSchedule, Class).join(Class).filter(
        StudentSchedule.student_id == student_id,
        StudentSchedule.status == 'active'
    ).all()
    
    # Get course updates for the student's level
    updates = Update.query.filter(
        (Update.level == student.level) | (Update.level == None),
        Update.is_published == True
    ).order_by(Update.created_at.desc()).limit(5).all()
    
    # Prepare upcoming classes
    upcoming_classes = []
    for schedule, class_obj in schedules:
        upcoming_classes.append({
            'class_name': class_obj.name,
            'level': class_obj.level,
            'day': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][class_obj.day_of_week],
            'start_time': class_obj.start_time.strftime('%H:%M'),
            'end_time': class_obj.end_time.strftime('%H:%M'),
            'teacher': 'TBD'
        })
    
    return render_template('dashboard.html', 
                         student=student,
                         upcoming_classes=upcoming_classes,
                         updates=updates)

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    admin_id = session.get('admin_id')
    
    total_students = Student.query.filter_by(is_active=True).count()
    total_classes = Class.query.filter_by(is_active=True).count()
    total_schedules = StudentSchedule.query.filter_by(status='active').count()
    
    recent_updates = Update.query.order_by(Update.created_at.desc()).limit(5).all()
    
    return render_template('admin_dashboard.html',
                         total_students=total_students,
                         total_classes=total_classes,
                         total_schedules=total_schedules,
                         recent_updates=recent_updates)

@app.route('/admin/students')
@admin_required
def admin_students():
    students = Student.query.order_by(Student.created_at.desc()).all()
    return render_template('admin_students.html', students=students)

@app.route('/admin/student/add', methods=['POST'])
@admin_required
def add_student():
    data = request.get_json()
    
    if Student.query.filter_by(email=data.get('email')).first():
        return jsonify({'success': False, 'message': 'Email already exists'}), 400
    
    student = Student(
        email=data.get('email'),
        full_name=data.get('full_name'),
        level=int(data.get('level')),
        student_id=data.get('student_id'),
        phone=data.get('phone')
    )
    student.set_password(data.get('password'))
    
    db.session.add(student)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Student added successfully', 'student_id': student.id})

@app.route('/admin/updates/add', methods=['POST'])
@admin_required
def add_update():
    data = request.get_json()
    admin_id = session.get('admin_id')
    
    update = Update(
        title=data.get('title'),
        content=data.get('content'),
        level=int(data.get('level')) if data.get('level') else None,
        created_by=admin_id,
        is_published=True
    )
    
    db.session.add(update)
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Update posted successfully', 'update_id': update.id})

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('landing'))

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

# ==================== CLI COMMANDS ====================

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'Student': Student, 'Teacher': Teacher, 'Admin': Admin, 'Class': Class}

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
