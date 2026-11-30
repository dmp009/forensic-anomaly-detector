from common import company_view, setup  # noqa: I001

import streamlit as st

setup("Wirecard")
st.title("Would it have caught Wirecard?")
st.markdown(
    "Wirecard AG, the German payments company that collapsed in June 2020 after EUR 1.9 billion of cash held with "
    "third-party partners turned out not to exist. Screened as of its FY2018 annual report (April 2019) with the same "
    "ratios and the same prompt. Figures come from the annual reports with page references (config/wirecard.yaml); "
    "the press and short-seller allegations public by then were withheld so only numbers and management text count.")
st.markdown(
    "**Short answer: partly.** Beneish never flags it: the M-Score sits between -2.6 and -2.3 in every year, because "
    "the fraud inflated cash and partner receivables while keeping margins, growth and accruals looking normal. The "
    "model does point at the right place, the acquiring-partner receivables that management called transitory and "
    "the operating cash flow flattered by a definition change, but scores it 4 out of 10 and passes. On the pre-set "
    "cutoff of 6 the screen would not have shorted it.")
company_view("WDI", "EUR")
