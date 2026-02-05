"""
Email Service using SendGrid

Downloads ebook files from Google Drive and attaches them to emails.
If file is too large (>10MB), falls back to sending download link.
"""

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
from config import Config
import base64
import re
import requests
import os

# Maximum file size for email attachment (10MB)
MAX_ATTACHMENT_SIZE = 10 * 1024 * 1024


def extract_google_drive_file_id(url):
    """
    Extract file ID from various Google Drive URL formats.
    
    Supported formats:
    - https://drive.google.com/file/d/FILE_ID/view
    - https://drive.google.com/open?id=FILE_ID
    - https://drive.google.com/uc?id=FILE_ID&export=download
    - https://docs.google.com/uc?id=FILE_ID
    """
    if not url:
        return None
    
    # Format: /file/d/FILE_ID/
    match = re.search(r'/file/d/([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)
    
    # Format: id=FILE_ID
    match = re.search(r'[?&]id=([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)
    
    return None


def download_from_google_drive(file_url):
    """
    Download file from Google Drive.
    
    Args:
        file_url: Google Drive URL or direct download link
    
    Returns:
        tuple: (file_content: bytes, filename: str, content_type: str) or (None, None, None) on failure
    """
    try:
        file_id = extract_google_drive_file_id(file_url)
        
        if file_id:
            # Use Google Drive direct download URL
            download_url = f"https://drive.google.com/uc?export=download&id={file_id}"
        else:
            # Assume it's already a direct download link
            download_url = file_url
        
        session = requests.Session()
        
        # First request - may get confirmation page for large files
        response = session.get(download_url, stream=True, timeout=60)
        
        # Check for Google Drive virus scan warning (large files)
        if 'confirm=' in response.text or 'download_warning' in str(response.cookies):
            # Extract confirmation token
            for key, value in response.cookies.items():
                if key.startswith('download_warning'):
                    confirm_url = f"{download_url}&confirm={value}"
                    response = session.get(confirm_url, stream=True, timeout=60)
                    break
        
        if response.status_code != 200:
            return (None, None, None)
        
        # Get filename from Content-Disposition header
        content_disposition = response.headers.get('Content-Disposition', '')
        filename = None
        if 'filename=' in content_disposition:
            match = re.search(r'filename[*]?=["\']?(?:UTF-8\'\')?([^"\';\n]+)', content_disposition)
            if match:
                filename = match.group(1).strip()
        
        if not filename:
            filename = f"ebook_{file_id or 'download'}"
        
        # Get content type
        content_type = response.headers.get('Content-Type', 'application/octet-stream')
        
        # Download content
        file_content = response.content
        
        return (file_content, filename, content_type)
        
    except Exception as e:
        print(f"Error downloading from Google Drive: {e}")
        return (None, None, None)


def get_mime_type(variant, filename):
    """Get MIME type based on variant/format or filename."""
    variant_lower = variant.lower() if variant else ''
    filename_lower = filename.lower() if filename else ''
    
    if 'pdf' in variant_lower or filename_lower.endswith('.pdf'):
        return 'application/pdf'
    elif 'epub' in variant_lower or filename_lower.endswith('.epub'):
        return 'application/epub+zip'
    elif 'mobi' in variant_lower or filename_lower.endswith('.mobi'):
        return 'application/x-mobipocket-ebook'
    else:
        return 'application/octet-stream'


def validate_email(email):
    """
    Basic email validation:
    - Must contain '@'
    - Must have '.' after '@'
    - Accepts various TLDs (.com, .com.my, .co.uk, etc.)
    """
    if not email or not isinstance(email, str):
        return False
    
    email = email.strip().lower()
    
    # Must contain @
    if '@' not in email:
        return False
    
    parts = email.split('@')
    if len(parts) != 2:
        return False
    
    local_part, domain_part = parts
    
    # Local part must not be empty
    if not local_part:
        return False
    
    # Domain must contain at least one dot
    if '.' not in domain_part:
        return False
    
    # Domain must have something before and after the dot
    domain_parts = domain_part.split('.')
    if any(not part for part in domain_parts):
        return False
    
    return True


def send_ebook_email(to_email, order_id, book_title, book_sku, variant, file_url):
    """
    Send ebook delivery email with file attachment from Google Drive.
    If file is too large (>10MB) or download fails, falls back to download link.
    
    Args:
        to_email: Recipient email address
        order_id: Shopee order ID
        book_title: Name of the book
        book_sku: SKU/product code
        variant: Format (PDF, EPUB, etc.)
        file_url: Google Drive URL for the ebook
    
    Returns:
        tuple: (success: bool, message: str)
    """
    
    if not Config.SENDGRID_API_KEY:
        return (False, 'SendGrid API key not configured')
    
    # Try to download file from Google Drive
    file_content, filename, content_type = download_from_google_drive(file_url)
    
    # Determine if we can attach or need to use link
    use_attachment = False
    attachment_info = ""
    
    if file_content:
        file_size = len(file_content)
        if file_size <= MAX_ATTACHMENT_SIZE:
            use_attachment = True
            attachment_info = f" (attached: {filename}, {file_size / 1024:.1f} KB)"
        else:
            attachment_info = f" (file too large: {file_size / 1024 / 1024:.1f} MB, sent link instead)"
    else:
        attachment_info = " (download failed, sent link instead)"
    
    # Build email content
    subject = f"Your Ebook - Order {order_id}"
    
    # Ensure filename has correct extension
    if use_attachment and filename:
        ext = variant.lower() if variant else 'pdf'
        if not filename.lower().endswith(f'.{ext}'):
            filename = f"{book_title or book_sku}.{ext}"
    
    if use_attachment:
        # Email content for attachment version
        html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #ee4d2d; color: white; padding: 20px; text-align: center; }}
            .content {{ padding: 30px; background: #f9f9f9; }}
            .order-details {{ background: white; padding: 20px; margin: 20px 0; border-radius: 8px; }}
            .attachment-box {{ 
                background: #e8f5e9; 
                border: 2px solid #4caf50; 
                padding: 20px; 
                border-radius: 8px; 
                text-align: center;
                margin: 20px 0;
            }}
            .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>📚 Your Ebook is Ready!</h1>
            </div>
            <div class="content">
                <p>Thank you for your purchase! Your ebook is attached to this email.</p>
                
                <div class="order-details">
                    <h3>Order Details</h3>
                    <p><strong>Order ID:</strong> {order_id}</p>
                    <p><strong>Book:</strong> {book_title or book_sku}</p>
                    <p><strong>Format:</strong> {variant}</p>
                </div>
                
                <div class="attachment-box">
                    <p style="font-size: 1.2em; margin: 0;">📎 <strong>File Attached:</strong> {filename}</p>
                    <p style="margin: 10px 0 0 0; color: #666;">Please download and save the attached file.</p>
                </div>
                
                <p><strong>Important:</strong></p>
                <ul>
                    <li>This is a one-time delivery. Please save your file immediately.</li>
                    <li>Check your Downloads folder if you can't find the attachment.</li>
                    <li>Do not share this file with others.</li>
                </ul>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply directly.</p>
                <p>For support, please contact us through Shopee Chat.</p>
            </div>
        </div>
    </body>
    </html>
        """
        
        plain_content = f"""
Your Ebook is Ready!

Thank you for your purchase! Your ebook is attached to this email.

Order Details:
- Order ID: {order_id}
- Book: {book_title or book_sku}
- Format: {variant}

FILE ATTACHED: {filename}

Please download and save the attached file.

Important:
- This is a one-time delivery. Please save your file immediately.
- Check your Downloads folder if you can't find the attachment.
- Do not share this file with others.

For support, please contact us through Shopee Chat.
        """
    else:
        # Fallback: Email content with download link
        html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #ee4d2d; color: white; padding: 20px; text-align: center; }}
            .content {{ padding: 30px; background: #f9f9f9; }}
            .order-details {{ background: white; padding: 20px; margin: 20px 0; border-radius: 8px; }}
            .download-btn {{ 
                display: inline-block; 
                background: #ee4d2d; 
                color: white; 
                padding: 15px 30px; 
                text-decoration: none; 
                border-radius: 5px; 
                font-weight: bold;
                margin: 20px 0;
            }}
            .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>📚 Your Ebook is Ready!</h1>
            </div>
            <div class="content">
                <p>Thank you for your purchase! Your ebook is ready for download.</p>
                
                <div class="order-details">
                    <h3>Order Details</h3>
                    <p><strong>Order ID:</strong> {order_id}</p>
                    <p><strong>Book:</strong> {book_title or book_sku}</p>
                    <p><strong>Format:</strong> {variant}</p>
                </div>
                
                <p style="text-align: center;">
                    <a href="{file_url}" class="download-btn">📥 Download Your Ebook ({variant})</a>
                </p>
                
                <p><strong>Important:</strong></p>
                <ul>
                    <li>This is a one-time delivery. Please save your file.</li>
                    <li>If the download link doesn't work, please contact customer service.</li>
                    <li>Do not share this download link with others.</li>
                </ul>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply directly.</p>
                <p>For support, please contact us through Shopee Chat.</p>
            </div>
        </div>
    </body>
    </html>
        """
        
        plain_content = f"""
Your Ebook is Ready!

Thank you for your purchase! Your ebook is ready for download.

Order Details:
- Order ID: {order_id}
- Book: {book_title or book_sku}
- Format: {variant}

Download your ebook here: {file_url}

Important:
- This is a one-time delivery. Please save your file.
- If the download link doesn't work, please contact customer service.
- Do not share this download link with others.

For support, please contact us through Shopee Chat.
        """
    
    message = Mail(
        from_email=Config.MAIL_FROM,
        to_emails=to_email,
        subject=subject,
        plain_text_content=plain_content,
        html_content=html_content
    )
    
    # Add attachment if we have the file
    if use_attachment and file_content:
        mime_type = get_mime_type(variant, filename)
        
        attachment = Attachment(
            FileContent(base64.b64encode(file_content).decode()),
            FileName(filename),
            FileType(mime_type),
            Disposition('attachment')
        )
        message.add_attachment(attachment)
    
    try:
        sg = SendGridAPIClient(Config.SENDGRID_API_KEY)
        response = sg.send(message)
        
        if response.status_code in (200, 201, 202):
            return (True, f'Email sent successfully (status: {response.status_code}){attachment_info}')
        else:
            return (False, f'SendGrid returned status {response.status_code}')
            
    except Exception as e:
        return (False, f'SendGrid error: {str(e)}')
