import os
from typing import Optional
from config import KEYS_DIR

os.makedirs(KEYS_DIR, exist_ok=True)

def get_key(keys_file: str) -> Optional[str]:
    filepath = os.path.join(KEYS_DIR, keys_file)
    if not os.path.exists(filepath):
        return None
    
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]
    
    if not lines:
        return None
    
    key = lines[0]
    lines = lines[1:]
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    
    return key

def add_key(keys_file: str, key: str):
    filepath = os.path.join(KEYS_DIR, keys_file)
    with open(filepath, 'a', encoding='utf-8') as f:
        f.write(key.strip() + '\n')

def count_keys(keys_file: str) -> int:
    filepath = os.path.join(KEYS_DIR, keys_file)
    if not os.path.exists(filepath):
        return 0
    
    with open(filepath, 'r', encoding='utf-8') as f:
        return len([line for line in f.readlines() if line.strip()])
