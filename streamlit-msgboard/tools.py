from datetime import datetime
import streamlit as st
from streamlit_file_browser import st_file_browser
from googlesearch import search

#support funcs if reqd
@st.dialog("File browser", width = "large")
def open_browser():
    event = st_file_browser(
        path=".",
        show_preview=True,
        show_upload_file=True,
        show_download_file=True,
        show_new_folder=True,
        show_delete_file=False,
    )
    
    if event:
        st.write("Selected/Triggered Event:", event)


# TOOLS FUNCTIONS

def time_tool():
    with st.expander("Time tool"):
        if st.button("show time"):
            st.write(datetime.now())

def file_browser(): #maybe jank this up and work out how to pass session no as a var
    with st.expander("File browser"):
        if st.button("open file explorer"):
            open_browser()

def google_search_tool(query):
    with st.expander("Google search tool"):
        if st.button("search"):
            results = search(query, num_results=5)
            for result in results:
                st.write(result.title)
                st.write(result.description)
    
TOOLS_DICT = {
    "time": {
        "description": "Shows your agent the current time.",
        "tool": time_tool
    },
    "file_browser": {
        "description": "Gives agent access to folders on system",
        "tool": file_browser
    },
    "google_search": {
        "description": "Allows agent to search the web for information.",
        "tool": google_search_tool
    }
}

