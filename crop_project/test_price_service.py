from price_service import get_crop_price

test_crops = ['muskmelon', 'maize', 'rice', 'pigeonpeas', 'mungbean', 'coffee']

print("=== STARTING PRICE SERVICE DEBUG TEST ===")
for crop in test_crops:
    price = get_crop_price(crop)
    print(f"RESULT: {crop} -> {price}")
    print("=" * 40)
