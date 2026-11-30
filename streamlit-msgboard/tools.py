from datetime import datetime
import streamlit as st

# TOOLS FUNCTIONS

def time_tool():
    with st.expander("Time tool"):
        if st.button("show time"):
            st.write(datetime.now())
    
TOOLS_DICT = {
    "time": {
        "description": "Shows your agent the current time.",
        "tool": time_tool
    
    }
}

