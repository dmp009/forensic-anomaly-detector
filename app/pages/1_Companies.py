from common import company_view, names, setup  # noqa: I001

import streamlit as st

setup("Companies")
st.title("Company detail")
labels = {f"{n} ({t})": t for t, n in names().items()}
choice = st.selectbox("Company", list(labels))
company_view(labels[choice])
