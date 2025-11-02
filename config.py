import os

class Config:
    SECRET_KEY = 'product-display-secret-2024'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///database/store.db'
    UPLOAD_FOLDER = 'static/images/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
