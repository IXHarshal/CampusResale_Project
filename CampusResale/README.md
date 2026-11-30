# CampusResale — Working Flask Project

A student-only campus marketplace prototype based on the CAMPUS-RESALE seminar PPT.

## Features
- Register/login with password hashing
- College email format check (demo validation; no live OTP)
- Add listings for sale or rent, with optional product photo
- Search by keyword, category and listing type
- Product detail and seller email contact
- Student reviews and listing reports
- My Listings and mark-as-traded workflow
- Responsive layout for desktop and mobile
- SQLite database auto-created on first run, with sample listings

## Requirements
- Python 3.9+
- pip

## Run on Windows
1. Extract the ZIP.
2. Open the extracted `CampusResale` folder in VS Code.
3. Open Terminal in that folder.
4. Run:

```bash
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
python app.py
```

5. Open `http://127.0.0.1:5000` in your browser.

## Demo login
- Email: `demo@college.edu`
- Password: `demo123`

## Database
The project uses SQLite so it runs immediately without MySQL setup. The database file `campus_resale.db` is generated automatically on first launch. To reset demo data, stop the server and delete that database file; it will be recreated.

## Important demo limitations
- College email is format-checked only. Real institution-domain allowlisting and OTP verification require college email access or an email service.
- Seller contact opens the user's email application; payments are not processed in-app.
- Meet in a public campus location and verify items before exchanging money.
- Change `SECRET_KEY`, disable Flask debug mode, and add production security controls before deployment.

## Project structure
```
CampusResale/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── sell.html
│   ├── detail.html
│   └── my_listings.html
└── static/
    ├── style.css
    └── uploads/
```
