from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Order(db.Model):
    """
    Stores order information and delivery status.
    Status flow: WAITING -> SENDING -> DELIVERED (or back to WAITING on email fail)
    If Shopee ship fails after delivery: SHIP_FAILED
    """
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    book_sku = db.Column(db.String(255), nullable=False)
    book_title = db.Column(db.String(500), nullable=True)
    variant = db.Column(db.String(100), nullable=False)  # PDF, EPUB, etc.
    file_url = db.Column(db.Text, nullable=False)  # Download link for the ebook
    
    # Status: WAITING, SENDING, DELIVERED, SHIP_FAILED
    status = db.Column(db.String(20), default='WAITING', nullable=False)
    
    delivered_to_email = db.Column(db.String(255), nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)
    
    # Lock mechanism to prevent double-click spam
    locked_until = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Order {self.order_id} status={self.status}>'
    
    def is_locked(self):
        """Check if order is currently locked (being processed)."""
        if self.locked_until is None:
            return False
        return datetime.utcnow() < self.locked_until
    
    def is_delivered(self):
        """Check if order has been delivered."""
        return self.status in ('DELIVERED', 'SHIP_FAILED')


class DeliveryLog(db.Model):
    __tablename__ = 'delivery_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(100), nullable=False, index=True)
    email = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<DeliveryLog {self.order_id} {self.status}>'


class Product(db.Model):
    """
    Stores your ebook products.
    Each book can have multiple variations (PDF, EPUB, AUDIOBOOK).
    Use Admin API or CSV import to add products.
    """
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Shopee product identifiers
    item_id = db.Column(db.BigInteger, nullable=False, index=True)
    variation_id = db.Column(db.BigInteger, nullable=False, index=True)
    
    # Book details
    book_sku = db.Column(db.String(255), nullable=False)
    book_title = db.Column(db.String(500), nullable=False)
    variant = db.Column(db.String(50), nullable=False)  # PDF, EPUB, AUDIOBOOK
    
    # Google Drive link for the file
    file_url = db.Column(db.Text, nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Unique constraint: one entry per item_id + variation_id
    __table_args__ = (
        db.UniqueConstraint('item_id', 'variation_id', name='unique_item_variation'),
    )
    
    def __repr__(self):
        return f'<Product {self.book_sku} {self.variant}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'item_id': self.item_id,
            'variation_id': self.variation_id,
            'book_sku': self.book_sku,
            'book_title': self.book_title,
            'variant': self.variant,
            'file_url': self.file_url
        }
