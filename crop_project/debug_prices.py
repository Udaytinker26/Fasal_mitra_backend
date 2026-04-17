import pandas as pd
import os

CSV_PATH = "mandi_data.csv"

def debug_csv():
    if not os.path.exists(CSV_PATH):
        print(f"Error: {CSV_PATH} not found!")
        return

    print("--- 1. Loading CSV ---")
    try:
        # Using low_memory=False to avoid DtypeWarning on large CSV
        df = pd.read_csv(CSV_PATH, low_memory=False)
        print(f"CSV loaded successfully. Shape: {df.shape}")
        
        print("\n--- 2. First 5 Rows ---")
        print(df.head())
        
        print("\n--- 3. Column Names ---")
        print(df.columns.tolist())
        
        print("\n--- 4. Column Data Types ---")
        print(df.dtypes)
        
        print("\n--- 5. Unique Commodities (First 50) ---")
        # Let's see raw values first to check for whitespace/case
        raw_unique = df['Commodity'].unique()[:50]
        print(raw_unique)
        
        print("\n--- 6. Cleaning Commodity Column ---")
        # Convert to string first to handle any mixed types
        df['Commodity_Cleaned'] = df['Commodity'].astype(str).str.lower().str.strip()
        
        # Test crops common in ML model
        # The ML model in app.py uses labels from Crop_recommendation.csv
        test_crops = ['muskmelon', 'maize', 'coffee', 'rice', 'pomegranate', 'banana', 'mango']
        
        print("\n--- 7. Testing Matching Logic ---")
        for crop in test_crops:
            exact_match = df[df['Commodity_Cleaned'] == crop]
            # Check for partial matches or matches with parenthetical text
            # e.g., "muskmelon(other)"
            partial_matches = df[df['Commodity_Cleaned'].str.contains(crop, na=False)]['Commodity_Cleaned'].unique()
            
            print(f"Testing for input: '{crop}'")
            print(f"  - Exact Matches count: {len(exact_match)}")
            if len(partial_matches) > 0:
                print(f"  - Similar values found in CSV: {partial_matches}")
            
            if not exact_match.empty:
                avg_price = pd.to_numeric(exact_match['Modal_Price'], errors='coerce').mean()
                print(f"  - Avg Price for exact match: {avg_price}")
            print("-" * 20)
                
    except Exception as e:
        print(f"Error during debug: {e}")

if __name__ == "__main__":
    debug_csv()
