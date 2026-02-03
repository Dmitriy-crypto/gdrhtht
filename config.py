import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN', '')
ADMIN_IDS = list(map(int, os.getenv('ADMIN_IDS', '').split(','))) if os.getenv('ADMIN_IDS') else []
GROUP_ID = int(os.getenv('GROUP_ID', '0'))
CHANNEL_ID = os.getenv('CHANNEL_ID', '')
BOT_CHANNEL_LINK = 'https://t.me/NEFFEXn1_BOT'

OZON_CARD = '2204320697603522'
OZON_PHONE = '89086846535'

VTB_CARD = '2200241860481914'
VTB_PHONE = '89086846535'

CRYPTO_LINK = 't.me/send?start=IVbNqFEEOw6I'

DATA_DIR = 'data'
KEYS_DIR = 'keys'
ORDERS_FILE = 'orders.json'
CATEGORIES_FILE = 'categories.json'
PRODUCTS_FILE = 'products.json'
