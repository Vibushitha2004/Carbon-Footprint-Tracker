# Carbon Footprint Tracker

## Overview
A full-stack web application for tracking and visualizing personal carbon emissions. Built with Flask (Python) backend and Bootstrap + Chart.js frontend.

## Purpose
Help users understand and reduce their carbon footprint by:
- Tracking daily activities (travel, energy, food, waste, water)
- Calculating CO₂ emissions using scientific emission factors
- Visualizing data with interactive charts
- Providing AI-powered eco-friendly recommendations
- Generating downloadable PDF reports

## Current State
**Status**: ✅ Fully functional MVP
**Last Updated**: October 28, 2025

## Key Features
### User Management
- User registration and login with password hashing
- Session-based authentication
- Secure logout functionality

### Activity Tracking
- Add activities across 5 categories: Travel, Energy, Food, Waste, Water
- Automatic CO₂ calculation using emission factors from DEFRA 2024 dataset
- Edit existing activities with modal popup
- Delete activities with confirmation dialog
- Real-time chart updates after modifications

### Data Visualization
- **Bar Chart**: Category-wise emissions breakdown
- **Line Chart**: Daily emissions trend over 30 days
- **Pie Chart**: Percentage distribution by category
- Color-coded charts (green for low, yellow for moderate, red for high emissions)

### Dashboard Features
- Summary cards showing: weekly total, biggest emission source, 30-day total
- Improvement percentage compared to previous week
- Recent activities table with edit/delete actions
- Real-time data refresh without page reload

### AI Eco-Tips
- Context-aware recommendations based on user's activity patterns
- Category-specific suggestions for reducing emissions
- Displayed in dedicated card on dashboard

### PDF Report Generation
- Comprehensive PDF reports with ReportLab
- Includes user summary, activity table, category breakdown, eco-tips
- Downloadable with custom filename format

### UI/UX
- Responsive Bootstrap 5 design
- Dark/light mode toggle with persistent preference (localStorage)
- Toast notifications for user actions
- Smooth animations and transitions
- Eco-themed color scheme (green #2ecc71, blue #3498db)
- Mobile-friendly interface

## Project Architecture

### Backend (Flask)
**File**: `app.py`
- **Database**: SQLite with two tables
  - `users`: id, username, email, password (hashed), is_admin, created_at
  - `activities`: id, user_id, category, subtype, value, co2, date, created_at
- **Routes**:
  - `/signup`, `/login`, `/logout` - Authentication
  - `/dashboard` - Main dashboard page
  - `/api/dashboard_data` - Dashboard summary and chart data
  - `/api/activities` - Get all user activities
  - `/api/add_activity` - Add new activity (POST)
  - `/api/update_activity/<id>` - Update activity (PUT)
  - `/api/delete_activity/<id>` - Delete activity (DELETE)
  - `/api/ai_tips` - Get personalized eco-tips
  - `/api/report` - Generate and download PDF report
  - `/api/emission_factors` - Get emission factors dataset

### Frontend
**Templates** (`templates/`):
- `login.html` - Login page
- `signup.html` - Registration page
- `dashboard.html` - Main application dashboard

**Static Assets** (`static/`):
- `css/style.css` - Custom styling and dark mode
- `js/dashboard.js` - Dashboard functionality, charts, CRUD operations

### Data
**File**: `emission_factors.json`
- Emission factors for 5 categories
- Based on DEFRA 2024 and scientific sources
- Units: kg CO₂ per unit (km, kwh, kg, liters, etc.)

## Technologies Used
### Backend
- Flask 3.x - Web framework
- SQLite - Database
- Werkzeug - Password hashing
- ReportLab - PDF generation
- Flask-CORS - Cross-origin requests

### Frontend
- Bootstrap 5.3 - UI framework
- Chart.js 4.4 - Data visualization
- Bootstrap Icons - Icon library
- Vanilla JavaScript - Client-side logic

## Installation & Setup
```bash
# Python packages are managed automatically
# Database initializes automatically on first run
# Run the Flask server on port 5000
python app.py
```

## Environment Variables
- `SESSION_SECRET` - Flask session encryption key (auto-generated)
- `DATABASE_URL` - PostgreSQL connection (available but using SQLite)

## Database Schema
### Users Table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    is_admin INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

### Activities Table
```sql
CREATE TABLE activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    subtype TEXT NOT NULL,
    value REAL NOT NULL,
    co2 REAL NOT NULL,
    date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
)
```

## Recent Changes
**October 28, 2025**:
- Initial project setup and implementation
- Created complete backend with authentication and CRUD APIs
- Built responsive dashboard with Chart.js visualizations
- Implemented dark/light mode toggle
- Added PDF report generation
- Created AI-powered eco-tips system
- Full activity edit/delete functionality with modal UI

## Future Enhancements
### Phase 2 Features (Not Yet Implemented)
- Admin panel for managing emission factor datasets
- Carbon offset calculator (trees needed)
- User leaderboard comparing emissions
- Data export to Excel (XLSX)
- Predictive analytics (linear regression for future emissions)
- Social sharing with preview cards
- Bulk edit mode for activities
- Voice assistant for emission explanations
- Web push notifications for daily reminders

## User Preferences
- No specific coding style preferences set yet
- Clean, well-commented code preferred
- Modular architecture for easy maintenance

## Deployment Notes
- App runs on port 5000 (required for Replit proxy)
- Flask debug mode enabled for development
- Session secret should be changed in production
- Consider migrating to PostgreSQL for production (DATABASE_URL already available)

## Credits
© 2025 Carbon Footprint Tracker
Powered by Flask and Bootstrap
Emission factors based on DEFRA 2024 dataset
