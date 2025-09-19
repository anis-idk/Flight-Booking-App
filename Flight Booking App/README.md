# Flight Booking Web Application

## Overview

This project is a web-based flight booking application built using the Flask web framework. It enables users to register, log in, search for available flights, and book them through an intuitive and user-friendly interface. The system also includes an admin dashboard for managing bookings and users. A built-in chat interface enhances user support by enabling real-time communication.

The frontend is designed with clean HTML and CSS, using Jinja2 for dynamic templating. SQLite is used as the database for its simplicity and seamless integration with Flask via SQLAlchemy. The backend handles routing, session management, authentication, and data processing. Minimal JavaScript is used for interactive form behavior.

The goal is to offer a seamless and accessible booking experience while incorporating best practices in design, usability, and security. The system structure supports scalability, allowing future features like payment integration, internationalization, and third-party API connectivity.

---

## Setup Instructions

### 1. Clone or unzip the project folder.

### 2. Create a virtual environment (optional but recommended)

**Windows (CMD or PowerShell):**
```bash
python -m venv venv
venv\Scripts\activate
```

**MacOS/Linux (Terminal):**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```

### 5. Access the app
Navigate to `http://127.0.0.1:5000/` in your browser.

