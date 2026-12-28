import plotly.express as px
import streamlit as st

from finder import DEFAULT_BOARDS, collect

st.set_page_config(page_title="Freshman Internship Finder", page_icon="🔎", layout="wide")


@st.cache_data(ttl=3600, show_spinner="Collecting postings...")
def load(boards: tuple[str, ...]):
    return collect(list(boards))


st.title("Freshman Internship Finder")
st.caption("Summer 2027 data and software internships, screened for roles a first-year "
           "might be able to get. Always check the posting before applying.")

with st.sidebar:
    boards = st.multiselect("Greenhouse company boards", DEFAULT_BOARDS, DEFAULT_BOARDS)

frame, failed = load(tuple(boards))
if failed:
    st.warning("Could not load: " + ", ".join(failed))
if frame.empty:
    st.info("No matching postings right now.")
    st.stop()

groups = ["Remote", "Bay Area", "Out of state, housing mentioned",
          "Other California", "Out of state, housing not stated"]
with st.sidebar:
    chosen = st.multiselect("Locations", groups, groups[:3])
    described = st.checkbox("Only postings whose description was read")
    query = st.text_input("Search company or title").strip()

view = frame[frame.group.isin(chosen)]
if described:
    view = view[view.source == "Greenhouse API"]
if query:
    view = view[view.company.str.contains(query, case=False, regex=False)
                | view.title.str.contains(query, case=False, regex=False)]

a, b, c = st.columns(3)
a.metric("Matches", len(view))
b.metric("Companies", view.company.nunique())
c.metric("Description read", int((view.source == "Greenhouse API").sum()))
if view.empty:
    st.info("Nothing matches these filters. Try adding more locations.")
    st.stop()

left, right = st.columns(2)
counts = view.group.value_counts().rename_axis("Location").reset_index(name="Postings")
left.plotly_chart(px.bar(counts, x="Postings", y="Location", orientation="h",
                         title="Postings by location"))
top = view.company.value_counts().head(10).rename_axis("Company").reset_index(name="Postings")
fig = px.bar(top, x="Postings", y="Company", orientation="h", title="Top companies")
fig.update_yaxes(autorange="reversed")
right.plotly_chart(fig)

st.dataframe(view, hide_index=True,
             column_config={"url": st.column_config.LinkColumn("Link", display_text="Open"),
                            "posted": st.column_config.DateColumn("Posted")})
st.download_button("Download CSV", view.to_csv(index=False), "internships.csv", "text/csv")

st.markdown("**How screening works:** postings for graduate students, juniors or seniors "
            "are dropped. 'Title and degree level only' means the requirements have not "
            "been read, so treat those as leads.")
