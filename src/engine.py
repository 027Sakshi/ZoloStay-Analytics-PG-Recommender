import pandas as pd
import numpy as np
import math
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.neighbors import NearestNeighbors

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0 
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def get_cf_scores(ratings_df, simulated_user_id, all_pg_ids):
    user_item_matrix = ratings_df.pivot(index='user_id', columns='pg_id', values='user_rating').fillna(0)
    
    if simulated_user_id not in user_item_matrix.index:
        mean_ratings = ratings_df.groupby('pg_id')['user_rating'].mean()
        return [mean_ratings.get(pid, 3.0) / 5.0 for pid in all_pg_ids]
    
    knn = NearestNeighbors(metric='cosine', algorithm='brute', n_neighbors=5)
    knn.fit(user_item_matrix)
    
    user_index = user_item_matrix.index.get_loc(simulated_user_id)
    distances, indices = knn.kneighbors(user_item_matrix.iloc[user_index, :].values.reshape(1, -1))
    similar_users = user_item_matrix.iloc[indices.flatten()[1:]] 
    
    cf_scores = []
    for pid in all_pg_ids:
        if pid in similar_users.columns:
            score = similar_users[pid][similar_users[pid] > 0].mean()
            cf_scores.append((score if not pd.isna(score) else 3.0) / 5.0)
        else:
            cf_scores.append(0.6) 
    return cf_scores

def get_recommendations(df, ratings_df, user_prefs):
    filtered_df = df[(df['price'] >= user_prefs['budget'][0]) & (df['price'] <= user_prefs['budget'][1])].copy()
    
    if user_prefs['room_type'] != "Any":
        filtered_df = filtered_df[filtered_df['room_type'] == user_prefs['room_type']]
    if user_prefs['gender'] != "Any":
        filtered_df = filtered_df[filtered_df['gender'] == user_prefs['gender']]
    if user_prefs['food'] != "Any":
        filtered_df = filtered_df[filtered_df['food'].str.contains(user_prefs['food']) | (filtered_df['food'] == 'Both')]
    
    if filtered_df.empty: return pd.DataFrame()

    filtered_df['distance_km'] = filtered_df.apply(
        lambda row: haversine(user_prefs['work_lat'], user_prefs['work_lon'], row['latitude'], row['longitude']), axis=1
    )
    filtered_df['dist_score'] = np.clip(1 - (filtered_df['distance_km'] / 15.0), 0, 1)

    filtered_df['amenity_list'] = filtered_df['amenities'].apply(lambda x: str(x).split(','))
    mlb = MultiLabelBinarizer()
    amenity_matrix = mlb.fit_transform(filtered_df['amenity_list'])
    
    user_profile = np.zeros(len(mlb.classes_))
    for amenity in user_prefs['amenities']:
        if amenity in mlb.classes_:
            idx = list(mlb.classes_).index(amenity)
            user_profile[idx] = 1
            
    if len(user_prefs['amenities']) > 0:
        filtered_df['cbf_score'] = cosine_similarity(amenity_matrix, user_profile.reshape(1, -1)).flatten()
    else:
        filtered_df['cbf_score'] = 1.0

    if user_prefs['is_new_user']:
        pg_mean_ratings = ratings_df.groupby('pg_id')['user_rating'].mean().to_dict()
        filtered_df['cf_score'] = [pg_mean_ratings.get(pid, 3.0) / 5.0 for pid in filtered_df['pg_id']]
    else:
        filtered_df['cf_score'] = get_cf_scores(ratings_df, user_prefs.get('simulated_user_id', 1), filtered_df['pg_id'].tolist())

    W_CBF, W_DIST, W_RATING = 0.4, 0.3, 0.1
    W_CF = 0.2 if user_prefs['is_new_user'] else 0.4 

    filtered_df['hybrid_score'] = (
        (filtered_df['cbf_score'] * W_CBF) + (filtered_df['cf_score'] * W_CF) +
        (filtered_df['dist_score'] * W_DIST) + ((filtered_df['rating'] / 5.0) * W_RATING)
    )
    
    return filtered_df.sort_values(by='hybrid_score', ascending=False).head(10)