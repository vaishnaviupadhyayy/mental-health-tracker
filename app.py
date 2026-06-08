import os
import sys

def _auto_run_streamlit():
    if not os.environ.get("STREAMLIT_RUNNING"):
        os.environ["STREAMLIT_RUNNING"] = "1"
        os.system(f'"{sys.executable}" -m streamlit run "{__file__}"')
        sys.exit()

_auto_run_streamlit()

import streamlit as st
import sqlite3
from datetime import datetime, timedelta
import plotly.graph_objects as go
import pandas as pd

DB_NAME = 'mentalhealth_v2.db'

def create_table():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DROP TABLE IF EXISTS mental_health_entries")
    c.execute("""
        CREATE TABLE IF NOT EXISTS mental_health_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            name TEXT,
            contact TEXT,
            q1 INTEGER, q2 INTEGER, q3 INTEGER, q4 INTEGER, q5 INTEGER,
            q6 INTEGER, q7 INTEGER, q8 INTEGER, q9 INTEGER, q10 INTEGER,
            average REAL,
            journal TEXT
        )
    """)
    conn.commit()
    conn.close()

def add_entry(date, name, contact, answers, average, journal):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        INSERT INTO mental_health_entries
        (date,name,contact,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10,average,journal)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (date, name, contact, *answers, average, journal))
    conn.commit()
    conn.close()

def get_entries_by_name(name):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM mental_health_entries WHERE name=?", (name,))
    rows = c.fetchall()
    conn.close()
    return rows

def display_gauge(score):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        gauge={'axis': {'range': [0, 10]},
               'steps': [
                   {'range': [0,2], 'color': 'red'},
                   {'range': [2,4], 'color': 'orange'},
                   {'range': [4,6], 'color': 'yellow'},
                   {'range': [6,8], 'color': 'lightgreen'},
                   {'range': [8,10], 'color': 'green'}
               ]}
    ))
    st.plotly_chart(fig, use_container_width=True)

def feedback(score):
    if score >= 8:
        st.success("🌟 Excellent well-being — keep it up!")
    elif score >= 5:
        st.info("🙂 Doing okay — small improvements can help")
    elif score >= 2:
        st.warning("⚠️ Needs attention — consider talking to someone")
    else:
        st.error("🚨 Please seek support — talk to a counsellor or call iCall: 9152987821")

def weekly_summary(df):
    df["Date"] = pd.to_datetime(df["Date"])
    today = datetime.now()
    this_week = df[df["Date"] >= today - timedelta(days=7)]
    last_week = df[(df["Date"] >= today - timedelta(days=14)) & (df["Date"] < today - timedelta(days=7))]

    st.subheader("📅 Weekly Summary")
    col1, col2, col3 = st.columns(3)

    if not this_week.empty:
        this_avg = this_week["Average"].mean()
        col1.metric("This Week", f"{this_avg:.1f}/10")
    else:
        col1.metric("This Week", "No data")

    if not last_week.empty:
        last_avg = last_week["Average"].mean()
        col2.metric("Last Week", f"{last_avg:.1f}/10")
    else:
        col2.metric("Last Week", "No data")

    if not this_week.empty and not last_week.empty:
        diff = this_avg - last_avg
        if diff > 0:
            col3.metric("Change", f"+{diff:.1f}", delta=f"↑ Improved")
        elif diff < 0:
            col3.metric("Change", f"{diff:.1f}", delta=f"↓ Declined")
        else:
            col3.metric("Change", "0.0", delta="No change")

def app_main():
    st.set_page_config("Mental Health Tracker", "🧠", layout="centered")
    st.title("🧠 Mental Health Tracker")
    st.markdown("*Based on PHQ-9 clinical assessment*")
    st.markdown("---")

    questions = [
        "Little interest or pleasure in doing things",
        "Feeling down, depressed, or hopeless",
        "Trouble falling or staying asleep",
        "Feeling tired or having little energy",
        "Poor appetite or overeating",
        "Feeling bad about yourself",
        "Trouble concentrating on things",
        "Moving or speaking slowly or feeling restless",
        "Thoughts that you would be better off dead",
        "Overall mood today (10 = excellent)"
    ]

    if "answers" not in st.session_state:
        st.session_state.answers = [5]*10

    name = st.text_input("Full Name")
    contact = st.text_input("Contact Number")

    with st.form("checkin"):
        st.subheader("📋 Daily Check-in")
        temp = []
        for i, q in enumerate(questions):
            temp.append(st.slider(q, 0, 10, st.session_state.answers[i]))

        st.markdown("---")
        journal = st.text_area(
            "📝 Journal — how are you feeling today? (optional)",
            placeholder="Write anything on your mind..."
        )
        submitted = st.form_submit_button("Submit Check-in")

    # reverse score first 9 questions (higher = worse, so flip)
    scored = temp[:]
    for i in range(9):
        scored[i] = 10 - scored[i]
    avg = sum(scored) / 10

    st.subheader(f"Your Score: {avg:.1f} / 10")
    display_gauge(avg)
    feedback(avg)

    if submitted:
        if not name or not contact:
            st.error("Please enter your name and contact number")
        else:
            create_table()
            add_entry(
                datetime.now().strftime("%Y-%m-%d"),
                name, contact, scored, avg, journal
            )
            st.success("✅ Check-in saved!")
            st.session_state.answers = [5]*10
            st.rerun()

    st.markdown("---")
    st.header("📊 Your History")

    if name:
        rows = get_entries_by_name(name)
        if rows:
            cols = ["ID","Date","Name","Contact",
                    "Q1","Q2","Q3","Q4","Q5",
                    "Q6","Q7","Q8","Q9","Q10","Average","Journal"]
            df = pd.DataFrame(rows, columns=cols)

            weekly_summary(df)

            st.markdown("---")
            st.subheader("📈 Mood Trend")
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df["Date"],
                y=df["Average"],
                mode="lines+markers",
                line=dict(color="#3498db", width=2),
                marker=dict(size=8)
            ))
            fig.update_layout(
                yaxis=dict(range=[0,10], title="Score"),
                xaxis=dict(title="Date"),
                title="Your Mental Health Over Time"
            )
            st.plotly_chart(fig, use_container_width=True)

            st.markdown("---")
            st.subheader("📝 Journal Entries")
            journal_df = df[df["Journal"].notna() & (df["Journal"] != "")][["Date","Average","Journal"]]
            if not journal_df.empty:
                for _, row in journal_df.iterrows():
                    with st.expander(f"{row['Date']} — Score: {row['Average']:.1f}"):
                        st.write(row["Journal"])
            else:
                st.info("No journal entries yet")

        else:
            st.info("No records found. Complete a check-in above!")

create_table()
app_main()