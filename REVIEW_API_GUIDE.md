# Review API Guide

## Complete Review System Implementation

This guide documents the complete review system for the meeting room booking application, implementing validation similar to FluentValidation in ASP.NET Core.

---

## 📋 API Endpoints

### 1. Submit a Review
**Endpoint:** `POST /api/v1/reviews`  
**Authentication:** Required (JWT Bearer Token)  
**Description:** Submit a new review for a meeting room

**Request Body:**
```json
{
  "room_id": "uuid-string",
  "rating": 5,
  "comment": "Excellent room with great equipment!"
}
```

**Validation Rules:**
- `room_id`: Required, must be valid UUID
- `rating`: Required, integer between 1-5
- `comment`: Required, 1-500 characters, cannot be empty or whitespace-only

**Response (201 Created):**
```json
{
  "id": "review-uuid",
  "room_id": "room-uuid",
  "room_name": "Conference Room A",
  "user_id": "user-uuid",
  "username": "john_doe",
  "rating": 5,
  "comment": "Excellent room with great equipment!",
  "is_flagged": false,
  "flagged_reason": null,
  "created_at": "2025-11-15T10:30:00",
  "updated_at": "2025-11-15T10:30:00"
}
```

**Error Responses:**
- `400` - User has already reviewed this room
- `404` - Room not found
- `401` - Unauthorized (invalid/missing token)

---

### 2. Update a Review
**Endpoint:** `PUT /api/v1/reviews/{review_id}`  
**Authentication:** Required (JWT Bearer Token)  
**Description:** Update your own review

**Request Body:**
```json
{
  "rating": 4,
  "comment": "Updated: Still a great room!"
}
```

**Validation Rules:**
- `rating`: Required, integer between 1-5
- `comment`: Required, 1-500 characters, cannot be empty or whitespace-only

**Response (200 OK):** Same as submit review

**Error Responses:**
- `404` - Review not found
- `403` - Not authorized (not the review author)
- `401` - Unauthorized

---

### 3. Delete a Review
**Endpoint:** `DELETE /api/v1/reviews/{review_id}`  
**Authentication:** Required (JWT Bearer Token)  
**Description:** Delete your own review

**Response:** `204 No Content`

**Error Responses:**
- `404` - Review not found
- `403` - Not authorized (not the review author)
- `401` - Unauthorized

---

### 4. Get Reviews for a Room
**Endpoint:** `GET /api/v1/reviews/room/{room_id}`  
**Authentication:** Not Required (Public)  
**Description:** Retrieve all reviews for a specific room with average rating

**Response (200 OK):**
```json
{
  "reviews": [
    {
      "id": "review-uuid-1",
      "room_id": "room-uuid",
      "room_name": "Conference Room A",
      "user_id": "user-uuid-1",
      "username": "john_doe",
      "rating": 5,
      "comment": "Excellent!",
      "is_flagged": false,
      "flagged_reason": null,
      "created_at": "2025-11-15T10:30:00",
      "updated_at": "2025-11-15T10:30:00"
    },
    {
      "id": "review-uuid-2",
      "room_id": "room-uuid",
      "room_name": "Conference Room A",
      "user_id": "user-uuid-2",
      "username": "jane_smith",
      "rating": 4,
      "comment": "Very good room",
      "is_flagged": false,
      "flagged_reason": null,
      "created_at": "2025-11-15T11:00:00",
      "updated_at": "2025-11-15T11:00:00"
    }
  ],
  "total": 2,
  "average_rating": 4.5
}
```

**Error Responses:**
- `404` - Room not found

---

### 5. Flag a Review (Moderation)
**Endpoint:** `POST /api/v1/reviews/{review_id}/flag`  
**Authentication:** Required (JWT Bearer Token)  
**Description:** Flag a review as inappropriate

**Request Body:**
```json
{
  "reason": "Contains inappropriate language"
}
```

**Validation Rules:**
- `reason`: Required, 1-200 characters, cannot be empty or whitespace-only

**Response (200 OK):** Full review object with `is_flagged: true`

**Error Responses:**
- `404` - Review not found
- `401` - Unauthorized

---

### 6. Unflag a Review
**Endpoint:** `POST /api/v1/reviews/{review_id}/unflag`  
**Authentication:** Required (JWT Bearer Token)  
**Description:** Remove flag from a review

**Response (200 OK):** Full review object with `is_flagged: false`

**Error Responses:**
- `404` - Review not found
- `401` - Unauthorized

---

### 7. Get All Flagged Reviews
**Endpoint:** `GET /api/v1/reviews/flagged`  
**Authentication:** Required (JWT Bearer Token)  
**Description:** Retrieve all flagged reviews for moderation

**Response (200 OK):**
```json
{
  "reviews": [
    {
      "id": "review-uuid",
      "room_id": "room-uuid",
      "room_name": "Conference Room A",
      "user_id": "user-uuid",
      "username": "john_doe",
      "rating": 1,
      "comment": "[inappropriate content]",
      "is_flagged": true,
      "flagged_reason": "Contains inappropriate language",
      "created_at": "2025-11-15T10:30:00",
      "updated_at": "2025-11-15T10:30:00"
    }
  ],
  "total": 1,
  "average_rating": null
}
```

---

## 🔐 Authentication

All write operations require JWT Bearer Token authentication:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

The token should contain the user ID in the `sub` claim.

---

## ✅ Validation (FluentValidation-style)

The review system uses Pydantic validators similar to FluentValidation in ASP.NET:

### Field Validators

```python
# Rating validation (declarative)
rating: int = Field(..., ge=1, le=5, description="Rating must be between 1 and 5")

# Comment validation (custom validator)
@field_validator('comment')
@classmethod
def validate_comment(cls, v):
    if v and v.strip() == "":
        raise ValueError("Comment cannot be empty or only whitespace")
    return v.strip()
```

### Validation Features:
- ✅ Range validation (rating 1-5)
- ✅ Length validation (comment 1-500 chars)
- ✅ Required fields
- ✅ Custom validators (whitespace trimming)
- ✅ Descriptive error messages

---

## 🗄️ Database Schema

### Review Table
```sql
CREATE TABLE reviews (
    id VARCHAR PRIMARY KEY,
    room_id VARCHAR NOT NULL REFERENCES rooms(id),
    user_id VARCHAR NOT NULL REFERENCES users(id),
    rating INTEGER NOT NULL,
    comment VARCHAR,
    is_flagged BOOLEAN DEFAULT FALSE,
    flagged_reason VARCHAR,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Relationships:
- `Review.user` → `User.reviews` (many-to-one)
- `Review.room` → `Room.reviews` (many-to-one)

---

## 📊 Key Features

### 1. **Duplicate Prevention**
Users can only submit one review per room. Attempting to submit a second review returns a 400 error.

### 2. **Ownership Authorization**
Users can only update or delete their own reviews. Attempting to modify someone else's review returns a 403 error.

### 3. **Average Rating Calculation**
The room reviews endpoint automatically calculates and returns the average rating for the room.

### 4. **Eager Loading**
Uses SQLAlchemy's `joinedload()` to prevent N+1 query problems when fetching related user and room data.

### 5. **Automatic Timestamps**
- `created_at`: Set when review is created
- `updated_at`: Automatically updated when review is modified

### 6. **Moderation System**
- Flag inappropriate reviews with reasons
- Track flagged reviews separately
- Unflag reviews after moderation

---

## 🧪 Testing Examples

### Using cURL

**Create a Review:**
```bash
curl -X POST http://localhost:8000/api/v1/reviews \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "room_id": "room-uuid",
    "rating": 5,
    "comment": "Great room!"
  }'
```

**Get Room Reviews:**
```bash
curl http://localhost:8000/api/v1/reviews/room/room-uuid
```

**Flag a Review:**
```bash
curl -X POST http://localhost:8000/api/v1/reviews/review-uuid/flag \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "Spam content"
  }'
```

### Using Python requests

```python
import requests

# Create review
response = requests.post(
    "http://localhost:8000/api/v1/reviews",
    headers={"Authorization": f"Bearer {token}"},
    json={
        "room_id": "room-uuid",
        "rating": 5,
        "comment": "Excellent room!"
    }
)
print(response.json())

# Get room reviews
response = requests.get(
    "http://localhost:8000/api/v1/reviews/room/room-uuid"
)
data = response.json()
print(f"Average rating: {data['average_rating']}")
print(f"Total reviews: {data['total']}")
```

---

## 🎯 Best Practices Implemented

1. ✅ **RESTful Design**: Proper HTTP methods and status codes
2. ✅ **Input Validation**: Comprehensive validation with descriptive errors
3. ✅ **Authorization**: Proper ownership checks
4. ✅ **Error Handling**: Appropriate HTTP status codes
5. ✅ **Security**: JWT authentication, SQL injection prevention
6. ✅ **Performance**: Eager loading to prevent N+1 queries
7. ✅ **Data Integrity**: Foreign key constraints, unique constraints
8. ✅ **Timestamps**: Proper UTC timestamp handling
9. ✅ **Documentation**: Clear schemas and responses

---

## 🚀 Running the Application

1. **Start the server:**
```bash
uvicorn Userapp.main:Userapp --reload
```

2. **Access API documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

3. **Test the endpoints:**
All review endpoints are under the `/api/v1/reviews` prefix.

---

## 📝 Notes

- Reviews are tied to both users and rooms
- Deleting a user or room will cascade to related reviews (configure as needed)
- The flagging system is basic - enhance with admin-only endpoints for production
- Consider adding pagination for large review lists
- Consider adding review replies/responses for future enhancement

