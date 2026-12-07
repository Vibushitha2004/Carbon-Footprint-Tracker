import os
import json
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from io import BytesIO
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

app = Flask(__name__)
app.secret_key = os.environ.get('SESSION_SECRET', 'dev-secret-key-change-in-production')
CORS(app)

DATABASE = 'carbon_tracker.db'

# Load emission factors
with open('emission_factors.json', 'r') as f:
    EMISSION_FACTORS = json.load(f)

# Database helper functions
def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    db.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        is_admin INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    db.execute('''CREATE TABLE IF NOT EXISTS activities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        subtype TEXT NOT NULL,
        value REAL NOT NULL,
        co2 REAL NOT NULL,
        date DATE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )''')
    
    db.commit()
    db.close()

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Calculate CO2 emissions
def calculate_co2(category, subtype, value):
    if category in EMISSION_FACTORS and subtype in EMISSION_FACTORS[category]:
        factor = EMISSION_FACTORS[category][subtype]
        return round(value * factor, 3)
    return 0.0

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if not username or not email or not password:
            return jsonify({'success': False, 'message': 'All fields are required'}), 400
        
        db = get_db()
        try:
            hashed_password = generate_password_hash(password)
            db.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                      (username, email, hashed_password))
            db.commit()
            
            user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            
            if request.is_json:
                return jsonify({'success': True, 'message': 'Account created successfully'})
            return redirect(url_for('dashboard'))
        except sqlite3.IntegrityError:
            return jsonify({'success': False, 'message': 'Username or email already exists'}), 400
        finally:
            db.close()
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        username = data.get('username')
        password = data.get('password')
        
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        db.close()
        
        if user and password and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            
            if request.is_json:
                return jsonify({'success': True, 'message': 'Login successful'})
            return redirect(url_for('dashboard'))
        
        return jsonify({'success': False, 'message': 'Invalid username or password'}), 401
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', username=session.get('username'))

@app.route('/api/dashboard_data')
@login_required
def dashboard_data():
    user_id = session.get('user_id')
    db = get_db()
    
    # Get date range (last 30 days by default)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    activities = db.execute(
        'SELECT * FROM activities WHERE user_id = ? AND date >= ? ORDER BY date DESC',
        (user_id, start_date.strftime('%Y-%m-%d'))
    ).fetchall()
    
    # Calculate totals by category
    category_totals = {}
    daily_totals = {}
    total_co2 = 0
    
    for activity in activities:
        category = activity['category']
        date = activity['date']
        co2 = activity['co2']
        
        category_totals[category] = category_totals.get(category, 0) + co2
        daily_totals[date] = daily_totals.get(date, 0) + co2
        total_co2 += co2
    
    # Calculate weekly total
    week_ago = (end_date - timedelta(days=7)).strftime('%Y-%m-%d')
    week_activities = db.execute(
        'SELECT SUM(co2) as total FROM activities WHERE user_id = ? AND date >= ?',
        (user_id, week_ago)
    ).fetchone()
    week_total = week_activities['total'] if week_activities['total'] else 0
    
    # Previous week for comparison
    two_weeks_ago = (end_date - timedelta(days=14)).strftime('%Y-%m-%d')
    prev_week_activities = db.execute(
        'SELECT SUM(co2) as total FROM activities WHERE user_id = ? AND date >= ? AND date < ?',
        (user_id, two_weeks_ago, week_ago)
    ).fetchone()
    prev_week_total = prev_week_activities['total'] if prev_week_activities['total'] else 0
    
    # Calculate improvement percentage
    improvement = 0
    if prev_week_total > 0:
        improvement = round(((prev_week_total - week_total) / prev_week_total) * 100, 1)
    
    # Find biggest source
    biggest_source = max(category_totals.items(), key=lambda x: x[1])[0] if category_totals else 'None'
    
    db.close()
    
    return jsonify({
        'total_co2': round(total_co2, 2),
        'week_total': round(week_total, 2),
        'improvement': improvement,
        'biggest_source': biggest_source.capitalize(),
        'category_totals': {k.capitalize(): round(v, 2) for k, v in category_totals.items()},
        'daily_totals': {k: round(v, 2) for k, v in sorted(daily_totals.items())},
        'global_average': 4500  # kg CO2 per year, ~12.3 kg per day
    })

@app.route('/api/activities')
@login_required
def get_activities():
    user_id = session.get('user_id')
    db = get_db()
    
    activities = db.execute(
        'SELECT * FROM activities WHERE user_id = ? ORDER BY date DESC, id DESC LIMIT 100',
        (user_id,)
    ).fetchall()
    
    db.close()
    
    return jsonify({
        'activities': [dict(row) for row in activities]
    })

@app.route('/api/add_activity', methods=['POST'])
@login_required
def add_activity():
    user_id = session.get('user_id')
    data = request.get_json()
    
    category = data.get('category')
    subtype = data.get('subtype')
    value = float(data.get('value', 0))
    date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    if not category or not subtype or value <= 0:
        return jsonify({'success': False, 'message': 'Invalid input data'}), 400
    
    co2 = calculate_co2(category, subtype, value)
    
    db = get_db()
    cursor = db.execute(
        'INSERT INTO activities (user_id, category, subtype, value, co2, date) VALUES (?, ?, ?, ?, ?, ?)',
        (user_id, category, subtype, value, co2, date)
    )
    db.commit()
    activity_id = cursor.lastrowid
    db.close()
    
    return jsonify({
        'success': True,
        'message': 'Activity added successfully',
        'activity_id': activity_id,
        'co2': co2
    })

@app.route('/api/update_activity/<int:activity_id>', methods=['PUT'])
@login_required
def update_activity(activity_id):
    user_id = session.get('user_id')
    data = request.get_json()
    
    category = data.get('category')
    subtype = data.get('subtype')
    value = float(data.get('value', 0))
    date = data.get('date')
    
    if not category or not subtype or value <= 0:
        return jsonify({'success': False, 'message': 'Invalid input data'}), 400
    
    co2 = calculate_co2(category, subtype, value)
    
    db = get_db()
    db.execute(
        'UPDATE activities SET category = ?, subtype = ?, value = ?, co2 = ?, date = ? WHERE id = ? AND user_id = ?',
        (category, subtype, value, co2, date, activity_id, user_id)
    )
    db.commit()
    db.close()
    
    return jsonify({
        'success': True,
        'message': 'Activity updated successfully',
        'co2': co2
    })

@app.route('/api/delete_activity/<int:activity_id>', methods=['DELETE'])
@login_required
def delete_activity(activity_id):
    user_id = session.get('user_id')
    
    db = get_db()
    db.execute('DELETE FROM activities WHERE id = ? AND user_id = ?', (activity_id, user_id))
    db.commit()
    db.close()
    
    return jsonify({'success': True, 'message': 'Activity deleted successfully'})

@app.route('/api/ai_tips')
@login_required
def ai_tips():
    user_id = session.get('user_id')
    db = get_db()
    
    # Get user's activity breakdown
    activities = db.execute(
        'SELECT category, SUM(co2) as total FROM activities WHERE user_id = ? GROUP BY category ORDER BY total DESC',
        (user_id,)
    ).fetchall()
    
    db.close()
    
    tips = []
    
    # Generate tips based on activity patterns
    if activities:
        top_category = activities[0]['category']
        
        category_tips = {
            'travel': [
                "Consider using public transportation or carpooling to reduce travel emissions.",
                "Switch to electric vehicles or hybrid cars for lower carbon footprint.",
                "For short distances, try walking or cycling instead of driving."
            ],
            'energy': [
                "Switch to LED bulbs to reduce electricity consumption by up to 75%.",
                "Unplug devices when not in use to avoid phantom energy drain.",
                "Consider installing solar panels or switching to renewable energy providers."
            ],
            'food': [
                "Reduce meat consumption - try 'Meatless Mondays' to lower food emissions.",
                "Buy local and seasonal produce to reduce transportation emissions.",
                "Reduce food waste by meal planning and proper food storage."
            ],
            'waste': [
                "Increase recycling and composting to reduce landfill waste.",
                "Avoid single-use plastics by using reusable bags and containers.",
                "Repair and reuse items instead of buying new ones."
            ],
            'water': [
                "Take shorter showers to reduce water heating energy.",
                "Fix leaky faucets to save water and energy.",
                "Install low-flow showerheads and faucet aerators."
            ]
        }
        
        tips = category_tips.get(top_category, [
            "Track your daily activities consistently to identify reduction opportunities.",
            "Set monthly emission reduction goals and monitor your progress.",
            "Share eco-friendly tips with friends and family to multiply the impact."
        ])
    else:
        tips = [
            "Start tracking your daily activities to understand your carbon footprint.",
            "Set realistic goals for reducing emissions in different areas of life.",
            "Every small action counts - begin with one category and expand from there."
        ]
    
    return jsonify({'tips': tips[:3]})

@app.route('/api/report')
@login_required
def generate_report():
    user_id = session.get('user_id')
    username = session.get('username')
    
    db = get_db()
    activities = db.execute(
        'SELECT * FROM activities WHERE user_id = ? ORDER BY date DESC',
        (user_id,)
    ).fetchall()
    
    # Calculate totals
    category_totals = {}
    total_co2 = 0
    
    for activity in activities:
        category = activity['category']
        co2 = activity['co2']
        category_totals[category] = category_totals.get(category, 0) + co2
        total_co2 += co2
    
    db.close()
    
    # Create PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#2ecc71'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    # Title
    elements.append(Paragraph("Carbon Footprint Tracker", title_style))
    elements.append(Paragraph(f"Report for {username}", styles['Heading2']))
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')}", styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Summary
    elements.append(Paragraph("Emission Summary", styles['Heading2']))
    elements.append(Paragraph(f"Total CO₂ Emissions: <b>{round(total_co2, 2)} kg</b>", styles['Normal']))
    elements.append(Spacer(1, 0.2*inch))
    
    # Category breakdown
    if category_totals:
        elements.append(Paragraph("Emissions by Category", styles['Heading3']))
        category_data = [['Category', 'CO₂ (kg)', 'Percentage']]
        for category, total in sorted(category_totals.items(), key=lambda x: x[1], reverse=True):
            percentage = (total / total_co2 * 100) if total_co2 > 0 else 0
            category_data.append([category.capitalize(), f"{round(total, 2)}", f"{round(percentage, 1)}%"])
        
        category_table = Table(category_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
        category_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2ecc71')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(category_table)
        elements.append(Spacer(1, 0.3*inch))
    
    # Recent activities
    elements.append(Paragraph("Recent Activities", styles['Heading3']))
    activity_data = [['Date', 'Category', 'Activity', 'Value', 'CO₂ (kg)']]
    
    for activity in activities[:20]:  # Show last 20 activities
        activity_data.append([
            activity['date'],
            activity['category'].capitalize(),
            activity['subtype'].replace('_', ' ').title(),
            str(activity['value']),
            str(round(activity['co2'], 2))
        ])
    
    activity_table = Table(activity_data, colWidths=[1.2*inch, 1.2*inch, 1.8*inch, 0.8*inch, 1*inch])
    activity_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 8)
    ]))
    elements.append(activity_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Eco tips
    elements.append(Paragraph("Eco-Friendly Tips", styles['Heading3']))
    eco_tips = [
        "🌱 Reduce air travel and opt for trains when possible",
        "🚲 Use public transportation or cycle for short trips",
        "💡 Switch to LED bulbs and renewable energy",
        "🥗 Reduce meat consumption and buy local produce",
        "♻️ Recycle, compost, and avoid single-use plastics"
    ]
    for tip in eco_tips:
        elements.append(Paragraph(tip, styles['Normal']))
        elements.append(Spacer(1, 0.1*inch))
    
    elements.append(Spacer(1, 0.3*inch))
    elements.append(Paragraph("Powered by Flask | © 2025 Carbon Footprint Tracker", 
                             ParagraphStyle('Footer', parent=styles['Normal'], 
                                          fontSize=8, alignment=TA_CENTER)))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'carbon_report_{username}_{datetime.now().strftime("%Y%m%d")}.pdf',
        mimetype='application/pdf'
    )

@app.route('/api/emission_factors')
@login_required
def get_emission_factors():
    return jsonify(EMISSION_FACTORS)

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
