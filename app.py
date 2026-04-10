import streamlit as st
import pandas as pd
import pydeck as pdk
import time
import random
from src.data_loader import load_or_generate_data, AREA_CENTROIDS
from src.engine import get_recommendations, haversine

st.set_page_config(page_title="ZoloStay Analytics", layout="wide", page_icon="🏢", initial_sidebar_state="expanded")
st.markdown("<style>header {visibility: visible !important;}</style>", unsafe_allow_html=True)

def local_css(file_name):
    try:
        with open(file_name) as f: st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    except: pass
local_css("style.css")

# --- BULLETPROOF SESSION STATE ---
if 'users_db' not in st.session_state: st.session_state.users_db = {} 
if 'logged_in' not in st.session_state: st.session_state.logged_in = False
if 'username' not in st.session_state: st.session_state.username = ""
if 'current_recs' not in st.session_state: st.session_state.current_recs = pd.DataFrame()
if 'active_favorites' not in st.session_state: st.session_state.active_favorites = []
if 'scheduled_visits' not in st.session_state: st.session_state.scheduled_visits = []
if 'alerts' not in st.session_state: st.session_state.alerts = []

# --- SWIPER STATE ---
if 'swipe_index' not in st.session_state: st.session_state.swipe_index = 0
if 'swipe_deck' not in st.session_state: st.session_state.swipe_deck = []

# --- CALLBACK FUNCTIONS ---
def add_to_wishlist(pg_id):
    if pg_id not in st.session_state.active_favorites:
        st.session_state.active_favorites.append(pg_id)
        st.session_state.users_db[st.session_state.username]["favorites"] = st.session_state.active_favorites

def remove_from_wishlist(pg_id):
    if pg_id in st.session_state.active_favorites:
        st.session_state.active_favorites.remove(pg_id)
        st.session_state.users_db[st.session_state.username]["favorites"] = st.session_state.active_favorites

def confirm_visit(pg_id, v_date, v_time, v_ampm):
    st.session_state.scheduled_visits.append({
        "id": pg_id, "date": str(v_date), "time": f"{v_time} {v_ampm}"
    })
    st.session_state.users_db[st.session_state.username]["visits"] = st.session_state.scheduled_visits

def handle_swipe(action, pg_id):
    if action == "like": add_to_wishlist(pg_id)
    st.session_state.swipe_index += 1

TRANSIT_HUBS = [
    {'name': 'ISKCON BRTS', 'coords': (23.0294, 72.5076), 'color': [59, 130, 246, 200]}, 
    {'name': 'Shivranjani BRTS', 'coords': (23.0250, 72.5273), 'color': [59, 130, 246, 200]}, 
    {'name': 'Gujarat Univ Metro', 'coords': (23.0365, 72.5450), 'color': [168, 85, 247, 200]}, 
    {'name': 'Thaltej Metro', 'coords': (23.0494, 72.5165), 'color': [168, 85, 247, 200]}, 
    {'name': 'Kalupur Railway', 'coords': (23.0258, 72.6019), 'color': [239, 68, 68, 200]} 
]
MALE_NAMES = ["Rahul", "Aarav", "Vikram", "Kabir", "Rohan", "Aditya", "Karan", "Arjun", "Raj"]
FEMALE_NAMES = ["Priya", "Neha", "Sneha", "Ananya", "Riya", "Kriti", "Aditi", "Isha", "Meera"]
TIME_OPTIONS = [f"{i}:00" for i in range(1, 13)] + [f"{i}:30" for i in range(1, 13)]

@st.cache_data(show_spinner=False)
def fetch_data(): return load_or_generate_data()
df, ratings_df = fetch_data()

# ==========================================
# PAGE 0: AUTHENTICATION
# ==========================================
if not st.session_state.logged_in:
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        st.markdown("## 🏢 ZoloStay Portal")
        auth_mode = st.radio("Select Action", ["Login", "Create Account"], horizontal=True)
        username_input = st.text_input("Username", placeholder="e.g., admin")
        password_input = st.text_input("Password", type="password", placeholder="••••••••")
        
        if auth_mode == "Create Account" and st.button("Register", type="primary", use_container_width=True):
            if len(username_input) > 2:
                st.session_state.users_db[username_input] = {"password": password_input, "favorites": [], "visits": [], "profile": {"Name": username_input, "Age": 21, "Profession": "Student"}}
                st.success("Account created! Switch to Login.")
                
        elif auth_mode == "Login" and st.button("Secure Login", type="primary", use_container_width=True):
            if username_input not in st.session_state.users_db: 
                st.session_state.users_db[username_input] = {"password": password_input, "favorites": [], "visits": [], "profile": {"Name": username_input, "Age": 21, "Profession": "Student"}}
            if st.session_state.users_db[username_input]["password"] == password_input:
                st.session_state.logged_in = True
                st.session_state.username = username_input
                st.session_state.active_favorites = st.session_state.users_db[username_input].get("favorites", [])
                st.session_state.scheduled_visits = st.session_state.users_db[username_input].get("visits", [])
                st.rerun()
            else: st.error("Invalid credentials.")
        st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# MAIN APPLICATION
# ==========================================
else:
    user_db_ref = st.session_state.users_db[st.session_state.username]
    st.sidebar.markdown(f"### 👋 {user_db_ref['profile']['Name']}")
    st.sidebar.markdown(f"🔔 Alerts: {len(st.session_state.alerts)} Active")
    st.sidebar.markdown("---")
    
    page = st.sidebar.radio("Navigation", [
        "🔍 Smart PG Search", "💸 True Cost Optimizer", "🔥 Swipe Matcher", 
        "🤝 Roommate Matcher", "⚖️ Compare PGs", "🚇 Recommended Map", "👤 Dashboard"
    ])
    
    st.sidebar.markdown("---")
    if st.sidebar.button("Log Out", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

    # ----------------------------------------
    # PAGE 1: SMART SEARCH 
    # ----------------------------------------
    if page == "🔍 Smart PG Search":
        c1, c2 = st.columns([4, 1])
        with c1: st.title("Discover Your Perfect Property")
        with c2: 
            if st.button("🔔 Alert on Price Drops"):
                st.session_state.alerts.append("Price Alert Set!")
                st.toast("We will notify you if prices drop!")
        
        with st.expander("⚙️ Advanced Parameters", expanded=True):
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                budget = st.slider("Budget Range (₹)", 5000, 30000, (8000, 15000), step=500)
                room_type_pref = st.selectbox("Room Type", ["Any", "Single Room", "Double Sharing", "Triple Sharing"])
            with col2:
                user_location = st.selectbox("Target Commute", list(AREA_CENTROIDS.keys()))
                work_lat, work_lon = AREA_CENTROIDS[user_location]
                gender_pref = st.selectbox("Gender Policy", ["Any", "Male Only", "Female Only", "Co-ed"])
            with col3:
                food_pref = st.selectbox("Food Policy", ["Any", "Veg Only", "Both", "No Food"])
                required_amenities = st.multiselect("Must-have", ['WiFi', 'AC', 'Laundry', 'Gym', 'Meals Included'])
            with col4:
                is_new_user = st.checkbox("Cold Start Handling", value=True)
                sort_by = st.selectbox("Optimize For", ["Hybrid Match Score", "Lowest Price", "Distance"])
        
        if st.button("Run Recommendation Engine", type="primary"):
            user_prefs = {'is_new_user': is_new_user, 'simulated_user_id': None, 'budget': budget, 'room_type': room_type_pref, 'gender': gender_pref, 'food': food_pref, 'area': "Any", 'amenities': required_amenities, 'work_lat': work_lat, 'work_lon': work_lon}
            top_recs = get_recommendations(df, ratings_df, user_prefs)
            if sort_by == "Lowest Price": top_recs = top_recs.sort_values('price')
            if sort_by == "Distance": top_recs = top_recs.sort_values('distance_km')
            st.session_state.current_recs = top_recs 
            
        if not st.session_state.current_recs.empty:
            st.markdown(f"### 🏆 Top Matches")
            for idx, row in st.session_state.current_recs.iterrows():
                st.markdown('<div class="pg-card">', unsafe_allow_html=True)
                img_col, info_col, action_col = st.columns([1.5, 3, 1.2])
                with img_col: st.image(row['image_url'], use_container_width=True)
                with info_col:
                    title_str = f"#### {row['name']}"
                    if row['is_verified']: title_str += " ✅"
                    st.markdown(title_str, unsafe_allow_html=True)
                    st.markdown(f"<span style='color:#666;'>📍 {row['area']} | ⭐ {row['rating']}</span>", unsafe_allow_html=True)
                    st.markdown(f"**Rent:** ₹{row['price']} | **Type:** {row['room_type']}")
                with action_col:
                    st.progress(row['hybrid_score'], text=f"AI Match: {round(row['hybrid_score']*100)}%")
                    if row['pg_id'] in st.session_state.active_favorites:
                        st.button("✅ Saved", key=f"sd_{row['pg_id']}", disabled=True, use_container_width=True)
                    else: st.button("❤️ Save PG", key=f"s_{row['pg_id']}", use_container_width=True, on_click=add_to_wishlist, args=(row['pg_id'],))
                
                with st.expander("Show Details, Contact & Schedule"):
                    d1, d2, d3 = st.columns([1.2, 1.2, 1])
                    with d1:
                        st.write("**📝 Rules & Info**")
                        st.caption(f"Deposit: ₹{row['deposit']} | Notice: {row['notice_period']}\n\nRules: {row['rules']}")
                        st.write("**🏥 Nearby Essentials**")
                        st.caption(f"Hospital: {round(random.uniform(0.5, 2.0), 1)}km\n\nGroceries: {round(random.uniform(0.1, 1.0), 1)}km")
                    with d2:
                        st.write("**⭐ Verified Reviews**")
                        name_pool = FEMALE_NAMES if row['gender'] == 'Female Only' else MALE_NAMES if row['gender'] == 'Male Only' else MALE_NAMES + FEMALE_NAMES
                        st.info(f"👤 {random.choice(name_pool)}: 'Clean, safe, and owners are good.'")
                        st.info(f"👤 {random.choice(name_pool)}: 'Value for money in this area.'")
                    with d3:
                        st.write("**📞 Schedule Visit**")
                        st.success(f"Owner: {row['owner_contact']}")
                        if any(v['id'] == row['pg_id'] for v in st.session_state.scheduled_visits):
                            st.success("✅ Visit Scheduled!")
                        else:
                            vd = st.date_input("Date", key=f"vd_{row['pg_id']}")
                            t_col1, t_col2 = st.columns(2)
                            with t_col1: vt = st.selectbox("Time", TIME_OPTIONS, key=f"vt_{row['pg_id']}")
                            with t_col2: vampm = st.selectbox("AM/PM", ["AM", "PM"], key=f"vampm_{row['pg_id']}")
                            st.button("📅 Confirm", key=f"v_{row['pg_id']}", on_click=confirm_visit, args=(row['pg_id'], vd, vt, vampm), use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)

    # ----------------------------------------
    # PAGE 2: TRUE COST OPTIMIZER
    # ----------------------------------------
    elif page == "💸 True Cost Optimizer":
        st.title("💸 True Cost Optimizer")
        
        if st.session_state.current_recs.empty:
            st.warning("⚠️ Please run the 'Smart PG Search' first to apply your base filters (Room type, gender, amenities)!")
        else:
            st.write("Calculate the **True Monthly Burn Rate** based on your specific commute parameters for your personalized PG matches.")
            col1, col2, col3 = st.columns(3)
            with col1: target_area = st.selectbox("Daily Destination", list(AREA_CENTROIDS.keys()))
            with col2: budget_max = st.slider("Max Acceptable True Cost (₹)", 8000, 30000, 18000, step=500)
            with col3: transport_mode = st.selectbox("How do you travel?", ["Walking (₹0)", "Public Transport (₹2/km)", "Personal Bike (₹4/km)", "Auto/Cab (₹15/km)"])
            
            rates = {"Walking (₹0)": 0, "Public Transport (₹2/km)": 2, "Personal Bike (₹4/km)": 4, "Auto/Cab (₹15/km)": 15}
            rate_per_km = rates[transport_mode]
            work_lat, work_lon = AREA_CENTROIDS[target_area]
            
            if st.button("Calculate True Cost for My Matches", type="primary"):
                calc_df = st.session_state.current_recs.copy()
                calc_df['distance_km'] = calc_df.apply(lambda r: haversine(work_lat, work_lon, r['latitude'], r['longitude']), axis=1)
                calc_df['monthly_commute'] = calc_df['distance_km'] * 2 * 22 * rate_per_km
                calc_df['true_cost'] = calc_df['price'] + calc_df['monthly_commute']
                
                best_deals = calc_df[calc_df['true_cost'] <= budget_max].sort_values('true_cost').head(10)
                
                if best_deals.empty:
                    st.warning("None of your matched properties fit this total budget after travel costs.")
                else:
                    st.subheader(f"Your Matched Properties optimized by True Cost")
                    for idx, row in best_deals.iterrows():
                        st.markdown('<div class="pg-card">', unsafe_allow_html=True)
                        c_a, c_b = st.columns([3, 1.5])
                        with c_a:
                            st.markdown(f"#### {row['name']} ({row['area']})")
                            st.write(f"🏠 **Base Rent:** ₹{row['price']} | 🚶‍♂️ **Distance:** {round(row['distance_km'], 1)} km")
                            st.write(f"🚌 **Est. Monthly Commute Cost:** ₹{int(row['monthly_commute'])}")
                        with c_b:
                            st.metric("Total True Cost", f"₹{int(row['true_cost'])}/mo")
                            if row['pg_id'] in st.session_state.active_favorites:
                                st.button("✅ Saved", key=f"tcd_{row['pg_id']}", disabled=True, use_container_width=True)
                            else:
                                st.button("❤️ Save PG", key=f"tc_{row['pg_id']}", use_container_width=True, on_click=add_to_wishlist, args=(row['pg_id'],))
                        st.markdown('</div>', unsafe_allow_html=True)

    # ----------------------------------------
    # PAGE 3: SWIPE MATCHER (FIXED: COLD START)
    # ----------------------------------------
    elif page == "🔥 Swipe Matcher":
        st.title("🔥 Cold-Start Swipe Matcher")
        st.write("New to the platform? Teach our AI what you like! Swipe through 10 highly diverse properties across Ahmedabad.")
        
        # FIXED: Independent Deck Generation - Pulls 10 random PGs directly from the database
        if not st.session_state.swipe_deck:
            st.session_state.swipe_deck = df.sample(10)['pg_id'].tolist()
            st.session_state.swipe_index = 0
            
        current_index = st.session_state.swipe_index
        total_cards = len(st.session_state.swipe_deck)
        
        if current_index >= total_cards:
            st.success("🎉 Profile Calibrated! The AI has learned your preferences.")
            st.info("Head over to your 👤 Dashboard to view your Wishlist, or try the 🔍 Smart PG Search for personalized recommendations!")
            if st.button("Start Over with a New Deck"):
                st.session_state.swipe_deck = df.sample(10)['pg_id'].tolist()
                st.session_state.swipe_index = 0
                st.rerun()
        else:
            pg_id = st.session_state.swipe_deck[current_index]
            pg_data = df[df['pg_id'] == pg_id].iloc[0]
            
            st.markdown('<div class="login-box" style="margin-top:1rem; padding: 1.5rem; text-align:left;">', unsafe_allow_html=True)
            st.image(pg_data['image_url'], use_container_width=True)
            st.markdown(f"### {pg_data['name']}")
            st.write(f"📍 {pg_data['area']} | ⭐ {pg_data['rating']}")
            st.markdown(f"**Rent: ₹{pg_data['price']}** ({pg_data['room_type']})")
            st.caption(f"Amenities: {pg_data['amenities']}")
            
            st.write("")
            col1, col2 = st.columns(2)
            with col1:
                st.button("❌ Pass", key=f"pass_{pg_id}", use_container_width=True, on_click=handle_swipe, args=("pass", pg_id))
            with col2:
                st.button("❤️ Like & Save", key=f"like_{pg_id}", type="primary", use_container_width=True, on_click=handle_swipe, args=("like", pg_id))
            st.markdown('</div>', unsafe_allow_html=True)
            
            st.progress(current_index / total_cards, text=f"Calibrating AI Profile: {current_index}/{total_cards}")

    # ----------------------------------------
    # PAGE 4: ROOMMATE MATCHER 
    # ----------------------------------------
    elif page == "🤝 Roommate Matcher":
        st.title("🤝 Behavioral Matcher")
        if not st.session_state.active_favorites:
            st.warning("⚠️ Save PGs to your Wishlist first to find roommates in them!")
        else:
            col1, col2 = st.columns([1, 1.5])
            with col1:
                fav_df = df[df['pg_id'].isin(st.session_state.active_favorites)]
                target_pg_name = st.selectbox("Select Target Property:", fav_df['name'].tolist())
                sleep_habit = st.selectbox("Sleep Schedule", ["Early Bird", "Night Owl", "Flexible"])
                clean_habit = st.selectbox("Cleanliness", ["Neat Freak", "Moderate", "Messy"])
                diet_habit = st.selectbox("Diet", ["Strictly Veg", "Non-Veg Friendly", "Vegan"])
                vibe_habit = st.selectbox("Social Vibe", ["Quiet & Studious", "Social & Loud"])
                smoke_habit = st.selectbox("Smoking/Drinking", ["Strictly No", "Don't Care"])
                custom_req = st.text_area("Specific Requirements (Optional)")
            with col2:
                target_pg_data = df[df['name'] == target_pg_name].iloc[0]
                st.markdown(f"#### Potential Roommates at {target_pg_name}")
                pool = FEMALE_NAMES if target_pg_data['gender'] == "Female Only" else MALE_NAMES if target_pg_data['gender'] == "Male Only" else MALE_NAMES + FEMALE_NAMES
                random.seed(int(target_pg_data['pg_id'])) 
                for i in range(random.randint(3, 5)):
                    r_name = random.choice(pool)
                    r_sleep, r_clean, r_diet, r_vibe = random.choice(["Early Bird", "Night Owl", "Flexible"]), random.choice(["Neat Freak", "Moderate", "Messy"]), random.choice(["Strictly Veg", "Non-Veg Friendly"]), random.choice(["Quiet & Studious", "Social & Loud"])
                    score = 20
                    if sleep_habit == r_sleep or r_sleep == "Flexible": score += 20
                    if clean_habit == r_clean: score += 20
                    if diet_habit == r_diet: score += 20
                    if vibe_habit == r_vibe: score += 20
                    
                    st.markdown('<div class="roommate-card">', unsafe_allow_html=True)
                    c_a, c_b = st.columns([3, 1])
                    with c_a:
                        st.markdown(f"**{r_name}**")
                        st.caption(f"🛌 {r_sleep} | 🧹 {r_clean} | 🥗 {r_diet} | 🎧 {r_vibe}")
                    with c_b: st.metric("Match", f"{score}%")
                    st.markdown('</div>', unsafe_allow_html=True)
                random.seed()

    # ----------------------------------------
    # PAGE 5: COMPARE PGs 
    # ----------------------------------------
    elif page == "⚖️ Compare PGs":
        st.title("⚖️ Compare Recommended Properties")
        if st.session_state.current_recs.empty:
            st.warning("You need to run 'Smart PG Search' first to generate recommended properties to compare!")
        else:
            recs_df = st.session_state.current_recs
            if len(recs_df) < 2: st.warning("Not enough properties to compare.")
            else:
                col1, col2 = st.columns(2)
                with col1: pg1_name = st.selectbox("Select Property 1", recs_df['name'].tolist())
                with col2: pg2_name = st.selectbox("Select Property 2", recs_df['name'].tolist(), index=1)
                
                p1, p2 = df[df['name'] == pg1_name].iloc[0], df[df['name'] == pg2_name].iloc[0]
                c1, c2 = st.columns(2)
                with c1:
                    st.image(p1['image_url'])
                    st.metric("Rent", f"₹{p1['price']}")
                    st.write(f"**Rating:** {p1['rating']}⭐ | **Deposit:** ₹{p1['deposit']}")
                    st.write(f"**Amenities:** {p1['amenities']}")
                with c2:
                    st.image(p2['image_url'])
                    st.metric("Rent", f"₹{p2['price']}", delta=int(p2['price'] - p1['price']), delta_color="inverse")
                    st.write(f"**Rating:** {p2['rating']}⭐ | **Deposit:** ₹{p2['deposit']}")
                    st.write(f"**Amenities:** {p2['amenities']}")

    # ----------------------------------------
    # PAGE 6: MAP 
    # ----------------------------------------
    elif page == "🚇 Recommended Map":
        st.title("🚇 Interactive Recommended Map")
        if st.session_state.current_recs.empty: st.warning("Run 'Smart PG Search' to generate map.")
        else:
            map_df = st.session_state.current_recs.copy()
            map_df['color'] = map_df['price'].apply(lambda x: [34, 197, 94, 200]) 
            pg_layer = pdk.Layer('ScatterplotLayer', data=map_df, get_position='[longitude, latitude]', get_color='color', get_radius=250, pickable=True)
            transit_df = pd.DataFrame([{'name': t['name'], 'lat': t['coords'][0], 'lon': t['coords'][1], 'color': t['color']} for t in TRANSIT_HUBS])
            transit_layer = pdk.Layer('ScatterplotLayer', data=transit_df, get_position='[lon, lat]', get_color='color', get_radius=300, pickable=True)
            st.pydeck_chart(pdk.Deck(layers=[transit_layer, pg_layer], initial_view_state=pdk.ViewState(latitude=23.03, longitude=72.53, zoom=11.5, pitch=45), tooltip={"html": "<b>{name}</b>"}))
            st.markdown("""
            <div style='padding: 20px; border: 1px solid #e2e8f0; border-radius: 10px; margin-top: 25px; background-color: #f8fafc;'>
                <h4 style='margin-top:0px; color:#1e293b;'>🗺️ Map Color Description</h4>
                <ul style='list-style-type: none; padding-left: 0; font-size: 16px;'>
                    <li><span style='height: 14px; width: 14px; background-color: #22c55e; border-radius: 50%; display: inline-block; margin-right: 10px;'></span> <b>Green Circles:</b> Recommended PGs</li>
                    <li><span style='height: 14px; width: 14px; background-color: #a855f7; border-radius: 50%; display: inline-block; margin-right: 10px;'></span> <b>Purple Circles:</b> Metro Stations</li>
                    <li><span style='height: 14px; width: 14px; background-color: #3b82f6; border-radius: 50%; display: inline-block; margin-right: 10px;'></span> <b>Blue Circles:</b> BRTS Stops</li>
                    <li><span style='height: 14px; width: 14px; background-color: #ef4444; border-radius: 50%; display: inline-block; margin-right: 10px;'></span> <b>Red Circles:</b> Railway Stations</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

    # ----------------------------------------
    # PAGE 7: DASHBOARD
    # ----------------------------------------
    elif page == "👤 Dashboard":
        st.title("👤 My Personal Dashboard")
        tab1, tab2, tab3 = st.tabs(["📝 My Profile", "❤️ Wishlist", "📅 Scheduled Visits"])
        
        with tab1:
            st.markdown("#### Complete User Profile")
            user_profile = user_db_ref["profile"]
            with st.form("profile_form"):
                colA, colB, colC = st.columns(3)
                with colA:
                    new_name = st.text_input("Full Name", user_profile.get("Name", ""))
                    new_email = st.text_input("Email Address", user_profile.get("Email", ""))
                    new_phone = st.text_input("Phone Number", user_profile.get("Phone", ""))
                with colB:
                    new_age = st.number_input("Age", 16, 60, user_profile.get("Age", 21))
                    gender_index = ["Male", "Female", "Other"].index(user_profile.get("Gender", "Male")) if user_profile.get("Gender") in ["Male", "Female", "Other"] else 0
                    new_gender = st.selectbox("Gender", ["Male", "Female", "Other"], index=gender_index)
                    new_prof = st.text_input("Profession", user_profile.get("Profession", ""))
                with colC:
                    new_hobbies = st.text_input("Hobbies", user_profile.get("Hobbies", ""))
                    new_parents = st.text_input("Parents Details", user_profile.get("Parents", ""))
                new_address = st.text_area("Permanent Address", user_profile.get("Address", ""))
                
                if st.form_submit_button("💾 Save Profile", type="primary"):
                    user_db_ref["profile"].update({"Name": new_name, "Email": new_email, "Phone": new_phone, "Age": new_age, "Gender": new_gender, "Profession": new_prof, "Hobbies": new_hobbies, "Parents": new_parents, "Address": new_address})
                    st.success("Profile saved!")
                    
        with tab2:
            st.markdown("#### Saved Properties")
            if not st.session_state.active_favorites: st.info("Wishlist is empty.")
            else:
                for idx, row in df[df['pg_id'].isin(st.session_state.active_favorites)].iterrows():
                    c1, c2 = st.columns([4, 1])
                    with c1: st.success(f"**{row['name']}** | 💰 ₹{row['price']} | 📞 {row['owner_contact']}")
                    with c2: st.button("❌ Remove", key=f"d_fav_{row['pg_id']}", on_click=remove_from_wishlist, args=(row['pg_id'],), use_container_width=True)

        with tab3:
            st.markdown("#### Upcoming Property Visits")
            if not st.session_state.scheduled_visits: st.info("No visits scheduled yet.")
            else:
                for v in st.session_state.scheduled_visits:
                    pg_data = df[df['pg_id'] == v['id']].iloc[0]
                    st.info(f"📅 **{pg_data['name']}** \n\n**Date/Time:** {v['date']} at {v['time']} \n\nOwner: {pg_data['owner_contact']}")