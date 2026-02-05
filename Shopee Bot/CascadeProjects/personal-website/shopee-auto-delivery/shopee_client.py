import os
import time
import hmac
import hashlib
import requests
from config import Config


def get_product_from_db(item_id, variation_id):
    """Look up product from database instead of hardcoded mapping."""
    from models import Product
    product = Product.query.filter_by(
        item_id=item_id,
        variation_id=variation_id
    ).first()
    
    if product:
        return {
            'book_sku': product.book_sku,
            'book_title': product.book_title,
            'variant': product.variant,
            'file_url': product.file_url
        }
    return None


def _generate_signature(path, timestamp):
    partner_id = Config.SHOPEE_PARTNER_ID
    partner_key = Config.SHOPEE_PARTNER_KEY
    access_token = Config.SHOPEE_ACCESS_TOKEN
    shop_id = Config.SHOPEE_SHOP_ID
    
    base_string = f"{partner_id}{path}{timestamp}{access_token}{shop_id}"
    
    signature = hmac.new(
        partner_key.encode('utf-8'),
        base_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return signature


def _make_request(method, path, params=None, body=None):
    timestamp = int(time.time())
    signature = _generate_signature(path, timestamp)
    
    url = f"{Config.SHOPEE_API_BASE_URL}{path}"
    
    common_params = {
        'partner_id': Config.SHOPEE_PARTNER_ID,
        'timestamp': timestamp,
        'access_token': Config.SHOPEE_ACCESS_TOKEN,
        'shop_id': Config.SHOPEE_SHOP_ID,
        'sign': signature
    }
    
    if params:
        common_params.update(params)
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        if method == 'GET':
            response = requests.get(url, params=common_params, headers=headers, timeout=30)
        else:
            response = requests.post(url, params=common_params, json=body, headers=headers, timeout=30)
        
        return response.json()
    except Exception as e:
        return {'error': str(e)}


def fetch_order_and_map(order_id):
    """
    Fetch order from Shopee API and look up product in database.
    
    PLEASE FILL IN SHOPEE API CODE to get order details.
    The product lookup from database is already done for you.
    """
    
    # ===========================================================================
    # PLEASE FILL IN SHOPEE API CODE HERE:
    # ===========================================================================
    # 
    # Step 1: Call Shopee API to get order details
    # path = '/api/v2/order/get_order_detail'
    # params = {'order_sn_list': order_id}
    # response = _make_request('GET', path, params=params)
    # 
    # Step 2: Check if order is paid (status = READY_TO_SHIP)
    # order = response['response']['order_list'][0]
    # if order['order_status'] != 'READY_TO_SHIP':
    #     return None
    # 
    # Step 3: Get item_id and variation_id from the order
    # item = order['item_list'][0]
    # item_id = item['item_id']
    # variation_id = item['model_id']
    # 
    # Step 4: Look up product in DATABASE (already done for you!)
    # product = get_product_from_db(item_id, variation_id)
    # if product:
    #     return {
    #         'order_id': order_id,
    #         'book_sku': product['book_sku'],
    #         'book_title': product['book_title'],
    #         'variant': product['variant'],
    #         'file_url': product['file_url']
    #     }
    # ===========================================================================
    
    return None


def mark_order_shipped(order_id):
    """
    PLEASE FILL IN SHOPEE API CODE HERE to mark order as shipped.
    For virtual goods/ebooks, this completes the order on Shopee.
    
    Currently returns success (placeholder).
    """
    
    # ===========================================================================
    # PLEASE FILL IN SHOPEE API CODE HERE:
    # ===========================================================================
    # 
    # path = '/api/v2/logistics/ship_order'
    # body = {'order_sn': order_id}
    # response = _make_request('POST', path, body=body)
    # 
    # if response.get('error'):
    #     return (False, response.get('message', 'Ship failed'))
    # 
    # return (True, 'Order shipped')
    # ===========================================================================
    
    return (True, 'Shopee API placeholder - order marked as shipped')


def poll_new_paid_orders():
    """
    (OPTIONAL) Auto-fetch new paid orders from Shopee.
    You don't need this if you use the Admin API to add orders manually.
    """
    return []
