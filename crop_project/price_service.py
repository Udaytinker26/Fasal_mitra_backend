import pandas as pd
import os
import re
CSV_PATH = "mandi_data.csv"
def simplify_text(text):
    if not isinstance(text, str):
        return ""
    return re.sub(r'[^a-zA-Z0-0]', '', text).lower()
def load_data():
    if not os.path.exists(CSV_PATH):
        print(f"DEBUG: CSV NOT FOUND at {CSV_PATH}")
        return None
    try:
        print(f"DEBUG: Loading CSV from {CSV_PATH}...")
        df = pd.read_csv(CSV_PATH, low_memory=False)
        print(f"DEBUG: CSV Loaded. Rows: {df.shape[0]}")
        df['Commodity_Raw'] = df['Commodity'].astype(str)
        df['Commodity_Cleaned'] = df['Commodity_Raw'].str.lower().str.strip()
        df['Commodity_Simple'] = df['Commodity_Raw'].apply(simplify_text)
        df['Modal_Price'] = pd.to_numeric(df['Modal_Price'], errors='coerce')
        initial_count = len(df)
        df = df.dropna(subset=['Modal_Price'])
        print(f"DEBUG: Rows after dropping NaN prices: {len(df)} (Dropped {initial_count - len(df)})")
        
        return df
    except Exception as e:
        print(f"DEBUG: Loading ERROR: {e}")
        return None

mandi_df = load_data()
CROP_MAP = {
    "muskmelon": "karbuja",
    "mungbean": "moong",
    "pigeonpeas": "arhar",
    "mothbeans": "moath",
    "blackgram": "blackgram",
    "lentil": "masur",
    "papaya": "papaya",
    "apple": "apple",
    "banana": "banana",
    "watermelon": "watermelon"
}

def get_crop_price(crop_name):
    if mandi_df is None:
        print("DEBUG: get_crop_price called but mandi_df is None")
        return None
        
    print(f"\nDEBUG: --- Looking for crop: '{crop_name}' ---")
    target = str(crop_name).lower().strip()
    target_simple = simplify_text(target)
    if target in CROP_MAP:
        search_term = CROP_MAP[target]
        print(f"DEBUG: Found in map: '{target}' -> '{search_term}'")
        search_simple = simplify_text(search_term)
    else:
        search_simple = target_simple
    res = mandi_df[mandi_df['Commodity_Cleaned'] == target]
    if not res.empty:
        price = round(float(res['Modal_Price'].mean()), 2)
        print(f"DEBUG: Exact match found! Avg Price: {price}")
        return price
    res = mandi_df[mandi_df['Commodity_Simple'].str.contains(search_simple, na=False)]
    if not res.empty:
        price = round(float(res['Modal_Price'].mean()), 2)
        print(f"DEBUG: Simple/Partial match found ('{search_simple}')! Avg Price: {price}")
        matches_found = res['Commodity_Raw'].unique()[:3]
        print(f"DEBUG: Matched commodities in CSV: {matches_found}")
        return price
    print(f"DEBUG: No match found for '{crop_name}'")
    return None