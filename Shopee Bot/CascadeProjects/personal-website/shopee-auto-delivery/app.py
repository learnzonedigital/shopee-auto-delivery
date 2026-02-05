"""
Shopee Auto Delivery - Flask Application

Main application with routes for:
- Home page with instructions
- Delivery form and processing
- Admin endpoint for manual order insertion
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from datetime import datetime, timedelta
from config import Config
from models import db, Order, DeliveryLog, Product
from email_service import validate_email, send_ebook_email
from shopee_client import fetch_order_and_map, mark_order_shipped
import csv
import io

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

# Create tables on first request
@app.before_request
def create_tables():
    if not hasattr(app, '_tables_created'):
        db.create_all()
        app._tables_created = True


# ============================================================================
# PUBLIC ROUTES
# ============================================================================

@app.route('/')
def home():
    """Home page with instructions."""
    return render_template('home.html')


@app.route('/deliver', methods=['GET', 'POST'])
def deliver():
    """
    Delivery form and processing.
    GET: Show the form
    POST: Process delivery request
    """
    if request.method == 'GET':
        return render_template('deliver.html')
    
    # POST - Process delivery
    order_id = request.form.get('order_id', '').strip()
    email = request.form.get('email', '').strip().lower()
    
    # Validate inputs
    if not order_id:
        return render_template('result.html', 
            success=False, 
            message='Please enter your Order ID.')
    
    if not validate_email(email):
        return render_template('result.html', 
            success=False, 
            message='Invalid email format. Please check and try again.')
    
    # Look up order in database
    order = Order.query.filter_by(order_id=order_id).first()
    
    # If order not in DB, try to fetch from Shopee API (Option 2 approach)
    if not order:
        order_data = fetch_order_and_map(order_id)
        
        if not order_data:
            return render_template('result.html', 
                success=False, 
                message='Invalid Order ID. Please check and try again.')
        
        # Create order in database
        order = Order(
            order_id=order_data['order_id'],
            book_sku=order_data['book_sku'],
            book_title=order_data.get('book_title', ''),
            variant=order_data['variant'],
            file_url=order_data['file_url'],
            status='WAITING'
        )
        db.session.add(order)
        db.session.commit()
    
    # Check if already delivered
    if order.is_delivered():
        return render_template('result.html', 
            success=False, 
            message='Already delivered once. Contact customer service.')
    
    # Check if locked (processing)
    if order.is_locked():
        return render_template('result.html', 
            success=False, 
            message='Processing, please wait. Try again in 30 seconds.')
    
    # Lock the order and set status to SENDING
    lock_until = datetime.utcnow() + timedelta(seconds=Config.LOCK_DURATION_SECONDS)
    order.status = 'SENDING'
    order.locked_until = lock_until
    db.session.commit()
    
    # Send email
    email_success, email_message = send_ebook_email(
        to_email=email,
        order_id=order.order_id,
        book_title=order.book_title,
        book_sku=order.book_sku,
        variant=order.variant,
        file_url=order.file_url
    )
    
    # Log the attempt
    log = DeliveryLog(
        order_id=order.order_id,
        email=email,
        status='SUCCESS' if email_success else 'FAIL',
        message=email_message
    )
    db.session.add(log)
    
    if not email_success:
        # Email failed - revert status
        order.status = 'WAITING'
        order.locked_until = None
        db.session.commit()
        
        return render_template('result.html', 
            success=False, 
            message='Delivery failed, try again later.')
    
    # Email success - mark as delivered
    order.status = 'DELIVERED'
    order.delivered_to_email = email
    order.delivered_at = datetime.utcnow()
    order.locked_until = None
    db.session.commit()
    
    # Call Shopee to mark as shipped
    ship_success, ship_message = mark_order_shipped(order.order_id)
    
    # Log shipping attempt
    ship_log = DeliveryLog(
        order_id=order.order_id,
        email=email,
        status='SHIP_SUCCESS' if ship_success else 'SHIP_FAIL',
        message=ship_message
    )
    db.session.add(ship_log)
    
    if not ship_success:
        # Ship failed but delivery was successful - mark accordingly
        order.status = 'SHIP_FAILED'
        db.session.commit()
    
    db.session.commit()
    
    return render_template('result.html', 
        success=True, 
        message='Sent! Check your inbox (and spam/junk folder).')


# ============================================================================
# ADMIN ROUTES
# ============================================================================

def check_admin_token():
    """Verify admin token from header or query param."""
    token = request.headers.get('X-Admin-Token') or request.args.get('token')
    return token == Config.ADMIN_TOKEN


@app.route('/admin/add_order', methods=['POST'])
def admin_add_order():
    """
    Manually add an order to the database.
    Protected by admin token.
    
    Required JSON body:
    {
        "order_id": "SHOPEE_ORDER_ID",
        "book_sku": "EBOOK-001",
        "book_title": "My Ebook Title",  // optional
        "variant": "PDF",
        "file_url": "https://..."
    }
    """
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400
    
    required_fields = ['order_id', 'book_sku', 'variant', 'file_url']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    # Check if order already exists
    existing = Order.query.filter_by(order_id=data['order_id']).first()
    if existing:
        return jsonify({'error': 'Order already exists', 'status': existing.status}), 409
    
    order = Order(
        order_id=data['order_id'],
        book_sku=data['book_sku'],
        book_title=data.get('book_title', ''),
        variant=data['variant'],
        file_url=data['file_url'],
        status='WAITING'
    )
    db.session.add(order)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Order added successfully',
        'order_id': order.order_id
    }), 201


@app.route('/admin/orders', methods=['GET'])
def admin_list_orders():
    """
    List all orders (for admin debugging).
    Protected by admin token.
    """
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    status_filter = request.args.get('status')
    
    query = Order.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    orders = query.order_by(Order.created_at.desc()).limit(100).all()
    
    return jsonify({
        'orders': [{
            'order_id': o.order_id,
            'book_sku': o.book_sku,
            'book_title': o.book_title,
            'variant': o.variant,
            'status': o.status,
            'delivered_to_email': o.delivered_to_email,
            'delivered_at': o.delivered_at.isoformat() if o.delivered_at else None,
            'created_at': o.created_at.isoformat() if o.created_at else None
        } for o in orders]
    })


@app.route('/admin/logs/<order_id>', methods=['GET'])
def admin_order_logs(order_id):
    """
    Get delivery logs for an order.
    Protected by admin token.
    """
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    logs = DeliveryLog.query.filter_by(order_id=order_id).order_by(DeliveryLog.created_at.desc()).all()
    
    return jsonify({
        'order_id': order_id,
        'logs': [{
            'email': l.email,
            'status': l.status,
            'message': l.message,
            'created_at': l.created_at.isoformat() if l.created_at else None
        } for l in logs]
    })


@app.route('/admin/resend', methods=['POST'])
def admin_resend():
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    if not data or not data.get('order_id'):
        return jsonify({'error': 'order_id required'}), 400
    
    order = Order.query.filter_by(order_id=data['order_id']).first()
    if not order:
        return jsonify({'error': 'Order not found'}), 404
    
    order.status = 'WAITING'
    order.locked_until = None
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Order reset to WAITING. Customer can now request delivery again.',
        'order_id': order.order_id
    })


# ============================================================================
# PRODUCT MANAGEMENT (for 1000+ books)
# ============================================================================

@app.route('/admin/products', methods=['GET'])
def admin_list_products():
    """List all products. Use ?search=keyword to search."""
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    query = Product.query
    if search:
        query = query.filter(
            db.or_(
                Product.book_title.ilike(f'%{search}%'),
                Product.book_sku.ilike(f'%{search}%')
            )
        )
    
    products = query.order_by(Product.book_title).paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'total': products.total,
        'page': page,
        'per_page': per_page,
        'pages': products.pages,
        'products': [p.to_dict() for p in products.items]
    })


@app.route('/admin/products/add', methods=['POST'])
def admin_add_product():
    """
    Add ONE product.
    
    JSON body:
    {
        "item_id": 123456789,
        "variation_id": 987654321,
        "book_sku": "EBOOK-001",
        "book_title": "My Book Title",
        "variant": "PDF",
        "file_url": "https://drive.google.com/file/d/xxx/view"
    }
    """
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400
    
    required = ['item_id', 'variation_id', 'book_sku', 'book_title', 'variant', 'file_url']
    for field in required:
        if field not in data or data[field] == '':
            return jsonify({'error': f'Missing: {field}'}), 400
    
    existing = Product.query.filter_by(
        item_id=data['item_id'],
        variation_id=data['variation_id']
    ).first()
    
    if existing:
        return jsonify({'error': 'Product already exists', 'id': existing.id}), 409
    
    product = Product(
        item_id=data['item_id'],
        variation_id=data['variation_id'],
        book_sku=data['book_sku'],
        book_title=data['book_title'],
        variant=data['variant'],
        file_url=data['file_url']
    )
    db.session.add(product)
    db.session.commit()
    
    return jsonify({'success': True, 'id': product.id}), 201


@app.route('/admin/products/delete/<int:product_id>', methods=['DELETE'])
def admin_delete_product(product_id):
    """Delete a product by ID."""
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    product = Product.query.get(product_id)
    if not product:
        return jsonify({'error': 'Product not found'}), 404
    
    db.session.delete(product)
    db.session.commit()
    
    return jsonify({'success': True, 'deleted': product_id})


@app.route('/admin/products/import', methods=['POST'])
def admin_import_products():
    """
    Import products from CSV.
    
    CSV format (with header row):
    item_id,variation_id,book_sku,book_title,variant,file_url
    123456789,111111111,EBOOK-001,My Book,PDF,https://drive.google.com/...
    123456789,222222222,EBOOK-001,My Book,EPUB,https://drive.google.com/...
    
    Send as: POST with Content-Type: text/csv and CSV data in body
    Or: POST with JSON {"csv_data": "item_id,variation_id,..."}
    """
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Get CSV data from request
    if request.content_type and 'text/csv' in request.content_type:
        csv_data = request.data.decode('utf-8')
    else:
        data = request.get_json()
        if not data or 'csv_data' not in data:
            return jsonify({'error': 'Send CSV data in body or as {"csv_data": "..."}'}), 400
        csv_data = data['csv_data']
    
    # Parse CSV
    reader = csv.DictReader(io.StringIO(csv_data))
    
    required_columns = ['item_id', 'variation_id', 'book_sku', 'book_title', 'variant', 'file_url']
    
    added = 0
    skipped = 0
    errors = []
    
    for row_num, row in enumerate(reader, start=2):
        try:
            # Check required columns
            missing = [c for c in required_columns if c not in row or not row[c]]
            if missing:
                errors.append(f"Row {row_num}: Missing {missing}")
                continue
            
            # Check if already exists
            existing = Product.query.filter_by(
                item_id=int(row['item_id']),
                variation_id=int(row['variation_id'])
            ).first()
            
            if existing:
                skipped += 1
                continue
            
            product = Product(
                item_id=int(row['item_id']),
                variation_id=int(row['variation_id']),
                book_sku=row['book_sku'].strip(),
                book_title=row['book_title'].strip(),
                variant=row['variant'].strip().upper(),
                file_url=row['file_url'].strip()
            )
            db.session.add(product)
            added += 1
            
        except Exception as e:
            errors.append(f"Row {row_num}: {str(e)}")
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'added': added,
        'skipped': skipped,
        'errors': errors[:20]  # Limit errors shown
    })


@app.route('/admin/products/export', methods=['GET'])
def admin_export_products():
    """Export all products as CSV."""
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    products = Product.query.order_by(Product.book_title).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['item_id', 'variation_id', 'book_sku', 'book_title', 'variant', 'file_url'])
    
    for p in products:
        writer.writerow([p.item_id, p.variation_id, p.book_sku, p.book_title, p.variant, p.file_url])
    
    return output.getvalue(), 200, {
        'Content-Type': 'text/csv',
        'Content-Disposition': 'attachment; filename=products.csv'
    }


@app.route('/admin/products/count', methods=['GET'])
def admin_product_count():
    """Get total product count."""
    if not check_admin_token():
        return jsonify({'error': 'Unauthorized'}), 401
    
    return jsonify({'total': Product.query.count()})


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.route('/health')
def health():
    """Health check endpoint for Heroku."""
    return jsonify({'status': 'ok', 'timestamp': datetime.utcnow().isoformat()})


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(e):
    return render_template('result.html', 
        success=False, 
        message='Page not found.'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('result.html', 
        success=False, 
        message='Server error. Please try again later.'), 500


if __name__ == '__main__':
    app.run(debug=True)
