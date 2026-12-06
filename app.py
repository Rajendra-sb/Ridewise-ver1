from __future__ import annotations
import base64, hashlib, hmac, io, os, re, sqlite3
from datetime import date, datetime, time
from pathlib import Path
import joblib, numpy as np, pandas as pd, pdfplumber, requests, streamlit as st
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from dotenv import load_dotenv
load_dotenv()
ROOT=Path(__file__).resolve().parent; DB=ROOT/'db.sqlite3'
DAY_MODEL=joblib.load(ROOT/'predictor/models/bike_demand_day_model.pkl'); HOUR_MODEL=joblib.load(ROOT/'predictor/models/bike_demand_hour_model.pkl')
SEASONS={'Spring':1,'Summer':2,'Fall':3,'Winter':4}; WEATHER={'Clear / few clouds':1,'Mist / cloudy':2,'Light rain or snow':3,'Heavy rain':4}
STATIONS=[('Central Station',12.9716,77.5946,18,30),('Cubbon Park',12.9763,77.5929,12,20),('MG Road',12.9756,77.6066,8,18),('Indiranagar',12.9784,77.6408,14,24),('Jayanagar',12.9250,77.5838,9,20),('Vidhana Soudha',12.9797,77.5907,6,16)]
st.set_page_config(page_title='RideWise',page_icon='🚲',layout='wide')
def get_secret(name):
    try:
        value = st.secrets.get(name)
    except Exception:
        value = None
    return value or os.getenv(name)
st.markdown("""
<style>
.stApp {
    background: #f5f7f2;
    color: #18352b;
}
[data-testid="stSidebar"] {
    background: #12382c;
}
[data-testid="stSidebar"] * {
    color: white;
}
h1, h2, h3 {
    color: #183d30;
}
[data-testid="stMetric"] {
    background: white;
    padding: 22px;
    border-radius: 16px;
    border: 1px solid #e3eae2;
    box-shadow: 0 4px 15px rgba(0,0,0,0.04);
}
.stButton > button {
    background: #176b4b;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 10px 20px;
    font-weight: 600;
}
.stButton > button:hover {
    background: #104d37;
    color: white;
}
.hero {
    background: linear-gradient(120deg, #12382c, #247653);
    padding: 48px 38px;
    border-radius: 22px;
    color: white;
    margin-bottom: 25px;
}
.hero h1 {
    color: white;
    font-size: 43px;
}
.hero p {
    color: #e0eee6;
    font-size: 17px;
}
.section-card {
    background: white;
    border-radius: 16px;
    padding: 22px;
    border: 1px solid #e5ebe5;
    min-height: 130px;
}
.ride-card {
    background: white;
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #e3eae2;
    margin: 10px 0;
}
.small-label {
    color: #718278;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)
def db():
 c=sqlite3.connect(DB,timeout=15); c.row_factory=sqlite3.Row; return c
def setup():
 with db() as c:
  c.execute("CREATE TABLE IF NOT EXISTS auth_user(id INTEGER PRIMARY KEY AUTOINCREMENT,password TEXT NOT NULL,last_login TEXT,is_superuser INTEGER NOT NULL DEFAULT 0,username TEXT NOT NULL UNIQUE,last_name TEXT NOT NULL DEFAULT '',email TEXT NOT NULL DEFAULT '',is_staff INTEGER NOT NULL DEFAULT 0,is_active INTEGER NOT NULL DEFAULT 1,date_joined TEXT NOT NULL,first_name TEXT NOT NULL DEFAULT '')")
  c.execute("CREATE TABLE IF NOT EXISTS predictor_reservation(id INTEGER PRIMARY KEY AUTOINCREMENT,station TEXT NOT NULL,date DATE NOT NULL,time TIME NOT NULL,duration INTEGER NOT NULL,num_bikes INTEGER NOT NULL,total_amount DECIMAL NOT NULL,created_at TEXT NOT NULL,user_id INTEGER NOT NULL)")
  c.execute("CREATE TABLE IF NOT EXISTS predictor_review(id INTEGER PRIMARY KEY AUTOINCREMENT,comment TEXT NOT NULL,created_at TEXT NOT NULL,user_id INTEGER NOT NULL)")
setup()
def hashpw(p):
 s=base64.b64encode(os.urandom(12)).decode().rstrip('='); d=base64.b64encode(hashlib.pbkdf2_hmac('sha256',p.encode(),s.encode(),600000)).decode(); return f'pbkdf2_sha256$600000${s}${d}'
def validpw(p,h):
 try:
  a,n,s,d=h.split('$',3); return a=='pbkdf2_sha256' and hmac.compare_digest(base64.b64encode(hashlib.pbkdf2_hmac('sha256',p.encode(),s.encode(),int(n))).decode(),d)
 except Exception:return False
def user():
 if not st.session_state.get('uid'):return None
 with db() as c:return c.execute('SELECT id,username,email FROM auth_user WHERE id=? AND is_active=1',(st.session_state.uid,)).fetchone()
def gate():
 if not user():st.info('Please log in to use this section.');return False
 return True
def auth_page(create=False):
 st.title('Create your RideWise account' if create else 'Welcome back')
 with st.form('auth'):
  name=st.text_input('Username'); email=st.text_input('Email') if create else ''; pw=st.text_input('Password',type='password'); confirm=st.text_input('Confirm password',type='password') if create else ''; go=st.form_submit_button('Create account' if create else 'Login',use_container_width=True)
 if go:
  if create:
   if not name.strip() or not email.strip() or len(pw)<8:st.error('Enter a username and email, and use a password with at least 8 characters.')
   elif pw!=confirm:st.error('Passwords do not match.')
   else:
    try:
     with db() as c:c.execute('INSERT INTO auth_user(password,username,email,date_joined) VALUES(?,?,?,?)',(hashpw(pw),name.strip(),email.strip(),datetime.now().isoformat()))
     st.success('Account created. Select Login from the sidebar.')
    except sqlite3.IntegrityError:st.error('That username is already in use.')
  else:
   with db() as c:r=c.execute('SELECT id,password,is_active FROM auth_user WHERE username=?',(name.strip(),)).fetchone()
   if r and r['is_active'] and validpw(pw,r['password']):st.session_state.uid=r['id'];st.session_state.page='Dashboard';st.rerun()
   else:st.error('Username or password is incorrect.')
def home():
    st.markdown("""
    <div class="hero">
        <h1>🚲 RideWise</h1>
        <h2 style="color:white;">
            Explore the city. Enjoy the journey.
        </h2>
        <p>
            Discover new places, book your bicycle,
            and experience smarter urban travel.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("## Welcome to RideWise")
    st.write(
        "Your smart bicycle rental platform. "
        "Plan your ride, explore stations and enjoy the city."
    )

    # Main images
    c1, c2 = st.columns(2)

    with c1:
        f = ROOT / "static/predictor/images/city_explore.jpg"
        if f.exists():
            st.image(str(f), use_container_width=True)

    with c2:
        f = ROOT / "static/predictor/images/riding_friends.jpg"
        if f.exists():
            st.image(str(f), use_container_width=True)

    st.markdown("## Why Choose RideWise?")

    a, b, c = st.columns(3)

    with a:
        st.markdown("""
        <div class="section-card">
            <h3>🚲 Easy Rentals</h3>
            <p>Book your bicycle easily and quickly.</p>
        </div>
        """, unsafe_allow_html=True)

    with b:
        st.markdown("""
        <div class="section-card">
            <h3>📍 Find Stations</h3>
            <p>Explore bicycle stations around the city.</p>
        </div>
        """, unsafe_allow_html=True)

    with c:
        st.markdown("""
        <div class="section-card">
            <h3>📊 Smart Forecasts</h3>
            <p>Explore daily and hourly bicycle demand.</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("## Start Your Journey")

    left, right = st.columns(2)

    with left:
        if st.button("🔐 Login", use_container_width=True):
            st.session_state.page = "Login"
            st.rerun()

    with right:
        if st.button("✨ Create Account",
                     use_container_width=True):
            st.session_state.page = "Create account"
            st.rerun()

    st.markdown("---")

    st.markdown("""
    <div style="text-align:center; padding:20px;">
        <h3>🚲 RideWise</h3>
        <p>Smart Mobility. Better Journeys.</p>
        <p>© 2026 RideWise Bicycle Rental</p>
    </div>
    """, unsafe_allow_html=True)
def features(d, s, w, temp, hum, wind, h=None):
    wd = d.weekday()

    a = [
        s,
        d.year - 2011,
        d.month
    ]

    if h is not None:
        a.append(h)

    a.extend([
        0,
        wd,
        int(wd < 5),
        w,
        temp,
        temp,
        hum,
        wind,
        wd,
        int(wd >= 5)
    ])

    return np.array([a], dtype=float)
def predict():
 if not gate():return
 st.title('📈 Demand forecasting');mode=st.radio('Forecast type',['Daily','Hourly'],horizontal=True)
 with st.form('predict'):
  d=st.date_input('Date',date.today());h=st.slider('Hour',0,23,12) if mode=='Hourly' else None;slabel=st.selectbox('Season',list(SEASONS));wlabel=st.selectbox('Weather',list(WEATHER));temp=st.number_input('Temperature (°C)',20.0);hum=st.number_input('Humidity (%)',min_value=0.0,max_value=100.0,value=60.0);wind=st.number_input('Wind speed',min_value=0.0,value=10.0);go=st.form_submit_button('Predict demand',use_container_width=True)
 if st.button('Fill weather from Bengaluru'):
  key = get_secret('OPENWEATHER_API_KEY')
  if not key:st.warning('Set OPENWEATHER_API_KEY to enable weather lookup.')
  else:
   try:
    x=requests.get('https://api.openweathermap.org/data/2.5/weather',params={'q':'Bengaluru','appid':key,'units':'metric'},timeout=10);x.raise_for_status();st.json(x.json())
   except requests.RequestException as e:st.error(f'Weather service unavailable: {e}')
 pdf=st.file_uploader('Autofill values from a weather PDF',type=['pdf'])
 if pdf and st.button('Extract PDF values'):
  try:
   with pdfplumber.open(io.BytesIO(pdf.getvalue())) as doc:t='\n'.join(pg.extract_text() or '' for pg in doc.pages)
   vals={k:m.group(1) for k,pat in [('date',r'date\s*[:\-]?\s*(\d{4}-\d{2}-\d{2})'),('season',r'season\s*[:\-]?\s*(spring|summer|fall|winter)'),('weather',r'weather\s*[:\-]?\s*(clear|mist|rain|snow)'),('temp',r'temp(?:erature)?\s*[:\-]?\s*(\d+\.?\d*)'),('humidity',r'hum(?:idity)?\s*[:\-]?\s*(\d+\.?\d*)'),('wind',r'wind(?:speed)?\s*[:\-]?\s*(\d+\.?\d*)')] if (m:=re.search(pat,t,re.I))};st.json(vals) if vals else st.warning('No supported fields found.')
  except Exception as e:st.error(f'Could not read PDF: {e}')
 if go:
  try:st.metric('Estimated bikes',f'{max(0,int((DAY_MODEL if mode=="Daily" else HOUR_MODEL).predict(features(d,SEASONS[slabel],WEATHER[wlabel],temp,hum/100 if hum>1 else hum,wind,h))[0])):,}')
  except Exception as e:st.error(f'Prediction failed: {e}')
def slip(r,username):
 b=io.BytesIO();p=canvas.Canvas(b,pagesize=letter);p.setFont('Helvetica-Bold',18);p.drawString(72,730,'RideWise Reservation Slip');p.setFont('Helvetica',12)
 for i,x in enumerate([f'Reservation ID: RW-{r["id"]}',f'Customer: {username}',f'Station: {r["station"]}',f'Date: {r["date"]}',f'Time: {r["time"]}',f'Duration: {r["duration"]} hours',f'Bikes: {r["num_bikes"]}',f'Total: Rs. {r["total_amount"]}']):p.drawString(72,680-i*24,x)
 p.drawString(72,430,'Thank you for riding with RideWise!');p.save();return b.getvalue()
def dashboard():
    if not gate():
        return

    u = user()

    # Fetch user's reservations
    with db() as c:
        rows = c.execute(
            """SELECT * FROM predictor_reservation
               WHERE user_id=?
               ORDER BY created_at DESC""",
            (u['id'],)
        ).fetchall()

    # Calculate dashboard statistics
    total_reservations = len(rows)

    total_bikes = sum(
        r['num_bikes'] for r in rows
    )

    total_spent = sum(
        float(r['total_amount']) for r in rows
    )

    upcoming = [
        r for r in rows
        if date.fromisoformat(r['date']) >= date.today()
    ]

    # Dashboard heading
    st.markdown(f"""
    <div class="hero">
        <h1>Welcome back, {u['username']}! 👋</h1>
        <p>Your RideWise journey starts here.</p>
        <p>Manage your bookings and explore your next ride.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("## 📊 Your Dashboard")

    # Statistics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Reservations",
        total_reservations
    )

    col2.metric(
        "Bikes Booked",
        total_bikes
    )

    col3.metric(
        "Upcoming Rides",
        len(upcoming)
    )

    col4.metric(
        "Total Spent",
        f"₹{total_spent:,.0f}"
    )

    st.markdown("---")

    # Quick actions
    st.markdown("## ⚡ Quick Actions")

    a, b, c = st.columns(3)

    with a:
        if st.button("🎫 Book a Bicycle",
                     use_container_width=True):
            st.session_state.page = "Reserve bike"
            st.rerun()

    with b:
        if st.button("🗺️ Explore Stations",
                     use_container_width=True):
            st.session_state.page = "Station map"
            st.rerun()

    with c:
        if st.button("📈 View Forecast",
                     use_container_width=True):
            st.session_state.page = "Predict demand"
            st.rerun()

    st.markdown("---")

    # Upcoming rides
    st.markdown("## 🚴 Upcoming Rides")

    if upcoming:
        for r in upcoming:
            st.markdown(f"""
            <div class="ride-card">
                <h3>📍 {r['station']}</h3>
                <p>📅 Date: {r['date']}</p>
                <p>⏰ Time: {r['time']}</p>
                <p>🚲 Bikes: {r['num_bikes']}</p>
                <p>⏳ Duration: {r['duration']} hours</p>
                <h4>₹{float(r['total_amount']):,.0f}</h4>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("You don't have any upcoming rides.")

    st.markdown("---")

    # Reservation history
    st.markdown("## 📋 Reservation History")

    if rows:
        for r in rows:
            with st.expander(
                f"🚲 {r['station']} | "
                f"{r['date']} | "
                f"Reservation RW-{r['id']}"
            ):

                st.write("**Station:**", r['station'])
                st.write("**Date:**", r['date'])
                st.write("**Time:**", r['time'])
                st.write("**Bikes:**", r['num_bikes'])
                st.write("**Duration:**",
                         f"{r['duration']} hours")
                st.write("**Total Amount:**",
                         f"₹{float(r['total_amount']):,.2f}")

                st.download_button(
                    "⬇️ Download Reservation Slip",
                    slip(r, u['username']),
                    file_name=f"ridewise_slip_{r['id']}.pdf",
                    mime="application/pdf",
                    key=f"new_slip_{r['id']}"
                )

    else:
        st.info(
            "No reservations found. "
            "Book your first bicycle to get started!"
        )

    st.markdown("---")

    st.markdown("""
    <div style="text-align:center;padding:20px;">
        <h3>🚲 RideWise</h3>
        <p>Smart Mobility. Better Journeys.</p>
    </div>
    """, unsafe_allow_html=True)
def stations():
 if not gate():return
 st.title('🗺️ Bike stations');f=pd.DataFrame(STATIONS,columns=['Station','lat','lon','Available bikes','Capacity']);f['Utilization']=((f.Capacity-f['Available bikes'])/f.Capacity*100).round().astype(str)+'%';st.map(f,latitude='lat',longitude='lon',size='Available bikes',color='#18a86b');st.dataframe(f,use_container_width=True,hide_index=True)
def reserve():
 if not gate():return
 st.title('🎫 Reserve bikes')
 with st.form('reserve'):
  station=st.selectbox('Station',[x[0] for x in STATIONS]);d=st.date_input('Ride date',min_value=date.today());t=st.time_input('Start time',time(9));duration=st.slider('Duration (hours)',1,24,2);bikes=st.number_input('Number of bikes',1,10,1);go=st.form_submit_button('Reserve',use_container_width=True)
 price=250 if duration>=24 else 200 if duration>=12 else 120 if duration>=6 else 50*duration;st.caption(f'Estimated total: ₹{price*bikes}')
 if go:
  with db() as c:c.execute('INSERT INTO predictor_reservation(station,date,time,duration,num_bikes,total_amount,created_at,user_id) VALUES(?,?,?,?,?,?,?,?)',(station,d.isoformat(),t.strftime('%H:%M'),duration,bikes,price*bikes,datetime.now().isoformat(),st.session_state.uid))
  st.success('Reservation saved.');st.rerun()
def reviews():
 if not gate():return
 st.title('💬 Ride reviews')
 with st.form('review'):comment=st.text_area('Share your experience');go=st.form_submit_button('Post review')
 if go and comment.strip():
  with db() as c:c.execute('INSERT INTO predictor_review(comment,created_at,user_id) VALUES(?,?,?)',(comment.strip(),datetime.now().isoformat(),st.session_state.uid))
  st.rerun()
 with db() as c:rows=c.execute('SELECT r.comment,r.created_at,u.username FROM predictor_review r JOIN auth_user u ON r.user_id=u.id ORDER BY r.created_at DESC').fetchall()
 for r in rows:st.markdown(f'**{r["username"]}** · {r["created_at"][:10]}\n\n{r["comment"]}\n\n---')
def ridewise_help_answer(message):
 q=re.sub(r"[^a-z0-9₹ ]+", " ", message.lower())
 q=re.sub(r"\s+", " ", q).strip()
 has=lambda *terms:any(term in q for term in terms)
 if re.search(r'\b(hello|hi|hey)\b', q) and len(q.split())<=5 or has('good morning','good evening'):
  return "Hi! I can explain how to use RideWise forecasts, stations, reservations, your account, reviews, and reservation slips. What would you like to do?"
 if has('weather pdf','upload pdf','pdf report','extract','weather autofill','autofill'):
  return "On **Predict demand**, upload a weather PDF and choose **Extract PDF values**. The app displays values it can read, such as date, season, weather, temperature, humidity, and wind. Enter those values in the forecast form yourself; extraction does not currently fill the form automatically."
 if has('weather','temperature outside','current temperature'):
  return "On **Predict demand**, choose **Fill weather from Bengaluru** to look up current weather. This requires `OPENWEATHER_API_KEY`. The app displays the current weather details for reference; it does not automatically put them into the prediction form."
 if has('forecast','predict','prediction','demand','hourly','daily'):
  return ("To forecast demand, sign in and open **Predict demand** from the sidebar. Choose Daily or Hourly, enter a date and the requested season, weather, temperature, humidity, and wind speed; hourly forecasts also ask for an hour. Submit **Predict demand** to see the estimate. The weather lookup needs `OPENWEATHER_API_KEY`; it currently shows Bengaluru's current weather details for reference. A PDF can be uploaded to extract readable values, which are shown for you to enter into the form.")
 if has('station','map','location','bike available','availability','available bikes'):
  names=', '.join(item[0] for item in STATIONS)
  return f"Open **Station map** from the sidebar to see the RideWise demo map and station table. The listed stations are {names}. Availability and capacity are sample values in this project, not a live inventory feed."
 if has('reserv','book a bike','booking','rent a bike','rent bike','reserve','price','cost','charge','₹','rupee','payment','pay'):
  return ("Open **Reserve bike**, choose a station, ride date and start time, then select the duration (up to 24 hours) and number of bikes (1–10). The current per-bike price is ₹50 per hour for 1–5 hours, ₹120 for 6–11 hours, ₹200 for 12–23 hours, and ₹250 for 24 hours. Submit to save it; your reservation appears on **Dashboard**, where you can download its PDF slip. The app records the reservation but does not process a payment.")
 if has('slip','receipt','pdf download','download pdf','reservation pdf','ticket'):
  return "Open **Dashboard** after signing in. Each saved reservation has a **Download slip** button that creates a PDF with its station, date, time, duration, bike count, and total."
 if has('review','feedback','comment'):
  return "Open **Reviews** while signed in, write your comment, and choose **Post review**. Existing reviews appear below the form."
 if has('sign up','signup','create account','register','new account'):
  return "Choose **Create account** in the sidebar. Enter a username, email, and password with at least 8 characters, then submit. After it is created, choose **Login**."
 if has('login','log in','password'):
  return "Choose **Login** in the sidebar and enter your username and password. If you do not have an account yet, select **Create account** first."
 if has('logout','log out','profile','account'):
  return "Open **Profile** to see your username and email. To finish your session, use **Log out** in the sidebar."
 if has('about','what is ridewise','what does this website','website function','website feature','how to use','help me'):
  return "RideWise provides daily and hourly bike-demand forecasts, a demo station map, bike reservations, a reservation history with PDF slips, rider reviews, and a profile. After signing in, open these sections from the sidebar. What part would you like help with?"
 return None

def assistant():
 if not gate(): return
 st.title('🤖 RideWise assistant')
 st.caption('Ask how to use any RideWise page or feature.')
 if st.button('Clear chat', key='clear_ridewise_chat'):
  st.session_state['chat_messages']=[]
  st.rerun()
 messages=st.session_state.setdefault('chat_messages', [])
 for item in messages:
  with st.chat_message(item['role']): st.write(item['content'])
 prompt=st.chat_input('For example: How do I reserve a bike?')
 if not prompt: return
 messages.append({'role':'user','content':prompt})
 answer=ridewise_help_answer(prompt)
 if answer is None:
  key = get_secret('GEMINI_API_KEY')
  if not key:
   answer=("I can help with RideWise website features. Try asking how to make a forecast, find a station, reserve a bike, post a review, or download a reservation slip.")
  else:
   try:
    context=("You are the help assistant for this exact RideWise Streamlit website. Answer only questions about using its actual pages and features. Do not claim it has route planning, live inventory, payment processing, or features not listed below. If asked unrelated questions, politely redirect to RideWise. If the project information does not answer a question, say so and point the user to the relevant page. Keep answers clear and concise.\n\n"
      "Actual pages and behavior: Home; account creation requires username, email, password of at least 8 characters; Login; Dashboard lists that user's reservations and provides PDF slips; Predict demand offers Daily and Hourly forms using date, season, weather, temperature, humidity, and wind (hourly also asks for hour); weather lookup requires OPENWEATHER_API_KEY and displays current Bengaluru weather details; PDF upload extracts readable weather fields and displays them, but does not auto-fill inputs; Station map shows six Bengaluru demo stations with sample availability/capacity, not live data; Reserve bike saves a reservation (1-24 hours, 1-10 bikes) with per-bike pricing ₹50/hour for 1-5 hours, ₹120 for 6-11, ₹200 for 12-23, ₹250 for 24, and does not process payment; Reviews lets signed-in users post comments; Profile shows username and email; Logout ends the session.\n\n")
    contents=[]
    for item in messages[-9:-1]:
     if item['role'] in ('user','assistant'):
      contents.append({'role':'model' if item['role']=='assistant' else 'user','parts':[{'text':item['content']}]})
    contents.append({'role':'user','parts':[{'text':prompt}]})
    url=f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={key}'
    response=requests.post(url,json={'system_instruction':{'parts':[{'text':context}]},'contents':contents},timeout=20)
    if response.status_code==429:
     answer='The assistant is busy right now. Please wait a little and try again.'
    else:
     response.raise_for_status()
     answer=response.json()['candidates'][0]['content']['parts'][0]['text'].strip()
   except requests.RequestException:
    answer='I could not reach the assistant service. You can still ask me about forecasts, stations, reservations, accounts, reviews, and PDF slips.'
   except (KeyError,IndexError,TypeError,ValueError):
    answer='The assistant returned an unreadable response. Please try asking in a different way.'
 messages.append({'role':'assistant','content':answer})
 st.rerun()


def main():
    u = user()

    # Initialize page
    page = st.session_state.get('page', 'Home')

    with st.sidebar:
        st.title('🚲 RideWise')

        if u:
            st.markdown(
                f'<p style="color: black; font-weight: bold;">Signed in as {u["username"]}</p>',
                unsafe_allow_html=True
            )

            page = st.radio(
                'Navigate',
                ['Home', 'Dashboard', 'Predict demand', 'Station map',
                 'Reserve bike', 'Reviews', 'Profile', 'Assistant', 'About'],
                key='logged_navigation'
            )

            if st.button('Log out'):
                st.session_state.pop('uid', None)
                st.session_state.page = 'Home'
                st.rerun()

        else:
            page = st.radio(
                'Navigate',
                ['Home', 'Login', 'Create account', 'About'],
                key='guest_navigation'
            )

    if page == 'Home':
        home()
    elif page == 'Login':
        auth_page()
    elif page == 'Create account':
        auth_page(True)
    elif page == 'Dashboard':
        dashboard()
    elif page == 'Predict demand':
        predict()
    elif page == 'Station map':
        stations()
    elif page == 'Reserve bike':
        reserve()
    elif page == 'Reviews':
        reviews()
    elif page == 'About':
        st.title('About RideWise')
        st.write(
            'RideWise uses machine learning and weather information to help '
            'riders plan trips and operators anticipate bike demand. It supports '
            'daily and hourly forecasts, station browsing, reservations, and rider feedback.'
        )
    elif page == 'Profile' and gate():
        st.title('👤 Your profile')
        st.write(f'**Username:** {u["username"]}')
        st.write(f'**Email:** {u["email"]}')
    elif page == 'Assistant':
        assistant()


if __name__ == '__main__':
    main()
