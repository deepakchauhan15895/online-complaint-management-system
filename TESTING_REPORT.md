# Testing Report

The Online Complaint Management System was tested against a real PostgreSQL
database. All tests passed.

## Test Environment
- Backend: Flask + SQLAlchemy
- Database: PostgreSQL 16
- Method: Flask test client + automated assertions; UI verified in a headless browser

## Test Results

| # | Category | Test Case | Expected | Result |
|---|----------|-----------|----------|--------|
| 1 | Authentication | Admin login with valid credentials | Dashboard loads | ✅ Pass |
| 2 | Authentication | User login with valid credentials | Dashboard loads | ✅ Pass |
| 3 | Authentication | Login with wrong password | Rejected with message | ✅ Pass |
| 4 | Validation | Signup with weak password | Rejected | ✅ Pass |
| 5 | Validation | Signup with invalid mobile | Rejected | ✅ Pass |
| 6 | Validation | Signup with valid data | Account created | ✅ Pass |
| 7 | Validation | Signup with duplicate email | Rejected | ✅ Pass |
| 8 | Complaint | Create complaint as user | Saved successfully | ✅ Pass |
| 9 | Authorization | User accessing admin area | 403 Forbidden | ✅ Pass |
| 10 | Authorization | Admin accessing admin area | 200 OK | ✅ Pass |
| 11 | Complaint | Admin updates complaint status | Status changes | ✅ Pass |
| 12 | Reports | Export complaints to Excel | XLSX downloaded | ✅ Pass |
| 13 | Reports | Export complaints to PDF | PDF downloaded | ✅ Pass |
| 14 | API | API login | Success JSON | ✅ Pass |
| 15 | API | API dashboard statistics | Stats returned | ✅ Pass |
| 16 | API | API list complaints | List returned | ✅ Pass |
| 17 | API | API access without auth | 401 / redirect | ✅ Pass |
| 18 | Edge case | View non-existent complaint | 404 Not Found | ✅ Pass |

## Coverage by Area
- **Unit testing**: validation functions (password strength, mobile, email)
- **API testing**: auth, complaints, users, dashboard stats endpoints
- **Validation testing**: empty/invalid/duplicate inputs rejected
- **Authentication testing**: login success/failure, session handling
- **Authorization testing**: RBAC enforced (user vs admin)
- **Edge case testing**: missing resources return proper error codes

## How to Run the Test Suite
```
pytest tests/
```
(Set `DATABASE_URL` to a test database and seed it with `python init_db.py` first.)

## Conclusion
All 18 functional, validation, authentication, authorization, API, and edge-case
tests passed. The application behaves correctly and securely.
