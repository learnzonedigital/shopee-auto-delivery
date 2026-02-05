# ===========================================================================
#
#   SHOPEE AUTO DELIVERY - SETTINGS
#   
#   PLEASE FILL IN ALL VALUES BELOW
#   This is the ONLY file you need to edit!
#
# ===========================================================================


# ===========================================================================
# 1. SENDGRID EMAIL SETTINGS
# ===========================================================================

# PLEASE FILL IN YOUR SENDGRID API KEY HERE:
# (Get it from: https://sendgrid.com → Settings → API Keys → Create API Key)
SENDGRID_API_KEY = "PLEASE_FILL_IN_YOUR_SENDGRID_API_KEY_HERE"

# PLEASE FILL IN YOUR SENDER EMAIL HERE:
# (This email must be verified in SendGrid → Settings → Sender Authentication)
MAIL_FROM = "PLEASE_FILL_IN_YOUR_EMAIL@example.com"


# ===========================================================================
# 2. SHOPEE API SETTINGS
# ===========================================================================

# PLEASE FILL IN YOUR SHOPEE PARTNER ID HERE:
# (Get it from: Shopee Open Platform → Your App → App ID)
SHOPEE_PARTNER_ID = "PLEASE_FILL_IN_YOUR_PARTNER_ID_HERE"

# PLEASE FILL IN YOUR SHOPEE PARTNER KEY HERE:
# (Get it from: Shopee Open Platform → Your App → Partner Key)
SHOPEE_PARTNER_KEY = "PLEASE_FILL_IN_YOUR_PARTNER_KEY_HERE"

# PLEASE FILL IN YOUR SHOPEE SHOP ID HERE:
# (Get it from: Shopee Seller Centre → Shop Settings)
SHOPEE_SHOP_ID = "PLEASE_FILL_IN_YOUR_SHOP_ID_HERE"

# PLEASE FILL IN YOUR SHOPEE ACCESS TOKEN HERE:
# (Get it after authorizing your app with your shop)
SHOPEE_ACCESS_TOKEN = "PLEASE_FILL_IN_YOUR_ACCESS_TOKEN_HERE"


# ===========================================================================
# 3. ADMIN PASSWORD
# ===========================================================================

# PLEASE FILL IN YOUR ADMIN PASSWORD HERE:
# (Use this password to access admin functions like manual order add)
ADMIN_TOKEN = "PLEASE_FILL_IN_YOUR_ADMIN_PASSWORD_HERE"


# ===========================================================================
# 4. SECRET KEY
# ===========================================================================

# PLEASE FILL IN A RANDOM SECRET KEY HERE:
# (Just type any random text, example: "my-secret-key-abc123")
SECRET_KEY = "PLEASE_FILL_IN_ANY_RANDOM_TEXT_HERE"


# ===========================================================================
# DO NOT CHANGE ANYTHING BELOW THIS LINE
# ===========================================================================
SHOPEE_API_BASE_URL = "https://partner.shopeemobile.com"


# ===========================================================================
# YOUR EBOOK PRODUCTS - NOW MANAGED VIA CSV IMPORT!
# ===========================================================================
#
# You have 1000+ books, so products are now stored in DATABASE.
# 
# HOW TO ADD YOUR PRODUCTS:
#
# 1. Create a CSV file (Excel → Save as CSV) with these columns:
#    item_id,variation_id,book_sku,book_title,variant,file_url
#
# 2. Example CSV content:
#    item_id,variation_id,book_sku,book_title,variant,file_url
#    123456789,111111111,EBOOK-001,My First Book,PDF,https://drive.google.com/file/d/xxx/view
#    123456789,222222222,EBOOK-001,My First Book,EPUB,https://drive.google.com/file/d/yyy/view
#    123456789,333333333,EBOOK-001,My First Book,AUDIOBOOK,https://drive.google.com/file/d/zzz/view
#
# 3. Import via Admin API:
#    POST /admin/products/import?token=YOUR_ADMIN_TOKEN
#    Body: {"csv_data": "item_id,variation_id,..."}
#
# See README.md for more details.
# ===========================================================================
