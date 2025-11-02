import os
import secrets
from flask import current_app

def save_image(image_file):
    """حفظ صورة المنتج"""
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(image_file.filename)
    image_fn = random_hex + f_ext
    image_path = os.path.join(current_app.root_path, 'static/images/uploads', image_fn)
    
    image_file.save(image_path)
    return image_fn

def allowed_file(filename):
    """التحقق من نوع الملف"""
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
