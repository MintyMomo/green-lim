from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import uuid
import json
import csv
import io
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
import random
import string

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///lab_test_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Load test panels from JSON
with open('All Panels json.json', 'r') as f:
    TEST_PANELS = json.load(f)['metric_list']

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='lab_user')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    farm_name = db.Column(db.String(200), nullable=False)
    address = db.Column(db.Text, nullable=False)
    phone = db.Column(db.String(50), nullable=False)
    license_number = db.Column(db.String(50), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    orders = db.relationship('Order', backref='client', lazy=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(50), unique=True, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')
    samples = db.relationship('Sample', backref='order', lazy=True, cascade='all, delete-orphan')

class Sample(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sample_id = db.Column(db.String(100), unique=True, nullable=False)
    inventory_external_identifier = db.Column(db.String(100), nullable=False)
    sample_name = db.Column(db.String(200), nullable=False)
    sample_type = db.Column(db.String(100), nullable=False)
    sample_date = db.Column(db.Date, nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    test_results = db.relationship('TestResult', backref='sample', lazy=True, cascade='all, delete-orphan')

class TestResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sample_id = db.Column(db.Integer, db.ForeignKey('sample.id'), nullable=False)
    test_name = db.Column(db.String(200), nullable=False)
    test_type = db.Column(db.String(100), nullable=False)
    test_value = db.Column(db.String(50))
    test_status = db.Column(db.String(20), default='PASS')
    test_date = db.Column(db.Date, default=date.today)
    external_identifier = db.Column(db.String(100))
    loq_value = db.Column(db.String(20))
    unit = db.Column(db.String(20))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    return render_template('dashboard.html', orders=orders)

@app.route('/clients')
@login_required
def clients():
    clients = Client.query.order_by(Client.farm_name).all()
    return render_template('clients.html', clients=clients)

@app.route('/clients/add', methods=['GET', 'POST'])
@login_required
def add_client():
    if request.method == 'POST':
        client = Client(
            farm_name=request.form['farm_name'],
            address=request.form['address'],
            phone=request.form['phone'],
            license_number=request.form['license_number']
        )
        db.session.add(client)
        db.session.commit()
        flash('Client added successfully')
        return redirect(url_for('clients'))
    
    return render_template('add_client.html')

@app.route('/clients/edit/<int:client_id>', methods=['GET', 'POST'])
@login_required
def edit_client(client_id):
    client = Client.query.get_or_404(client_id)
    
    if request.method == 'POST':
        client.farm_name = request.form['farm_name']
        client.address = request.form['address']
        client.phone = request.form['phone']
        client.license_number = request.form['license_number']
        client.updated_at = datetime.utcnow()
        db.session.commit()
        flash('Client updated successfully')
        return redirect(url_for('clients'))
    
    return render_template('edit_client.html', client=client)

@app.route('/orders/new', methods=['GET', 'POST'])
@login_required
def new_order():
    if request.method == 'POST':
        # Generate order number
        order_number = f"ORD-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
        
        order = Order(
            order_number=order_number,
            client_id=request.form['client_id']
        )
        db.session.add(order)
        db.session.commit()
        
        return redirect(url_for('edit_order', order_id=order.id))
    
    clients = Client.query.all()
    return render_template('new_order.html', clients=clients)

@app.route('/orders/<int:order_id>/edit')
@login_required
def edit_order(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template('edit_order.html', order=order, test_panels=TEST_PANELS)

@app.route('/orders/<int:order_id>/add_sample', methods=['POST'])
@login_required
def add_sample(order_id):
    order = Order.query.get_or_404(order_id)
    
    # Generate sample ID
    sample_id = f"SA-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    inventory_id = f"{order.client.license_number}{str(uuid.uuid4())[:12].upper()}"
    
    sample = Sample(
        sample_id=sample_id,
        inventory_external_identifier=inventory_id,
        sample_name=request.form['sample_name'],
        sample_type=request.form['sample_type'],
        sample_date=datetime.strptime(request.form['sample_date'], '%Y-%m-%d').date(),
        order_id=order.id
    )
    db.session.add(sample)
    db.session.commit()
    
    return redirect(url_for('edit_order', order_id=order.id))

@app.route('/samples/<int:sample_id>/set_tests', methods=['GET', 'POST'])
@login_required
def set_sample_tests(sample_id):
    sample = Sample.query.get_or_404(sample_id)
    
    if request.method == 'POST':
        # Clear existing test results
        TestResult.query.filter_by(sample_id=sample.id).delete()
        
        # Add new test results based on selected panels
        selected_panels = request.form.getlist('test_panels')
        
        for panel_name in selected_panels:
            panel = next((p for p in TEST_PANELS if p['test_type'] == panel_name), None)
            if panel:
                for metric in panel['metrics']:
                    test_result = TestResult(
                        sample_id=sample.id,
                        test_name=metric['name'],
                        test_type=panel['test_type'],
                        loq_value=get_loq_value(metric['name'], panel['test_type']),
                        unit=get_unit(metric['name'], panel['test_type'])
                    )
                    db.session.add(test_result)
        
        db.session.commit()
        flash('Test panels updated successfully')
        return redirect(url_for('edit_order', order_id=sample.order.id))
    
    return render_template('set_tests.html', sample=sample, test_panels=TEST_PANELS)

@app.route('/samples/<int:sample_id>/edit_results', methods=['GET', 'POST'])
@login_required
def edit_sample_results(sample_id):
    sample = Sample.query.get_or_404(sample_id)
    
    if request.method == 'POST':
        for test_result in sample.test_results:
            test_value = request.form.get(f'value_{test_result.id}')
            test_status = request.form.get(f'status_{test_result.id}')
            
            if test_value:
                test_result.test_value = test_value
                test_result.test_status = test_status
            else:
                # Use default LOQ value
                test_result.test_value = f"<{test_result.loq_value}"
                test_result.test_status = 'PASS'
            
            # Generate external identifier
            test_result.external_identifier = generate_external_identifier(sample.inventory_external_identifier, test_result.id)
        
        db.session.commit()
        flash('Test results updated successfully')
        return redirect(url_for('edit_order', order_id=sample.order.id))
    
    return render_template('edit_results.html', sample=sample)

# Utility functions
def get_loq_value(test_name, test_type):
    loq_values = {
        'cannabinoids': '0.1',
        'microbial assay': '100',
        'mycotoxin assay': '0.5',
        'solvent': '0.5',
        'pesticide assay': '0.01',
        'heavy metal assay': '0.30'
    }
    return loq_values.get(test_type, '<0.1')

def get_unit(test_name, test_type):
    units = {
        'cannabinoids': 'mg/g',
        'microbial assay': 'CFU/g',
        'mycotoxin assay': 'ug/g',
        'solvent': 'ppm',
        'pesticide assay': 'ug/g',
        'heavy metal assay': 'ug/g'
    }
    return units.get(test_type, 'mg/g')

def generate_external_identifier(inventory_id, test_id):
    return f"LR.GGL.{inventory_id}.{str(test_id).zfill(3)}"

def create_sample_json(sample):
    """Create JSON structure for a sample based on the template"""
    sample_json = {
        "document_name": "WCIA Lab Result Schema",
        "document_schema_version": "1.3.0",
        "lab_name": "Green Grower Labs",
        "lab_ubi_license": "603400231",
        "lab_ccrs_license": "3242088918",
        "labresult_id": sample.sample_id,
        "coa": f"https://your-domain.com/coa/{sample.sample_id}",
        "sample": {
            "id": sample.inventory_external_identifier,
            "sample_source_id": sample.sample_id
        },
        "status": "pass",
        "metric_list": []
    }
    
    # Group test results by type
    results_by_type = {}
    for result in sample.test_results:
        if result.test_type not in results_by_type:
            results_by_type[result.test_type] = []
        results_by_type[result.test_type].append(result)
    
    # Create metric list
    for test_type, results in results_by_type.items():
        metrics = []
        for result in results:
            metric = {
                "id": str(result.id),
                "name": result.test_name,
                "analyte_type": result.test_type,
                "qom": result.test_value,
                "uom": result.unit,
                "status": result.test_status.lower()
            }
            metrics.append(metric)
        
        sample_json["metric_list"].append({
            "test_type": test_type,
            "metrics": metrics
        })
    
    return sample_json

def create_sample_csv(sample):
    """Create CSV data for state traceability reporting"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    header = ['LicenseNumber', 'InventoryExternalIdentifier', 'LabLicenseNumber', 
              'LabTestStatus', 'TestName', 'TestDate', 'TestValue', 
              'ExternalIdentifier', 'CreatedBy', 'CreatedDate', 
              'UpdatedBy', 'UpdatedDate', 'Operation']
    writer.writerow(header)
    
    # Write test results
    for i, result in enumerate(sample.test_results):
        row = [
            sample.order.client.license_number,
            sample.inventory_external_identifier,
            '3242088918',
            result.test_status,
            result.test_name,
            sample.sample_date.strftime('%m/%d/%Y'),
            result.test_value,
            result.external_identifier,
            'GGL',
            datetime.now().strftime('%m/%d/%Y'),
            '',
            '',
            'INSERT'
        ]
        writer.writerow(row)
    
    return output.getvalue()

def create_coa_pdf(sample):
    """Create COA PDF for a sample"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    
    # Container for the 'Flowable' objects
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title = Paragraph("Certificate of Analysis", styles['Title'])
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    # Lab Information
    lab_info = [
        ["Green Grower Labs", f"Laboratory license: #0012"],
        ["124 E. Rowan Spokane, WA", "(509) 981-2266"],
        ["www.greengrowerlabs.com", ""]
    ]
    
    lab_table = Table(lab_info)
    lab_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
    ]))
    elements.append(lab_table)
    elements.append(Spacer(1, 12))
    
    # Source Information
    elements.append(Paragraph("Source Information", styles['Heading2']))
    source_data = [
        ["Client:", sample.order.client.farm_name],
        ["License:", sample.order.client.license_number],
        ["Address:", sample.order.client.address],
        ["Phone:", sample.order.client.phone],
        ["Sample Name:", sample.sample_name],
        ["Sample ID:", sample.sample_id],
        ["Inventory ID:", sample.inventory_external_identifier],
        ["Sample Type:", sample.sample_type],
        ["Sample Date:", sample.sample_date.strftime('%m/%d/%Y')],
    ]
    
    source_table = Table(source_data, colWidths=[2*inch, 4*inch])
    source_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(source_table)
    elements.append(Spacer(1, 12))
    
    # Test Results
    elements.append(Paragraph("Test Results", styles['Heading2']))
    
    # Group by test type
    results_by_type = {}
    for result in sample.test_results:
        if result.test_type not in results_by_type:
            results_by_type[result.test_type] = []
        results_by_type[result.test_type].append(result)
    
    for test_type, results in results_by_type.items():
        elements.append(Paragraph(test_type.title(), styles['Heading3']))
        
        test_data = [["Test Name", "Result", "Unit", "Status"]]
        for result in results:
            test_data.append([result.test_name, result.test_value, result.unit, result.test_status])
        
        test_table = Table(test_data, colWidths=[2.5*inch, 1.5*inch, 1*inch, 1*inch])
        test_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(test_table)
        elements.append(Spacer(1, 12))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer

# Export routes
@app.route('/samples/<int:sample_id>/download/json')
@login_required
def download_sample_json(sample_id):
    sample = Sample.query.get_or_404(sample_id)
    sample_json = create_sample_json(sample)
    
    # Save JSON file
    json_file = f"exports/{sample.sample_id}.json"
    os.makedirs('exports', exist_ok=True)
    with open(json_file, 'w') as f:
        json.dump(sample_json, f, indent=2)
    
    return jsonify({
        'download_url': f"/download/file/{sample.sample_id}.json",
        'sample_id': sample.sample_id
    })

@app.route('/samples/<int:sample_id>/download/csv')
@login_required
def download_sample_csv(sample_id):
    sample = Sample.query.get_or_404(sample_id)
    csv_data = create_sample_csv(sample)
    
    # Save CSV file
    csv_file = f"exports/{sample.sample_id}_traceability.csv"
    os.makedirs('exports', exist_ok=True)
    with open(csv_file, 'w', newline='') as f:
        f.write(csv_data)
    
    return jsonify({
        'download_url': f"/download/file/{sample.sample_id}_traceability.csv",
        'sample_id': sample.sample_id
    })

@app.route('/samples/<int:sample_id>/download/coa')
@login_required
def download_sample_coa(sample_id):
    sample = Sample.query.get_or_404(sample_id)
    pdf_buffer = create_coa_pdf(sample)
    
    # Save PDF file
    pdf_file = f"exports/{sample.sample_id}_COA.pdf"
    os.makedirs('exports', exist_ok=True)
    with open(pdf_file, 'wb') as f:
        f.write(pdf_buffer.getvalue())
    
    return jsonify({
        'download_url': f"/download/file/{sample.sample_id}_COA.pdf",
        'sample_id': sample.sample_id
    })

@app.route('/download/file/<filename>')
def download_file(filename):
    return send_file(f'exports/{filename}', as_attachment=True)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create default user
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
    
    app.run(debug=True, host='0.0.0.0', port=8050)