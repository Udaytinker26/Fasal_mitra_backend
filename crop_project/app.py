from flask import Flask, request, jsonify
from flask_cors import CORS
import pickle
import os
import pandas as pd
from datetime import datetime, timedelta
from price_service import get_crop_price, mandi_df

app = Flask(__name__)
CORS(app)

# Load trained model
model = pickle.load(open("crop_model.pkl", "rb"))

# Mandi data is now handled by price_service.py

def get_fertilizer_advice(n, p, k, crop):
    """
    Checks Nitrogen (N), Phosphorus (P), and Potassium (K) values
    Returns status, suggestions in Hindi and timing advice.
    """
    advice = []
    
    # 1. Nitrogen (N) logic
    # Thresholds: low < 40, high > 100
    if n < 40:
        n_status = "Kam hai 🔴"
        n_suggestion = f"{crop} ki acchi badhvar ke liye 20 kg Urea prati bigha dalein."
        n_timing = "Pahli sinchai (Top dressing) ke samay."
    elif n > 100:
        n_status = "Zyada hai 🟡"
        n_suggestion = "Nitrogen ki matra adhik hai, Urea ka prayog na karein."
        n_timing = "Agli fasal tak rukein ya organic mulch ka upyog karein."
    else:
        n_status = "Sahi hai 🟢"
        n_suggestion = "Nitrogen ki matra sahi hai. Santulit urvarak ka upyog jari rakhein."
        n_timing = "Koi badlav zaruri nahi."
    
    advice.append({
        "nutrient": "Nitrogen (N)",
        "status": n_status,
        "suggestion": n_suggestion,
        "timing": n_timing
    })

    # 2. Phosphorus (P) logic
    # Thresholds: low < 30, high > 80
    if p < 30:
        p_status = "Kam hai 🔴"
        p_suggestion = f"{crop} ki jadon ki mazbooti ke liye 20 kg SSP ya 10 kg DAP prati bigha dalein."
        p_timing = "Buwai ke samay (Basal dose)."
    elif p > 80:
        p_status = "Zyada hai 🟡"
        p_suggestion = "Phosphorus adhik hai, DAP ya SSP ka prayog kam karein."
        p_timing = "Mitti ki jaanch agle season mein karaein."
    else:
        p_status = "Sahi hai 🟢"
        p_suggestion = "Phosphorus ki sthiti sahi hai."
        p_timing = "Niyamit matra banaye rakhein."

    advice.append({
        "nutrient": "Phosphorus (P)",
        "status": p_status,
        "suggestion": p_suggestion,
        "timing": p_timing
    })

    # 3. Potassium (K) logic
    # Thresholds: low < 20, high > 100
    if k < 20:
        k_status = "Kam hai 🔴"
        k_suggestion = f"{crop} ko bimariyon se bachane ke liye 10 kg MOP (Potash) prati bigha dalein."
        k_timing = "Aakhri jutai ke samay ya buwai par."
    elif k > 100:
        k_status = "Zyada hai 🟡"
        k_suggestion = "Potassium bahut zyada hai, abhi aur potash na dalein."
        k_timing = "Potash yukt khad ka parhej karein."
    else:
        k_status = "Sahi hai 🟢"
        k_suggestion = "Potassium ki paryapt matra hai."
        k_timing = "Koi vishesh badlav nahi."

    advice.append({
        "nutrient": "Potassium (K)",
        "status": k_status,
        "suggestion": k_suggestion,
        "timing": k_timing
    })
    
    return advice

@app.route("/", methods=["GET"])
def home():
    return "🌱 Crop Recommendation API is running!"

@app.route("/predict", methods=["POST"])
def predict():
    data = request.json

    N = float(data["N"])
    P = float(data["P"])
    K = float(data["K"])
    temp = float(data["temperature"])
    hum = float(data["humidity"])
    ph = float(data["ph"])
    rain = float(data["rainfall"])

    features = [[N, P, K, temp, hum, ph, rain]]

    probabilities = model.predict_proba(features)[0]
    crops = model.classes_

    results = []

    for crop, prob in zip(crops, probabilities):
        confidence = round(prob * 100, 2)
        if confidence >= 10:
            results.append({
                "crop": crop,
                "confidence": confidence,
                "price": get_crop_price(crop),
                "level": "Possible Choice"
            })

    if not results:
        top_index = probabilities.argmax()
        results.append({
            "crop": crops[top_index],
            "confidence": round(probabilities[top_index] * 100, 2),
            "price": get_crop_price(crops[top_index]),
            "level": "Best Choice"
        })

    results = sorted(results, key=lambda x: x["confidence"], reverse=True)

    # Get fertilizer advice for the best crop
    best_crop = results[0]["crop"]
    fertilizer_advice = get_fertilizer_advice(N, P, K, best_crop)

    return jsonify({
        "recommendations": results,
        "fertilizer_advice": fertilizer_advice
    })

@app.route("/mandi", methods=["GET"])
def get_mandi_data():
    if mandi_df is None:
        return jsonify({
            "crop": request.args.get("crop", "Unknown"), 
            "markets": [], 
            "message": "Mandi data not available"
        }), 500
    
    crop_query = request.args.get("crop", "").strip()
    if not crop_query:
        return jsonify({"message": "Please provide a crop name"}), 400

    # Filter last 6 months of data
    six_months_ago = datetime.now() - timedelta(days=180)
    
    # Case-insensitive partial matching on Commodity column
    mask = (mandi_df['Arrival_Date'] >= six_months_ago) & \
           (mandi_df['Commodity'].str.contains(crop_query, case=False, na=False))
    
    df_filtered = mandi_df[mask]

    if df_filtered.empty:
        return jsonify({
            "crop": crop_query, 
            "markets": [], 
            "message": "No data found"
        })

    # Group by Market and calculate average Min, Max, Modal prices
    grouped = df_filtered.groupby("Market").agg({
        "Min_Price": "mean",
        "Max_Price": "mean",
        "Modal_Price": "mean",
        "Commodity": "count" # Using Commodity count as records_count
    }).rename(columns={"Commodity": "records_count"})

    # Sort top 5 markets by Modal_Price descending
    top_5 = grouped.sort_values(by="Modal_Price", ascending=False).head(5)

    markets_list = []
    for market, row in top_5.iterrows():
        markets_list.append({
            "market": str(market),
            "min_price": round(float(row["Min_Price"]), 2),
            "max_price": round(float(row["Max_Price"]), 2),
            "modal_price": round(float(row["Modal_Price"]), 2),
            "records_count": int(row["records_count"])
        })

    return jsonify({
        "crop": crop_query.capitalize(),
        "markets": markets_list
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
