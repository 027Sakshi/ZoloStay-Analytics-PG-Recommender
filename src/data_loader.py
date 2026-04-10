import pandas as pd
import numpy as np
import random
import os

AREA_CENTROIDS = {
    'Navrangpura': (23.0365, 72.5611), 'Vastrapur': (23.0350, 72.5293),
    'Satellite': (23.0284, 72.5186), 'SG Highway': (23.0080, 72.5030),
    'Prahlad Nagar': (23.0120, 72.5100), 'Bodakdev': (23.0380, 72.5120),
    'Thaltej': (23.0500, 72.5160), 'Gota': (23.0800, 72.5350),
    'Ghatlodiya': (23.0720, 72.5400), 'Chandkheda': (23.1080, 72.5850),
    'Bopal': (23.0330, 72.4640), 'Maninagar': (22.9980, 72.6030),
    'Paldi': (23.0120, 72.5650), 'Ellisbridge': (23.0220, 72.5710)
}

def generate_realistic_name(area, gender, is_branded):
    brands = ['Stanza Living', 'Zolo', 'YourSpace', 'CoLive', 'Ithaca']
    prefixes = ['Shree', 'Om', 'Shiv Shakti', 'Gokuldham', 'Aashray', 'Swaminarayan', 'Siddhi Vinayak', 'Krupa']
    if is_branded:
        suffix = "House" if random.random() > 0.5 else "Residency"
        return f"{random.choice(brands)} ({suffix}) - {area}"
    else:
        suffix = 'Girls PG' if gender == 'Female Only' else 'Boys Hostel' if gender == 'Male Only' else 'PG & Accommodation'
        return f"{random.choice(prefixes)} {suffix}"

def load_or_generate_data():
    data_path = 'data/pg_dataset.csv'
    ratings_path = 'data/ratings.csv'
    
    if os.path.exists(data_path) and os.path.exists(ratings_path):
        return pd.read_csv(data_path), pd.read_csv(ratings_path)
        
    np.random.seed(42)
    random.seed(42)
    
    amenities_list = ['WiFi', 'AC', 'Parking', 'Laundry', 'Gym', 'Meals Included', 'Housekeeping', 'CCTV', 'RO Water']
    rules_list = ["No late entry after 10 PM", "No guests allowed", "No smoking/drinking", "Flexible timings", "Notice period strictly 1 month"]
    
    data = []
    for i in range(1, 151):
        area, (b_lat, b_lon) = random.choice(list(AREA_CENTROIDS.items()))
        lat = b_lat + random.uniform(-0.015, 0.015)
        lon = b_lon + random.uniform(-0.015, 0.015)
        
        gender = random.choice(['Male Only', 'Female Only', 'Female Only', 'Co-ed'])
        is_branded = random.random() > 0.75 
        name = generate_realistic_name(area, gender, is_branded)
        
        room_type = random.choice(['Single Room', 'Double Sharing', 'Triple Sharing', 'Quad Sharing'])
        base_price = random.randint(7000, 16000)
        
        if room_type == 'Single Room': price = int(base_price * 1.6)
        elif room_type == 'Triple Sharing': price = int(base_price * 0.75)
        elif room_type == 'Quad Sharing': price = int(base_price * 0.60)
        else: price = base_price
        
        if is_branded: price += random.randint(1500, 3500)
        price = int(price / 500) * 500
        if random.random() > 0.6: price -= 1
        price = max(price, 5000)
        
        food = 'Veg Only' if random.random() > 0.4 else random.choice(['Both', 'No Food'])
        num_amenities = random.randint(5, 9) if is_branded else random.randint(2, 6)
        pg_amenities = random.sample(amenities_list, k=num_amenities)
        
        calculated_rating = 3.0 + (num_amenities * 0.18) + (0.4 if is_branded else 0) + random.uniform(-0.3, 0.3)
        calculated_rating = round(min(max(calculated_rating, 2.7), 4.9), 1)
        
        pg = {
            'pg_id': i, 'name': name, 'area': area,
            'price': price, 'deposit': price * random.choice([1, 1.5, 2]),
            'notice_period': random.choice(['15 Days', '1 Month', '1 Month']),
            'room_type': room_type, 'gender': gender,
            'food': food, 'amenities': ','.join(pg_amenities),
            'latitude': lat, 'longitude': lon,
            'rating': calculated_rating, 
            
            # --- LOCAL IMAGE RENDER LOGIC ---
            # This cycles perfectly from room_1.jpg up to room_10.jpg
            'image_url': f"assets/images/room_{((i - 1) % 10) + 1}.jpg",
            
            'is_verified': random.random() > 0.4, 
            'rules': " | ".join(random.sample(rules_list, k=random.randint(1, 3))),
            'owner_contact': f"+91-{random.randint(7000000000, 9999999999)}",
            'has_virtual_tour': random.random() > 0.5,
            'review_count': random.randint(5, 120)
        }
        data.append(pg)
        
    df = pd.DataFrame(data)
    
    ratings_data = []
    for user_id in range(1, 60):
        rated_pgs = random.sample(range(1, 151), random.randint(10, 20))
        for pg in rated_pgs:
            true_rating = df[df['pg_id'] == pg]['rating'].values[0]
            user_rating = min(max(int(true_rating + random.uniform(-1.5, 1.5)), 1), 5)
            ratings_data.append({'user_id': user_id, 'pg_id': pg, 'user_rating': user_rating})
            
    ratings_df = pd.DataFrame(ratings_data)
    
    if not os.path.exists('data'): os.makedirs('data')
    df.to_csv(data_path, index=False)
    ratings_df.to_csv(ratings_path, index=False)
    
    return df, ratings_df