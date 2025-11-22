import uvicorn
from app.main import app  # Adjust this import based on your actual Userapp structure

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=80,
        reload=True  # Remove this in production
    )