import streamlit as st
import pandas as pd
import sqlite3, math, os
from pathlib import Path
from datetime import date, datetime, time
import plotly.express as px

ROOT = Path(__file__).parent
DATA = ROOT / "data"
DB = ROOT / "outlet360.db"
st.set_page_config(page_title="Outlet360 | Field Operations", page_icon="📍", layout="wide")

@st.cache_data
def load_data():
    outlets = pd.read_csv(DATA/"outlets.csv")
    billing = pd.read_csv(DATA/"billing-monthly.csv")
    visits = pd.read_csv(DATA/"visit-log.csv")
    bdms = pd.read_csv(DATA/"bdms.csv")
    for c in ["Status","Type","Town"]:
        outlets[c] = outlets[c].astype("string").str.strip()
    outlets["Status"] = outlets["Status"].str.title().fillna("Unknown")
    outlets["Type"] = outlets["Type"].str.strip()
    outlets["Town"] = outlets["Town"].str.title()
    billing["Month"] = pd.to_datetime(billing["Month"], errors="coerce")
    billing["Value"] = pd.to_numeric(billing["Value"], errors="coerce").fillna(0)
    billing["Units"] = pd.to_numeric(billing["Units"], errors="coerce").fillna(0)
    visits["Visit Date"] = pd.to_datetime(visits["Visit Date"], dayfirst=True, errors="coerce")
    visits["Duration (mins)"] = pd.to_numeric(visits["Duration (mins)"], errors="coerce")
    return outlets, billing, visits, bdms

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS new_visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT, bdm_code TEXT, outlet_code TEXT,
            visit_date TEXT, check_in TEXT, duration INTEGER, purpose TEXT, remarks TEXT,
            checkin_lat REAL, checkin_lon REAL, distance_m REAL, checklist TEXT,
            order_value REAL DEFAULT 0, collection_value REAL DEFAULT 0, created_at TEXT)""")

def haversine(lat1, lon1, lat2, lon2):
    if any(pd.isna(x) for x in [lat1,lon1,lat2,lon2]): return None
    r=6371000
    p1,p2=math.radians(float(lat1)),math.radians(float(lat2))
    dp=math.radians(float(lat2)-float(lat1)); dl=math.radians(float(lon2)-float(lon1))
    a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.atan2(math.sqrt(a),math.sqrt(1-a))

def rupees(v): return "₹{:,.0f}".format(float(v or 0))
def load_new_visits():
    with sqlite3.connect(DB) as con: return pd.read_sql_query("SELECT * FROM new_visits ORDER BY id DESC",con)

init_db()
outlets,billing,visits,bdms=load_data()
newv=load_new_visits()
st.markdown("""
<style>
.block-container{padding-top:1.5rem;padding-bottom:2rem}
[data-testid="stMetric"]{background:#f5f7fb;padding:14px 16px;border-radius:12px;border:1px solid #e8edf5}
.small-note{color:#64748b;font-size:.88rem}
</style>
""", unsafe_allow_html=True)
st.title("📍 Outlet360")
st.caption("BDM field operations · Outlet performance · Visit intelligence")
with st.sidebar:
    st.image("https://images.unsplash.com/photo-1556740738-b6a63e27c4df?w=800", use_container_width=True)
    st.header("Workspace")
    page=st.radio("Navigate",["Overview","My field desk","Outlet explorer","Visit history","Data quality"])
    st.divider()
    st.caption("Assessment prototype · Data supplied for the FDE build task")
    st.caption("Source data is read-only. New visits are stored locally in outlet360.db.")

months=sorted(billing["Month"].dropna().unique())
month_labels=[pd.Timestamp(m).strftime("%b %Y") for m in months]
latest=months[-1] if months else None
prev=months[-2] if len(months)>1 else None
monthly=billing.groupby("Month",as_index=False).agg(Billing=("Value","sum"),Units=("Units","sum"),Billed_Outlets=("Outlet Code","nunique"))
latest_codes=set(billing.loc[billing.Month==latest,"Outlet Code"])
prev_codes=set(billing.loc[billing.Month==prev,"Outlet Code"]) if prev is not None else set()
quiet=outlets[~outlets["Outlet Code"].isin(latest_codes)].copy()
quiet["Last billed"] = quiet["Outlet Code"].map(billing.groupby("Outlet Code")["Month"].max())
quiet["Days/months inactive"] = ((latest-quiet["Last billed"]).dt.days/30.44).round(1)
quiet=quiet.sort_values("Last billed",na_position="first")

if page=="Overview":
    st.subheader("Management overview")
    st.caption("A portfolio view across all territories. Billing activity is based on the latest month in the supplied file.")
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Retail outlets",f"{len(outlets):,}")
    c2.metric("BDMs",f"{bdms['BDM Code'].nunique():,}")
    c3.metric("Billed outlets · latest month",f"{len(latest_codes):,}",f"{len(latest_codes)-len(prev_codes):+} vs prior month")
    c4.metric("No billing · latest month",f"{len(outlets)-len(latest_codes):,}")
    left,right=st.columns([1.5,1])
    with left:
        st.markdown("#### Monthly billing trend")
        fig=px.bar(monthly,x="Month",y="Billing",text_auto=".2s",labels={"Billing":"Billing value","Month":"Month"})
        fig.update_layout(height=330,margin=dict(l=10,r=10,t=25,b=10),yaxis_tickprefix="₹")
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.markdown("#### Billing activity")
        active=pd.DataFrame({"Activity":["Billed","Not billed"],"Outlets":[len(latest_codes),len(outlets)-len(latest_codes)]})
        fig2=px.pie(active,names="Activity",values="Outlets",hole=.62)
        fig2.update_layout(height=330,margin=dict(l=5,r=5,t=25,b=5),showlegend=True)
        st.plotly_chart(fig2,use_container_width=True)
    st.markdown("#### Territory snapshot")
    bytown=outlets.groupby("Town").agg(Outlets=("Outlet Code","nunique")).reset_index()
    billedtown=billing[billing.Month==latest].merge(outlets[["Outlet Code","Town"]],on="Outlet Code",how="left").groupby("Town")["Outlet Code"].nunique()
    bytown["Billed latest month"]=bytown["Town"].map(billedtown).fillna(0).astype(int)
    bytown["Billing coverage %"]=(bytown["Billed latest month"]/bytown["Outlets"]*100).round(1)
    st.dataframe(bytown.sort_values("Outlets",ascending=False),use_container_width=True,hide_index=True)
    st.markdown("#### Outlets to reactivate")
    show=quiet[["Outlet Code","Outlet Name","Town","Type","Last billed","Status"]].head(12).copy()
    show["Last billed"]=show["Last billed"].dt.strftime("%b %Y").fillna("No billing found")
    st.dataframe(show,use_container_width=True,hide_index=True)

elif page=="My field desk":
    st.subheader("BDM field desk")
    selected=st.selectbox("Select BDM",bdms["BDM Code"].tolist(),format_func=lambda x: f"{x} · {bdms.loc[bdms['BDM Code']==x,'Name'].iloc[0]} — {bdms.loc[bdms['BDM Code']==x,'Territory'].iloc[0]}")
    bdm=bdms[bdms["BDM Code"]==selected].iloc[0]
    st.caption(f"Territory: {bdm['Territory']} · This selector simulates the signed-in BDM for the prototype.")
    terr=outlets[outlets["Town"].str.casefold()==str(bdm["Territory"]).casefold()]
    if terr.empty: terr=outlets.copy()
    terr_codes=set(terr["Outlet Code"])
    bdm_hist=visits[visits["BDM Code"]==selected]
    bdm_new=newv[newv.bdm_code==selected] if not newv.empty else newv
    a,b,c=st.columns(3)
    a.metric("Territory outlets",len(terr))
    c.metric("Historical visits",len(bdm_hist))
    b.metric("New visits logged",len(bdm_new))
    st.markdown("#### Suggested outlet priorities")
    bill_terr=billing[billing["Outlet Code"].isin(terr_codes)]
    last= bill_terr.groupby("Outlet Code")["Month"].max()
    priorities=terr.copy()
    priorities["Last billed"]=priorities["Outlet Code"].map(last)
    priorities["Priority"]=priorities["Last billed"].apply(lambda x:"No billing history" if pd.isna(x) else ("Needs attention" if x<latest else "Recently billed"))
    priorities=priorities.sort_values("Last billed",na_position="first")
    st.dataframe(priorities[["Outlet Code","Outlet Name","Town","Type","Last billed","Priority"]].head(20),use_container_width=True,hide_index=True)
    st.info("The supplied BDM file contains territory names, while outlet ownership/assignment is not explicitly provided. The prototype uses town-to-territory name matching where possible; otherwise it shows all outlets. Confirm assignment rules before production use.")

elif page=="Outlet explorer":
    st.subheader("Outlet explorer")
    f1,f2,f3=st.columns(3)
    town=f1.selectbox("Town",["All"]+sorted(outlets["Town"].dropna().unique().tolist()))
    typ=f2.selectbox("Outlet type",["All"]+sorted(outlets["Type"].dropna().unique().tolist()))
    status=f3.selectbox("Status",["All"]+sorted(outlets["Status"].dropna().unique().tolist()))
    q=st.text_input("Search outlet code, name or owner")
    df=outlets.copy()
    if town!="All": df=df[df.Town==town]
    if typ!="All": df=df[df.Type==typ]
    if status!="All": df=df[df.Status==status]
    if q:
        mask=df.astype(str).apply(lambda col: col.str.contains(q,case=False,na=False)).any(axis=1)
        df=df[mask]
    df["Last billed"]=df["Outlet Code"].map(billing.groupby("Outlet Code")["Month"].max()).dt.strftime("%b %Y")
    st.caption(f"{len(df):,} outlets match your filters.")
    st.dataframe(df[["Outlet Code","Outlet Name","Type","Town","Owner Name","Phone","Credit Days","Last billed","Status"]],use_container_width=True,hide_index=True)
    if not df.empty:
        code=st.selectbox("Open outlet profile",df["Outlet Code"].tolist(),format_func=lambda x:f"{x} · {df.loc[df['Outlet Code']==x,'Outlet Name'].iloc[0]}")
        o=outlets[outlets["Outlet Code"]==code].iloc[0]
        hist=billing[billing["Outlet Code"]==code].sort_values("Month")
        vhist=visits[visits["Outlet Code"]==code].sort_values("Visit Date",ascending=False)
        st.markdown(f"### {o['Outlet Name']} · {code}")
        x1,x2,x3,x4=st.columns(4)
        x1.metric("Outlet type",o["Type"])
        x2.metric("Town",o["Town"])
        x3.metric("Billing total",rupees(hist.Value.sum()))
        x4.metric("Historical visits",len(vhist))
        if not hist.empty:
            st.plotly_chart(px.line(hist,x="Month",y="Value",markers=True,title="Billing history"),use_container_width=True)
        st.write("Owner:",o["Owner Name"],"· Phone:",o["Phone"],"· Credit days:",o["Credit Days"])
        st.write("Coordinates:",o["Latitude"],o["Longitude"])

elif page=="Visit history":
    st.subheader("Visit history")
    st.caption("Historical visit-log records plus new visits captured in this prototype.")
    old=visits.copy()
    old["Record source"]="Imported history"
    old["BDM"]=old["BDM Name"]; old["Outlet"]=old["Outlet Name"]; old["Date"]=old["Visit Date"]
    old["Purpose display"]=old["Purpose"]; old["Duration"]=old["Duration (mins)"]
    if not newv.empty:
        nn=pd.DataFrame({"Record source":"New app entry","BDM":newv.bdm_code,"Outlet":newv.outlet_code,"Date":pd.to_datetime(newv.visit_date),"Purpose display":newv.purpose,"Duration":newv.duration})
        allv=pd.concat([old[["Record source","BDM","Outlet","Date","Purpose display","Duration"]],nn],ignore_index=True)
    else: allv=old[["Record source","BDM","Outlet","Date","Purpose display","Duration"]]
    st.dataframe(allv.sort_values("Date",ascending=False),use_container_width=True,hide_index=True)
    st.download_button("Download combined visit CSV",allv.to_csv(index=False).encode("utf-8"),"outlet360-visits.csv","text/csv")

elif page=="Data quality":
    st.subheader("Data quality and assumptions")
    checks=[
        ("Outlet rows",len(outlets)),("Missing outlet names",int(outlets["Outlet Name"].isna().sum())),
        ("Missing outlet phones",int(outlets["Phone"].isna().sum())),
        ("Missing outlet GPS coordinates",int((outlets["Latitude"].isna()|outlets["Longitude"].isna()).sum())),
        ("Missing outlet status",int(outlets["Status"].eq("Unknown").sum())),
        ("Visit rows",len(visits)),("Missing visit duration",int(visits["Duration (mins)"].isna().sum())),
        ("Missing visit purpose",int(visits["Purpose"].isna().sum())),
        ("Missing visit remarks",int(visits["Remarks"].isna().sum())),
    ]
    st.dataframe(pd.DataFrame(checks,columns=["Check","Count"]),use_container_width=True,hide_index=True)
    st.markdown("#### Important prototype limitations")
    st.markdown("""
- Original CSV files are not modified; normalization happens in memory.
- New visit entries are stored in a local SQLite database on this machine.
- BDM selection is a demo selector, not secure login or role-based access control.
- Territory-to-outlet assignment is inferred from matching town and territory names where possible; no explicit assignment table was supplied.
- GPS coordinates are entered by the user. This prototype does not independently prove device location or prevent spoofing.
- Checklist answers, order value and collection value are captured for new visits only; they are not present in the source history.
- No live ERP, inventory, payment gateway, WhatsApp or Apple distribution system is connected.
""")

# Visit capture always accessible at bottom of field desk
if page=="My field desk":
    st.divider()
    st.markdown("### Record a new outlet visit")
    with st.form("visit_form",clear_on_submit=True):
        x,y=st.columns(2)
        outlet_code=x.selectbox("Outlet",terr["Outlet Code"].tolist(),format_func=lambda z:f"{z} · {terr.loc[terr['Outlet Code']==z,'Outlet Name'].iloc[0]}")
        purpose=y.selectbox("Visit purpose",["Sales review","Order","Collection","Follow-up","Relationship / support"])
        outlet=outlets[outlets["Outlet Code"]==outlet_code].iloc[0]
        checklist_by_type={
            "General Trade":["Review last month's billing and target","Check current stock and fast-moving models","Discuss next order and expected demand","Review outstanding payment / collection","Agree one support action and follow-up date"],
            "Mobile Specialist":["Review model-wise sales and sell-through","Check display, demo and promoter readiness","Discuss stock gaps and upcoming demand","Review outstanding payment / collection","Agree a growth action and follow-up date"],
            "Premium Reseller":["Review premium product mix and billing","Check customer experience and in-store visibility","Discuss stock availability and launch plans","Review outstanding payment / collection","Agree business action and follow-up date"],
            "Multi-Yard":["Review performance across counters","Check stock allocation and movement","Discuss outlet-level demand and replenishment","Review outstanding payment / collection","Agree owner action and next review date"]
        }
        questions=checklist_by_type.get(str(outlet["Type"]),["Review billing","Check stock","Discuss next order","Review collections","Agree follow-up"])
        st.caption(f"Checklist for {outlet['Type']} · Complete the conversation with the owner.")
        answers=[]
        for i,question in enumerate(questions):
            answers.append(st.checkbox(question,key=f"ck_{i}_{outlet_code}"))
        a,b=st.columns(2)
        visit_day=a.date_input("Visit date",date.today())
        visit_time=b.time_input("Check-in time",datetime.now().time().replace(second=0,microsecond=0))
        c,d=st.columns(2)
        duration=c.number_input("Duration (minutes)",min_value=1,max_value=600,value=20)
        order_value=d.number_input("Order value (₹)",min_value=0.0,value=0.0,step=1000.0)
        e,f=st.columns(2)
        collection=e.number_input("Collection received (₹)",min_value=0.0,value=0.0,step=500.0)
        remarks=f.text_input("Agreed action / remarks")
        st.caption("Optional check-in coordinates. Allow location access in your device and enter the displayed latitude/longitude; production should use verified device GPS.")
        g,h=st.columns(2)
        lat=g.number_input("Check-in latitude",value=0.0,format="%.6f")
        lon=h.number_input("Check-in longitude",value=0.0,format="%.6f")
        submitted=st.form_submit_button("Save visit",type="primary",use_container_width=True)
        if submitted:
            distance=haversine(outlet["Latitude"],outlet["Longitude"],lat,lon) if lat and lon else None
            checklist="; ".join([("✓ " if a else "□ ")+q for a,q in zip(answers,questions)])
            with sqlite3.connect(DB) as con:
                con.execute("""INSERT INTO new_visits
                (bdm_code,outlet_code,visit_date,check_in,duration,purpose,remarks,checkin_lat,checkin_lon,distance_m,checklist,order_value,collection_value,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (selected,outlet_code,str(visit_day),visit_time.strftime("%H:%M"),int(duration),purpose,remarks,lat or None,lon or None,distance,checklist,float(order_value),float(collection),datetime.now().isoformat()))
            st.success("Visit saved to the local Outlet360 database.")
            if distance is not None:
                st.info(f"Distance from outlet master coordinates: {distance:.0f} metres. This is a comparison, not proof of identity or GPS authenticity.")
            st.cache_data.clear()
            st.rerun()

st.divider()
st.caption("Outlet360 prototype · Built from the four supplied assessment CSVs · Do not use for live customer operations without security, assignment and location validation.")
