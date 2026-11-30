from common import ROOT, setup  # noqa: I001

import streamlit as st

setup("Methodology")
st.markdown((ROOT / "docs" / "methodology.md").read_text())
with st.expander("The prompt, verbatim"):
    st.code((ROOT / "prompts" / "forensic_prompt.txt").read_text(), language=None)
with st.expander("The output contract added to it"):
    st.code((ROOT / "prompts" / "output_contract.txt").read_text(), language=None)
