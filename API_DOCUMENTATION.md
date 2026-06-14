# API Documentation

Base URL (local): `http://localhost:5000/api`

All endpoints return JSON. Authentication uses the session cookie set by
`/api/auth/login` (same-origin). Send the cookie with subsequent requests.

---

## Authentication

### POST /api/auth/signup
Create a new user account.

Request body:
```json
{
  "full_name": "John Doe",
  "email": "john@example.com",
  "mobile": "9876543210",
  "password": "Strong@123",
  "confirm_password": "Strong@123"
}
```
Responses: `201` `{ "success": true, "user_id": 5 }` |
`400` `{ "success": false, "errors": [...] }`

### POST /api/auth/login
```json
{ "email": "admin@cms.com", "password": "Admin@123" }
```
`200` `{ "success": true, "user": { "id": 1, "name": "...", "role": "admin" } }` |
`401` invalid credentials | `403` deactivated.

### POST /api/auth/logout
Logs out the current session. `200` `{ "success": true }`

---

## Complaints

### GET /api/complaints
Returns the current user's complaints (or all, for admin).
```json
{ "success": true, "count": 3, "complaints": [ { "id":1, "title":"...", "status":"Open", ... } ] }
```

### GET /api/complaints/&lt;id&gt;
Returns a single complaint. `403` if not owner/admin, `404` if missing.

### POST /api/complaints
```json
{ "title": "Issue title", "category": "Technical",
  "description": "Detailed description here", "priority": "High" }
```
`201` created | `400` validation errors.

### PATCH /api/complaints/&lt;id&gt;/status  (admin only)
```json
{ "status": "Resolved" }
```
Valid statuses: `Open`, `In Progress`, `Resolved`, `Closed`, `Rejected`.

---

## Users (admin only)

### GET /api/users
```json
{ "success": true, "count": 4, "users": [ { "id":1, "name":"...", "email":"...", "role":"user", "active":true } ] }
```

---

## Dashboard

### GET /api/dashboard/stats
Returns counts by status plus totals (and user count for admin).
```json
{ "success": true, "stats": { "Open": 2, "In Progress": 1, "Resolved": 4,
  "Closed": 0, "Rejected": 0, "total": 7, "users": 5 } }
```

---

## Error Responses

| Code | Meaning |
|------|---------|
| 400 | Bad request / validation failed |
| 401 | Not authenticated |
| 403 | Forbidden (wrong role / not owner) |
| 404 | Resource not found |
| 413 | File too large (>5 MB) |
| 429 | Too many requests (rate limited) |
| 500 | Server error |
