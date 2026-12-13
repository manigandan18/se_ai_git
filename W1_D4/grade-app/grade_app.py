"""
Student Grade Manager - Streamlit (Social Eagle CAIE · Week 1 · Day 4)

Run:  streamlit run grade_app.py
"""

import altair as alt
import pandas as pd
import streamlit as st

# ─────────────────────────────────────────────────────────────
# Page setup (must be the first Streamlit call)
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Student Grade Manager",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────
# Grading logic - brought over from Day 2 unchanged
# ─────────────────────────────────────────────────────────────
def get_grade(mark):
    if mark >= 90:
        return "A"
    elif mark >= 80:
        return "B"
    elif mark >= 70:
        return "C"
    elif mark >= 60:
        return "D"
    else:
        return "E"


GRADE_COLOURS = {  # background, text
    "A": ("#dcfce7", "#166534"),
    "B": ("#dbeafe", "#1e40af"),
    "C": ("#fef9c3", "#854d0e"),
    "D": ("#ffedd5", "#9a3412"),
    "E": ("#fee2e2", "#991b1b"),
}

# ─────────────────────────────────────────────────────────────
# Session state - survives every rerun (the key idea of Day 4)
# ─────────────────────────────────────────────────────────────
if "students" not in st.session_state:
    st.session_state.students = []          # list of {"name": str, "mark": int}

# ─────────────────────────────────────────────────────────────
# Look and feel
# ─────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp, button, input, textarea {
    font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}
.stApp { background: #f4f6fb; }
.block-container { padding-top: 4.5rem; padding-bottom: 3rem; max-width: 1180px; }
#MainMenu, footer, header [data-testid="stToolbar"] { visibility: hidden; }

/* Hero */
.hero {
    background: radial-gradient(circle at 85% 20%, #2b4c8c 0%, transparent 45%),
                linear-gradient(135deg, #14213d 0%, #1d3461 100%);
    border-radius: 22px; padding: 30px 34px; color: #fff;
    box-shadow: 0 18px 40px -18px rgba(20, 33, 61, .55);
    margin-bottom: 1.6rem; position: relative; overflow: hidden;
}
.hero:after {
    content: "🎓"; position: absolute; right: 28px; top: 14px;
    font-size: 92px; opacity: .14; transform: rotate(-12deg);
}
.hero .kicker { font-size: .78rem; letter-spacing: .14em; text-transform: uppercase;
    color: #fca311; font-weight: 700; }
.hero h1 { color: #fff; font-size: 2.15rem; font-weight: 800; margin: .25rem 0 .35rem; padding: 0; }
.hero p { color: #c9d3e8; margin: 0; font-size: 1rem; }
.scale { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 18px; }
.scale span { background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.16);
    padding: 5px 12px; border-radius: 999px; font-size: .8rem; color: #e8edf7; }
.scale b { color: #fca311; margin-right: 4px; }

/* Cards (bordered containers) */
[class*="st-key-card"] {
    background: #ffffff; border: 1px solid #e6e9f2 !important; border-radius: 18px !important;
    box-shadow: 0 6px 22px -14px rgba(20, 33, 61, .35); padding: 20px 20px 18px !important;
}
.card-title { font-weight: 800; font-size: 1.08rem; color: #14213d; margin-bottom: .15rem; }
.card-sub { color: #6b7591; font-size: .86rem; margin-bottom: .6rem; }

/* Metrics */
[data-testid="stMetric"] {
    background: #ffffff; border: 1px solid #e6e9f2; border-radius: 16px;
    padding: 16px 18px 14px; box-shadow: 0 6px 22px -16px rgba(20, 33, 61, .4);
    border-top: 4px solid var(--accent, #14213d); min-height: 128px;
}
[data-testid="stMetricLabel"] p { color: #6b7591 !important; font-weight: 600; font-size: .85rem; }
[data-testid="stMetricValue"] { color: #14213d; font-weight: 800; }
[data-testid="stMetricDelta"] { font-weight: 600; }
.st-key-m_count [data-testid="stMetric"] { --accent: #14213d; }
.st-key-m_avg   [data-testid="stMetric"] { --accent: #fca311; }
.st-key-m_high  [data-testid="stMetric"] { --accent: #22c55e; }
.st-key-m_low   [data-testid="stMetric"] { --accent: #ef4444; }
[data-testid="stMetricDelta"] { background: #f1f3f9; color: #3b4664 !important; }

/* Phones */
@media (max-width: 640px) {
    .hero { padding: 24px 22px; }
    .hero:after { display: none; }
    .hero h1 { font-size: 1.7rem; }
}

/* Form */
[data-testid="stForm"] { border: none; padding: 0; }
.stTextInput input, .stNumberInput input {
    border-radius: 12px !important; background: #f7f8fc !important; color: #14213d !important;
}
.stTextInput label p, .stNumberInput label p { font-weight: 600; color: #14213d; }
/* The "Press Enter to submit" hint is drawn inside the input and overlaps the text */
[data-testid="InputInstructions"] { display: none; }

/* Buttons */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
    border-radius: 12px; font-weight: 700; padding: .55rem 1rem;
    transition: transform .08s ease, box-shadow .15s ease;
}
[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #fca311, #f58a07); color: #14213d; border: none;
    box-shadow: 0 8px 18px -10px rgba(245, 138, 7, .9);
}
[data-testid="stFormSubmitButton"] > button:hover { transform: translateY(-1px); color: #14213d; }
.stButton > button:hover { transform: translateY(-1px); }

/* Empty state */
.empty { text-align: center; padding: 46px 20px; color: #6b7591; }
.empty .big { font-size: 46px; }
.empty h3 { color: #14213d; margin: .4rem 0 .2rem; font-weight: 800; }

/* Grade pill legend under the chart */
.pill { display: inline-block; min-width: 30px; text-align: center; padding: 2px 10px;
    border-radius: 999px; font-weight: 800; font-size: .8rem; margin-right: 6px; }
</style>
""",
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────────────────────
# Hero
# ─────────────────────────────────────────────────────────────
st.markdown(
    """
<div class="hero">
  <div class="kicker">Week 1 · Day 4 · Streamlit</div>
  <h1>Student Grade Manager</h1>
  <p>Add students, see their grades instantly, and track how the class is doing.</p>
  <div class="scale">
    <span><b>A</b>90–100</span><span><b>B</b>80–89</span><span><b>C</b>70–79</span>
    <span><b>D</b>60–69</span><span><b>E</b>below 60</span>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

left, right = st.columns([1, 2.1], gap="large")

# ─────────────────────────────────────────────────────────────
# Left: add-student form + manage
# ─────────────────────────────────────────────────────────────
with left:
    with st.container(key="card_add"):
        st.markdown('<div class="card-title">➕ Add a student</div>'
                    '<div class="card-sub">Marks must be between 0 and 100.</div>',
                    unsafe_allow_html=True)

        with st.form("add", clear_on_submit=True):
            name = st.text_input("Name", placeholder="e.g. Priya", max_chars=40)
            mark = st.number_input("Mark", min_value=0, max_value=100, value=None,
                                   step=1, placeholder="0 – 100")
            submitted = st.form_submit_button("Add student", use_container_width=True)

        if submitted:
            clean_name = " ".join(name.split()).title()
            if not clean_name:
                st.error("Please enter the student's name.")
            elif mark is None:
                st.error("Please enter a mark between 0 and 100.")
            else:
                mark = int(mark)
                st.session_state.students.append({"name": clean_name, "mark": mark})
                st.toast(f"{clean_name} added · Grade {get_grade(mark)}", icon="✅")

    if st.session_state.students:
        with st.container(key="card_manage"):
            st.markdown('<div class="card-title">🛠️ Manage</div>', unsafe_allow_html=True)
            labels = [f"{i + 1}. {s['name']} ({s['mark']})"
                      for i, s in enumerate(st.session_state.students)]
            to_remove = st.selectbox("Remove a student", options=range(len(labels)),
                                     format_func=lambda i: labels[i],
                                     label_visibility="collapsed")
            c1, c2 = st.columns(2)
            if c1.button("Remove", use_container_width=True):
                removed = st.session_state.students.pop(to_remove)
                st.toast(f"Removed {removed['name']}", icon="🗑️")
                st.rerun()
            if c2.button("Clear all", use_container_width=True, type="secondary"):
                st.session_state.students = []
                st.rerun()
    else:
        if st.button("✨ Load sample class", use_container_width=True):
            st.session_state.students = [
                {"name": "Priya", "mark": 92}, {"name": "Arun", "mark": 78},
                {"name": "Divya", "mark": 83}, {"name": "Karthik", "mark": 59},
                {"name": "Meena", "mark": 67},
            ]
            st.rerun()

# ─────────────────────────────────────────────────────────────
# Right: metrics, table, distribution
# ─────────────────────────────────────────────────────────────
with right:
    students = st.session_state.students

    if not students:
        with st.container(key="card_empty"):
            st.markdown(
                """<div class="empty"><div class="big">📋</div>
                <h3>No students yet</h3>
                <div>Add your first student on the left, or load a sample class to try it out.</div>
                </div>""",
                unsafe_allow_html=True,
            )
    else:
        marks = [s["mark"] for s in students]
        average = sum(marks) / len(marks)
        top = max(students, key=lambda s: s["mark"])
        bottom = min(students, key=lambda s: s["mark"])

        m1, m2, m3, m4 = st.columns(4)
        with m1.container(key="m_count"):
            st.metric("Students", len(students), "in class",
                      delta_color="off", delta_arrow="off")
        with m2.container(key="m_avg"):
            st.metric("Class average", f"{average:.1f}", f"Grade {get_grade(average)}",
                      delta_color="off", delta_arrow="off")
        with m3.container(key="m_high"):
            st.metric("Highest", top["mark"], top["name"],
                      delta_color="off", delta_arrow="off")
        with m4.container(key="m_low"):
            st.metric("Lowest", bottom["mark"], bottom["name"],
                      delta_color="off", delta_arrow="off")

        with st.container(key="card_results"):
            st.markdown('<div class="card-title">📊 Results</div>'
                        '<div class="card-sub">Every student with their mark and grade.</div>',
                        unsafe_allow_html=True)

            df = pd.DataFrame(students)
            df["grade"] = df["mark"].apply(get_grade)
            df.index = range(1, len(df) + 1)
            df.columns = ["Name", "Mark", "Grade"]

            def colour_grade(g):
                bg, fg = GRADE_COLOURS[g]
                return f"background-color: {bg}; color: {fg}; font-weight: 800; text-align: center;"

            styled = df.style.map(colour_grade, subset=["Grade"])
            st.dataframe(
                styled,
                use_container_width=True,
                height=min(38 + 35 * len(df), 420),
                column_config={
                    "Name": st.column_config.TextColumn("Name", width="medium"),
                    "Mark": st.column_config.ProgressColumn(
                        "Mark", min_value=0, max_value=100, format="%d", width="medium"),
                    "Grade": st.column_config.TextColumn("Grade", width="small"),
                },
            )

        with st.container(key="card_dist"):
            st.markdown('<div class="card-title">🏅 Grade distribution</div>',
                        unsafe_allow_html=True)
            counts = (df["Grade"].value_counts()
                      .reindex(list(GRADE_COLOURS), fill_value=0))
            chart_df = pd.DataFrame({"Grade": counts.index, "Students": counts.values})
            chart = (
                alt.Chart(chart_df)
                .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=46)
                .encode(
                    x=alt.X("Grade:N", sort=list(GRADE_COLOURS),
                            axis=alt.Axis(labelAngle=0, title=None, labelFontSize=13,
                                          labelFontWeight="bold")),
                    y=alt.Y("Students:Q", axis=alt.Axis(tickMinStep=1, title=None)),
                    color=alt.Color("Grade:N", legend=None,
                                    scale=alt.Scale(domain=list(GRADE_COLOURS),
                                                    range=["#22c55e", "#3b82f6", "#eab308",
                                                           "#f97316", "#ef4444"])),
                    tooltip=["Grade", "Students"],
                )
                .properties(height=220)
                .configure(background="#ffffff", font="Plus Jakarta Sans, system-ui, sans-serif")
                .configure_view(strokeWidth=0)
                .configure_axis(grid=True, gridColor="#eef1f8", domain=False,
                                labelColor="#6b7591", tickColor="#ffffff")
            )
            st.altair_chart(chart, use_container_width=True, theme=None)
            legend = "".join(
                f'<span class="pill" style="background:{bg};color:{fg}">{g} · {counts[g]}</span>'
                for g, (bg, fg) in GRADE_COLOURS.items()
            )
            st.markdown(legend, unsafe_allow_html=True)
