# 🏡 ZoloStay Analytics | AI-Powered PG Recommendation Engine

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.0%2B-red)
![Machine Learning](https://img.shields.io/badge/Machine%20Learning-Hybrid%20Engine-brightgreen)

## 📌 Overview

**ZoloStay Analytics** is a machine learning-powered PG (Paying Guest) recommendation system built for students and young professionals in Ahmedabad.  

It acts as a **virtual real estate advisor** by combining multiple algorithms to understand user preferences, optimize commute costs, match amenities, and predict roommate compatibility.

---

## ✨ Features

- 🔥 Swipe-based preference learning (Cold Start Solution)  
- 🧠 Hybrid Recommendation Engine with Match Score  
- 💸 True Cost Optimizer (Rent + Commute)  
- 🤝 Roommate Compatibility Matching  
- 🚇 Interactive Transit Map (Metro & BRTS)  
- 👤 Personal Dashboard (Wishlist & Visits)

---

## ⚙️ How It Works

- **Rule-Based Filtering** → Removes invalid properties  
- **Haversine Distance** → Calculates commute distance  
- **Cosine Similarity** → Matches amenities  
- **KNN (Collaborative Filtering)** → Learns from similar users  

---

## 🛠️ Tech Stack

- Streamlit  
- Pandas, NumPy  
- Scikit-learn  
- PyDeck, Plotly  

---

## 🚀 Run Locally (Quick Setup)

```bash
# 1. Clone repository
git clone https://github.com/YOUR_USERNAME/ZoloStay-Analytics-PG-Recommender.git
cd ZoloStay-Analytics-PG-Recommender

# 2. Create virtual environment
python -m venv venv

# 3. Activate environment
# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt
# (or manually)
pip install streamlit pandas numpy scikit-learn pydeck plotly

# 5. Run the app
streamlit run app.py
