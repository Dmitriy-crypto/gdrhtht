import json
import os
from typing import Dict, List, Optional
from config import DATA_DIR, CATEGORIES_FILE, PRODUCTS_FILE, ORDERS_FILE

os.makedirs(DATA_DIR, exist_ok=True)

def load_json(filename: str, default: any = None) -> any:
    filepath = os.path.join(DATA_DIR, filename)
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    return default if default is not None else {}

def save_json(filename: str, data: any):
    filepath = os.path.join(DATA_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_categories() -> Dict:
    return load_json(CATEGORIES_FILE, {})

def save_categories(categories: Dict):
    save_json(CATEGORIES_FILE, categories)

def add_category(category_id: str, name: str):
    categories = get_categories()
    categories[category_id] = {'name': name, 'products': []}
    save_categories(categories)

def get_products() -> Dict:
    return load_json(PRODUCTS_FILE, {})

def save_products(products: Dict):
    save_json(PRODUCTS_FILE, products)

def add_product(product_id: str, category_id: str, name: str, price: float, keys_file: str, photo_file_id: str = None):
    products = get_products()
    products[product_id] = {
        'category_id': category_id,
        'name': name,
        'price': price,
        'keys_file': keys_file,
        'photo_file_id': photo_file_id
    }
    save_products(products)
    
    categories = get_categories()
    if category_id in categories:
        if product_id not in categories[category_id]['products']:
            categories[category_id]['products'].append(product_id)
        save_categories(categories)

def get_orders() -> Dict:
    return load_json(ORDERS_FILE, {})

def save_orders(orders: Dict):
    save_json(ORDERS_FILE, orders)

def create_order(order_id: str, user_id: int, product_id: str, status: str = 'pending'):
    orders = get_orders()
    orders[order_id] = {
        'user_id': user_id,
        'product_id': product_id,
        'status': status,
        'topic_id': None
    }
    save_orders(orders)
    return orders[order_id]

def update_order(order_id: str, **kwargs):
    orders = get_orders()
    if order_id in orders:
        orders[order_id].update(kwargs)
        save_orders(orders)
        return orders[order_id]
    return None

def get_order(order_id: str) -> Optional[Dict]:
    orders = get_orders()
    return orders.get(order_id)

def get_order_by_topic(topic_id: int) -> Optional[Dict]:
    orders = get_orders()
    for oid, data in orders.items():
        if data.get("topic_id") == topic_id:
            result = data.copy()
            result["_id"] = oid
            return result
    return None
