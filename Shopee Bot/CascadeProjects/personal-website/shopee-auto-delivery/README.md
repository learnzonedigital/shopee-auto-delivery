# Shopee Auto Delivery

Automated ebook delivery system for Shopee orders. Buyers enter their Order ID and email to receive their purchased ebook via email, with automatic Shopee order fulfillment.

## Features

- **One-time delivery**: Each order can only be delivered once (hard lock)
- **Email validation**: Accepts various email formats (gmail.com, yahoo.com.my, etc.)
- **Spam protection**: 30-second lock prevents double-click/spam submissions
- **Auto-ship**: Automatically marks Shopee orders as shipped after successful email delivery
- **Audit logging**: All delivery attempts are logged for debugging
- **Admin API**: Manual order insertion and resend capabilities
- **CSV Import**: Bulk import 1000+ products via CSV file

## Tech Stack

- **Backend**: Flask (Python)
- **Database**: PostgreSQL
- **Email**: SendGrid
- **Deployment**: Railway (recommended) or Heroku

## Project Structure

```
shopee-auto-delivery/
├── app.py              # Main Flask application
├── config.py           # Configuration (env vars)
├── models.py           # Database models (Order, DeliveryLog)
├── shopee_client.py    # Shopee API client (placeholders)
├── email_service.py    # SendGrid email service
├── templates/
│   ├── base.html       # Base template
│   ├── home.html       # Home page with instructions
│   ├── deliver.html    # Delivery form
│   └── result.html     # Success/error result page
├── Procfile            # Heroku process file
├── requirements.txt    # Python dependencies
├── runtime.txt         # Python version
├── .env.example        # Environment variables template
└── README.md           # This file
```

## Deployment to Railway (Recommended)

### Step 1: Create Railway Account
Go to https://railway.app and sign up with GitHub

### Step 2: Deploy from GitHub
1. Click "New Project" → "Deploy from GitHub"
2. Select your repository
3. Railway auto-detects Python and deploys

### Step 3: Add PostgreSQL Database
1. In your project, click "New" → "Database" → "PostgreSQL"
2. Railway automatically sets DATABASE_URL

### Step 4: Set Environment Variables
Click your app → "Variables" → Add these:

| Variable | Value |
|----------|-------|
| SECRET_KEY | your-random-secret-text |
| SENDGRID_API_KEY | SG.your-sendgrid-api-key |
| MAIL_FROM | your-verified-email@domain.com |
| SHOPEE_PARTNER_ID | your_partner_id |
| SHOPEE_PARTNER_KEY | your_partner_key |
| SHOPEE_SHOP_ID | your_shop_id |
| SHOPEE_ACCESS_TOKEN | your_access_token |
| ADMIN_TOKEN | your-admin-password |

### Step 5: Get Your URL
Go to "Settings" → "Domains" → Generate domain

Your app is live at: `https://your-app.up.railway.app`

---

## Alternative: Deployment to Heroku

### Step 1: Create Heroku App

```bash
heroku login
heroku create your-app-name
```

### Step 2: Add PostgreSQL Database

```bash
heroku addons:create heroku-postgresql:essential-0
```

### Step 3: Set Environment Variables

```bash
heroku config:set SECRET_KEY="your-secure-secret-key"
heroku config:set SENDGRID_API_KEY="SG.your-sendgrid-api-key"
heroku config:set MAIL_FROM="noreply@yourdomain.com"
heroku config:set SHOPEE_PARTNER_ID="your_partner_id"
heroku config:set SHOPEE_PARTNER_KEY="your_partner_key"
heroku config:set SHOPEE_SHOP_ID="your_shop_id"
heroku config:set SHOPEE_ACCESS_TOKEN="your_access_token"
heroku config:set ADMIN_TOKEN="your-secure-admin-token"
```

### Step 4: Deploy

```bash
git init
git add .
git commit -m "Initial commit"
git push heroku main
```

### Step 5: Open App

```bash
heroku open
heroku logs --tail
```

## Configuration

### Product Mapping

Edit `shopee_client.py` to map your Shopee products to ebook files:

```python
PRODUCT_MAPPING = {
    (12345678, 98765432): {  # (item_id, variation_id)
        'book_sku': 'EBOOK-001',
        'book_title': 'My Amazing Ebook',
        'variant': 'PDF',
        'file_url': 'https://drive.google.com/uc?export=download&id=YOUR_FILE_ID'
    },
    (12345678, 98765433): {
        'book_sku': 'EBOOK-001',
        'book_title': 'My Amazing Ebook',
        'variant': 'EPUB',
        'file_url': 'https://drive.google.com/uc?export=download&id=YOUR_OTHER_FILE_ID'
    },
}
```

### Shopee API Integration

Complete the placeholder functions in `shopee_client.py`:

1. `fetch_order_and_map(order_id)` - Fetch order from Shopee and map to ebook
2. `mark_order_shipped(order_id)` - Mark order as shipped/fulfilled

Refer to [Shopee Open Platform documentation](https://open.shopee.com/documents) for API details.

## Admin API

### Add Order Manually

```bash
curl -X POST https://your-app.herokuapp.com/admin/add_order \
  -H "Content-Type: application/json" \
  -H "X-Admin-Token: your-admin-token" \
  -d '{
    "order_id": "240101ABCD1234",
    "book_sku": "EBOOK-001",
    "book_title": "My Ebook",
    "variant": "PDF",
    "file_url": "https://drive.google.com/..."
  }'
```

### List Orders

```bash
curl "https://your-app.herokuapp.com/admin/orders?token=your-admin-token"

# Filter by status
curl "https://your-app.herokuapp.com/admin/orders?token=your-admin-token&status=DELIVERED"
```

### View Delivery Logs

```bash
curl "https://your-app.herokuapp.com/admin/logs/ORDER_ID?token=your-admin-token"
```

### Manual Resend (Reset to WAITING)

```bash
curl -X POST https://your-app.herokuapp.com/admin/resend \
  -H "Content-Type: application/json" \
  -H "X-Admin-Token: your-admin-token" \
  -d '{"order_id": "240101ABCD1234"}'
```

## Order Status Flow

```
WAITING → SENDING → DELIVERED
                 ↘ SHIP_FAILED (if Shopee ship fails)
         ↘ WAITING (if email fails)
```

- **WAITING**: Ready for delivery
- **SENDING**: Currently processing (locked for 30s)
- **DELIVERED**: Email sent successfully
- **SHIP_FAILED**: Email sent but Shopee ship failed (manual intervention needed)

## Troubleshooting

### Email not received
1. Check spam/junk folder
2. Verify SendGrid API key is correct
3. Check delivery logs via admin API
4. Verify MAIL_FROM is a verified sender in SendGrid

### Order not found
1. Check if order exists in Shopee with paid status
2. Verify Shopee API credentials are correct
3. Use admin API to manually add the order

### Shopee ship failed
1. Check Shopee API credentials
2. Verify the order status allows shipping
3. Check Heroku logs for error details
4. Order is still marked DELIVERED (email was sent)

## Local Development

```bash
# Clone the repository
git clone <repo-url>
cd shopee-auto-delivery

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env
# Edit .env with your credentials

# Run locally
flask run
```

## License

Private - All rights reserved.
