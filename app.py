from __future__ import annotations
import base64, hashlib, hmac, io, os, re, sqlite3
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import joblib, numpy as np, pandas as pd, pdfplumber, requests, streamlit as st
import streamlit.components.v1 as components
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from dotenv import load_dotenv
load_dotenv()
ROOT=Path(__file__).resolve().parent; DB=ROOT/'db.sqlite3'
weather_locator = components.declare_component('ridewise_weather_locator', path=str(ROOT/'weather_component'))
home_slideshow = components.declare_component('ridewise_home_slideshow', path=str(ROOT/'home_slideshow'))
station_map = components.declare_component('ridewise_station_map', path=str(ROOT/'station_map'))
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
st.markdown('''<style>
:root{--rw-green:#1bbf73;--rw-green-dark:#16a34a;--rw-navy:#0a2540;--rw-muted:#64748b;--rw-paper:#f4f7fa}
.stApp{background:linear-gradient(120deg,#e8fff4,#eaf4ff,#fff5dc);color:#1f2937}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:rgba(97,131,107,.97);border-right:1px solid rgba(255,255,255,.15)}
[data-testid="stSidebar"] *{color:#fff}
[data-testid="stSidebar"] [data-testid="stAlert"] *{color:#111!important}
[data-testid="stSidebar"] h1{color:#fff!important;font-weight:750;letter-spacing:-.04em}
[data-testid="stSidebar"] [role="radiogroup"] label{border-radius:12px;padding:8px 10px;transition:background .2s ease}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(27,191,115,.2)}
[data-testid="stSidebar"] [role="radiogroup"] label p{font-weight:550}
[data-testid="stSidebar"] [role="radiogroup"] label[aria-checked="true"]{background:rgba(10,37,64,.28);box-shadow:inset 3px 0 #1bbf73}
h1,h2,h3{color:var(--rw-navy);letter-spacing:-.035em}
div[data-testid="stForm"]{background:#fff;border:1px solid rgba(255,255,255,.85);border-radius:24px;padding:25px;box-shadow:0 16px 35px rgba(10,37,64,.07)}
[data-testid="stMetric"]{background:#fff;border:1px solid #edf1ed;padding:20px;border-radius:22px;box-shadow:0 12px 28px rgba(10,37,64,.06)}
[data-testid="stMetricLabel"]{color:#64748b}
div[data-testid="stVerticalBlockBorderWrapper"]{background:rgba(255,255,255,.94);border:1px solid rgba(255,255,255,.9);border-radius:22px;box-shadow:0 14px 32px rgba(10,37,64,.06)}
div[data-testid="stButton"]>button,div[data-testid="stFormSubmitButton"]>button{border:0;border-radius:999px;background:linear-gradient(135deg,#1bbf73,#16a34a);color:white;font-weight:650;box-shadow:0 8px 20px rgba(27,191,115,.22);transition:transform .18s ease,box-shadow .18s ease}
div[data-testid="stButton"]>button:hover,div[data-testid="stFormSubmitButton"]>button:hover{color:white;border:0;transform:translateY(-2px);box-shadow:0 12px 25px rgba(27,191,115,.3)}
[data-baseweb="input"]>div,[data-baseweb="select"]>div,textarea{border-radius:11px!important}
[data-testid="stAlert"]{border-radius:15px}
[data-testid="stDataFrame"],[data-testid="stTable"]{border-radius:16px;overflow:hidden}
.rw-home-copy{text-align:center;padding:22px 10px 0}
.rw-badge{display:inline-block;padding:8px 18px;border-radius:999px;background:#e7f9f0;color:#16a34a;font-weight:700;font-size:.82rem;margin-bottom:15px}
.rw-home-copy h1{font-size:clamp(2.3rem,5vw,3.4rem);line-height:1.1;margin:0 0 12px;animation:rwFadeUp .9s ease}
.rw-home-copy h1 span{color:#1bbf73}
.rw-home-copy p{max-width:720px;margin:0 auto;color:#555;font-size:1.08rem;animation:rwFadeUp 1.1s ease}
@keyframes rwFadeUp{from{opacity:0;transform:translateY(22px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:700px){div[data-testid="stForm"]{padding:17px}.rw-home-copy{padding-top:8px}.rw-home-copy p{font-size:.95rem}}
</style>''',unsafe_allow_html=True)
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
def open_guest_login():
 st.session_state['guest_page']='Login'
def open_guest_signup():
 st.session_state['guest_page']='Create account'
def home():
 st.markdown('<div class="rw-home-copy"><span class="rw-badge">🚲 RideWise</span><h1>Explore the City <span>Your Way</span></h1><p>Predict demand, grab a bike, and start your journey.</p></div>',unsafe_allow_html=True)
 home_slideshow(key='ridewise_home_slideshow')
 spacer_left,left,right,spacer_right=st.columns([1,1.1,1.1,1])
 with left:st.button('Get Started',use_container_width=True,key='home_get_started',on_click=open_guest_login)
 with right:st.button('Create Account',use_container_width=True,key='home_create_account',on_click=open_guest_signup)
def features(d,s,w,temp,hum,wind,h=None):
 wd=d.weekday(); a=[s,d.year-2011,d.month]+([] if h is None else [h])+[0,wd,int(wd<5),w,temp,temp,hum,wind,wd,int(wd>=5)];return np.array([a],float)
def weather_category(code):
 if code in (0,1):return 'Clear / few clouds'
 if code in (2,3,45,48):return 'Mist / cloudy'
 if code in (51,53,55,56,57,61,66,67,71,73,75,77,80,81,85):return 'Light rain or snow'
 return 'Heavy rain'
def openweather_category(condition,code):
 condition=condition.lower();code=int(code)
 if condition=='clear':return 'Clear / few clouds'
 if condition in ('clouds','mist','smoke','haze','dust','fog','sand','ash'):return 'Mist / cloudy'
 if condition in ('thunderstorm','squall','tornado') or code in (202,212,221,232,502,503,504,522,531):return 'Heavy rain'
 if condition in ('drizzle','rain','snow'):return 'Light rain or snow'
 return 'Mist / cloudy'
def season_for(d):
 return 'Spring' if d.month in (3,4,5) else 'Summer' if d.month in (6,7,8) else 'Fall' if d.month in (9,10,11) else 'Winter'
def predict():
 if not gate():return
 st.title('📈 Demand forecasting');mode=st.radio('Forecast type',['Daily','Hourly'],horizontal=True)
 location=weather_locator(default=None,key='weather_locator')
 if location:
  request_id=location.get('request_id')
  if request_id and request_id!=st.session_state.get('weather_request_id'):
   st.session_state.weather_request_id=request_id
   if location.get('error'):
    st.error(location['error'])
   else:
    latitude=float(location['latitude']);longitude=float(location['longitude']);current=None;source='OpenWeather';fallback_reason=None
    api_key=get_secret('OPENWEATHER_API_KEY')
    if api_key:
     try:
      response=requests.get('https://api.openweathermap.org/data/2.5/weather',params={'lat':latitude,'lon':longitude,'appid':api_key,'units':'metric'},timeout=10)
      response.raise_for_status();data=response.json();condition=data['weather'][0]
      local_timestamp=int(data['dt'])+int(data.get('timezone',0));current_date=datetime.fromtimestamp(local_timestamp,tz=timezone.utc).date()
      current={'date':current_date,'season':season_for(current_date),'weather':openweather_category(condition['main'],condition['id']),'temperature':float(data['main']['temp']),'humidity':float(data['main']['humidity']),'wind':float(data.get('wind',{}).get('speed',0))*3.6}
     except (requests.RequestException,KeyError,IndexError,TypeError,ValueError):
      fallback_reason='the OpenWeather request failed'
    else:
     fallback_reason='OPENWEATHER_API_KEY is not configured'
    if current is None:
     source='Open-Meteo backup'
     try:
      response=requests.get('https://api.open-meteo.com/v1/forecast',params={'latitude':latitude,'longitude':longitude,'current':'temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m','timezone':'auto'},timeout=10)
      response.raise_for_status();data=response.json()['current'];current_date=date.fromisoformat(data['time'][:10])
      current={'date':current_date,'season':season_for(current_date),'weather':weather_category(data['weather_code']),'temperature':float(data['temperature_2m']),'humidity':float(data['relative_humidity_2m']),'wind':float(data['wind_speed_10m'])}
     except (requests.RequestException,KeyError,TypeError,ValueError) as e:
      st.error(f'Could not fetch weather from OpenWeather or Open-Meteo: {e}')
    if current is not None:
     st.session_state['forecast_date']=current_date
     st.session_state['forecast_season']=current['season']
     st.session_state['forecast_weather']=current['weather']
     st.session_state['forecast_temperature']=current['temperature']
     st.session_state['forecast_humidity']=current['humidity']
     st.session_state['forecast_wind']=current['wind']
     suffix=f" Open-Meteo was used because {fallback_reason}." if fallback_reason else ''
     st.session_state.weather_message=f"Weather fields filled from {source}: {current['temperature']}°C, {current['weather']}.{suffix}"
 if st.session_state.get('weather_message'):
  st.success(st.session_state.pop('weather_message'))
 st.caption('OpenWeather is tried first. Open-Meteo is the backup if the OpenWeather key is missing or its request fails. Allow browser location access to fill the weather inputs.')
 with st.form('predict'):
  d=st.date_input('Date',date.today(),key='forecast_date');h=st.slider('Hour',0,23,12) if mode=='Hourly' else None;slabel=st.selectbox('Season',list(SEASONS),key='forecast_season');wlabel=st.selectbox('Weather',list(WEATHER),key='forecast_weather');temp=st.number_input('Temperature (°C)',20.0,key='forecast_temperature');hum=st.number_input('Humidity (%)',min_value=0.0,max_value=100.0,value=60.0,key='forecast_humidity');wind=st.number_input('Wind speed (km/h)',min_value=0.0,value=10.0,key='forecast_wind');go=st.form_submit_button('Predict demand',use_container_width=True)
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
 if not gate():return
 u=user();st.title(f'Welcome, {u["username"]}!');st.subheader('Your reservations')
 with db() as c:rows=c.execute('SELECT * FROM predictor_reservation WHERE user_id=? ORDER BY created_at DESC',(u['id'],)).fetchall()
 if not rows:st.info('You have no reservations yet.')
 for r in rows:
  with st.container(border=True):
   left,right=st.columns([3,1])
   left.markdown(f'**{r["station"]}**  \n{r["date"]} · {r["time"]} · {r["num_bikes"]} bike(s) · ₹{r["total_amount"]}')
   right.download_button(f'Download slip RW-{r["id"]}',slip(r,u['username']),file_name=f'ridewise_slip_{r["id"]}.pdf',mime='application/pdf',key=f'slip{r["id"]}',use_container_width=True)
def stations():
 if not gate():return
 st.markdown('<h1>Stations <span style="color:#1bbf73">Near You</span></h1>',unsafe_allow_html=True)
 st.caption('Showing bicycle hubs within 5 km of your current position.')
 selection=station_map(default=None,key='ridewise_station_map')
 if selection and selection.get('action')=='reserve':
  request_id=selection.get('request_id')
  if request_id and request_id!=st.session_state.get('station_reserve_request'):
   st.session_state.station_reserve_request=request_id
   st.session_state['reserve_station']=selection['station']
   st.session_state.page='Reserve bike'
   st.rerun()
def reserve():
 if not gate():return
 st.title('🎟️ Reserve bikes')
 with st.container(border=True):
  station_options=[x[0] for x in STATIONS]+['Downtown Hub','Eastside Station','University Circle']
  station=st.selectbox('Station',station_options,key='reserve_station')
  d=st.date_input('Ride date',min_value=date.today(),key='reserve_date')
  t=st.time_input('Start time',time(9),key='reserve_time')
  duration=st.slider('Duration (hours)',1,24,2,key='reserve_duration')
  bikes=st.number_input('Number of bikes',1,10,1,key='reserve_bikes')
  price=250 if duration>=24 else 200 if duration>=12 else 120 if duration>=6 else 50*duration
  total=price*bikes
  st.metric('Estimated total',f'₹{total}')
  st.caption(f'₹{price} per bike · {duration} hour(s) · {bikes} bike(s). No payment is collected by this demo.')
  go=st.button('Confirm reservation',use_container_width=True,key='confirm_reservation')
 if go:
  with db() as c:
   cursor=c.execute('INSERT INTO predictor_reservation(station,date,time,duration,num_bikes,total_amount,created_at,user_id) VALUES(?,?,?,?,?,?,?,?)',(station,d.isoformat(),t.strftime('%H:%M'),duration,bikes,total,datetime.now().isoformat(),st.session_state.uid))
   reservation_id=cursor.lastrowid
  st.success(f'Reservation confirmed! Your {bikes} bike(s) at {station} are booked for {d.isoformat()} at {t.strftime("%H:%M")}. Total: ₹{total}. Reservation ID: RW-{reservation_id}.')
def reviews():
 if not gate():return
 st.title('💬 Ride reviews')
 with st.form('review'):comment=st.text_area('Share your experience');go=st.form_submit_button('Post review')
 if go and comment.strip():
  with db() as c:c.execute('INSERT INTO predictor_review(comment,created_at,user_id) VALUES(?,?,?)',(comment.strip(),datetime.now().isoformat(),st.session_state.uid))
  st.rerun()
 with db() as c:rows=c.execute('SELECT r.comment,r.created_at,u.username FROM predictor_review r JOIN auth_user u ON r.user_id=u.id ORDER BY r.created_at DESC').fetchall()
 for r in rows:
  with st.container(border=True):st.markdown(f'**{r["username"]}** · {r["created_at"][:10]}\n\n{r["comment"]}')
def ridewise_help_answer(message):
 q=re.sub(r"[^a-z0-9₹ ]+", " ", message.lower())
 q=re.sub(r"\s+", " ", q).strip()
 has=lambda *terms:any(term in q for term in terms)
 if re.search(r'\b(hello|hi|hey)\b', q) and len(q.split())<=5 or has('good morning','good evening'):
  return "Hi! I can explain how to use RideWise forecasts, stations, reservations, your account, reviews, and reservation slips. What would you like to do?"
 if has('weather pdf','upload pdf','pdf report','extract','weather autofill','autofill'):
  return "On **Predict demand**, upload a weather PDF and choose **Extract PDF values**. The app displays values it can read, such as date, season, weather, temperature, humidity, and wind. Enter those values in the forecast form yourself; extraction does not currently fill the form automatically."
 if has('weather','temperature outside','current temperature'):
  return "On **Predict demand**, choose **Fetch weather from my location** and allow location access in your browser. RideWise tries OpenWeather first using your current coordinates, then uses Open-Meteo if the OpenWeather key is missing or its request fails. It fills the date, season, weather, temperature, humidity, and wind fields. Then choose **Predict demand** to get the forecast."
 if has('forecast','predict','prediction','demand','hourly','daily'):
  return ("To forecast demand, sign in and open **Predict demand** from the sidebar. Choose Daily or Hourly, then choose **Fetch weather from my location** and allow location access to fill the date, season, weather, temperature, humidity, and wind. RideWise tries OpenWeather first and falls back to Open-Meteo if needed. You can edit any field. Hourly forecasts ask for an hour. Submit **Predict demand** to see the estimate. A PDF can be uploaded to extract readable values, which are shown for you to enter into the form.")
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
      "Actual pages and behavior: Home; account creation requires username, email, password of at least 8 characters; Login; Dashboard lists that user's reservations and provides PDF slips; Predict demand offers Daily and Hourly forms using date, season, weather, temperature, humidity, and wind (hourly also asks for hour); weather lookup uses the browser's current location, tries OpenWeather first, and falls back to Open-Meteo if the key is missing or the request fails; location access must be allowed; PDF upload extracts readable weather fields and displays them, but does not auto-fill inputs; Station map shows six Bengaluru demo stations with sample availability/capacity, not live data; Reserve bike saves a reservation (1-24 hours, 1-10 bikes) with per-bike pricing ₹50/hour for 1-5 hours, ₹120 for 6-11, ₹200 for 12-23, ₹250 for 24, and does not process payment; Reviews lets signed-in users post comments; Profile shows username and email; Logout ends the session.\n\n")
    contents=[]
    for item in messages[-9:-1]:
     if item['role'] in ('user','assistant'):
      contents.append({'role':'model' if item['role']=='assistant' else 'user','parts':[{'text':item['content']}]})
    contents.append({'role':'user','parts':[{'text':prompt}]})
    url=f'https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent?key={key}'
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
 u=user()
 with st.sidebar:
  st.title('🚲 RideWise')
  if u:
   st.success(f'Signed in as {u["username"]}');pages=['Dashboard','Predict demand','Station map','Reserve bike','Reviews','About','Profile','Assistant'];page=st.radio('Navigate',pages,index=pages.index(st.session_state.get('page','Dashboard')) if st.session_state.get('page','Dashboard') in pages else 0);st.session_state.page=page
   if st.button('Log out'):st.session_state.pop('uid',None);st.session_state.page='Home';st.rerun()
  else:page=st.radio('Navigate',['Home','Login','Create account','About'],key='guest_page')
 if page=='Home':home()
 elif page=='Login':auth_page()
 elif page=='Create account':auth_page(True)
 elif page=='Dashboard':dashboard()
 elif page=='Predict demand':predict()
 elif page=='Station map':stations()
 elif page=='Reserve bike':reserve()
 elif page=='Reviews':reviews()
 elif page=='About':
  st.title('About RideWise')
  with st.container(border=True):st.write('RideWise uses machine learning and weather information to help riders plan trips and operators anticipate bike demand. It supports daily and hourly forecasts, station browsing, reservations, and rider feedback.')
 elif page=='Profile' and gate():
  st.title('👤 Your profile')
  with st.container(border=True):st.write(f'**Username:** {u["username"]}\n\n**Email:** {u["email"]}')
 elif page=='Assistant':assistant()
if __name__=='__main__':main()
