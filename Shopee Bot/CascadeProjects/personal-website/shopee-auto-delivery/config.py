import os
import settings

class Config:
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', settings.SECRET_KEY)
    
    # Database - Heroku provides DATABASE_URL automatically
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///local.db')
    if SQLALCHEMY_DATABASE_URI.startswith('postgres://'):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace('postgres://', 'postgresql://', 1)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # SendGrid - from settings.py
    SENDGRID_API_KEY = os.environ.get('SENDGRID_API_KEY', settings.SENDGRID_API_KEY)
    MAIL_FROM = os.environ.get('MAIL_FROM', settings.MAIL_FROM)
    
    # Shopee API - from settings.py
    SHOPEE_PARTNER_ID = os.environ.get('SHOPEE_PARTNER_ID', settings.SHOPEE_PARTNER_ID)
    SHOPEE_PARTNER_KEY = os.environ.get('SHOPEE_PARTNER_KEY', settings.SHOPEE_PARTNER_KEY)
    SHOPEE_SHOP_ID = os.environ.get('SHOPEE_SHOP_ID', settings.SHOPEE_SHOP_ID)
    SHOPEE_ACCESS_TOKEN = os.environ.get('SHOPEE_ACCESS_TOKEN', settings.SHOPEE_ACCESS_TOKEN)
    SHOPEE_API_BASE_URL = os.environ.get('SHOPEE_API_BASE_URL', settings.SHOPEE_API_BASE_URL)
    
    # Admin - from settings.py
    ADMIN_TOKEN = os.environ.get('ADMIN_TOKEN', settings.ADMIN_TOKEN)
    
    # Lock duration in seconds (anti-spam)
    LOCK_DURATION_SECONDS = 30
