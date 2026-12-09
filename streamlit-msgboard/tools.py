from datetime import datetime
import streamlit as st
from streamlit_file_browser import st_file_browser
from ddgs import DDGS

search_session = DDGS()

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

def search_tool():
    with st.expander("Google search tool"):
        query = st.text_input("enter your google search here")
        engine = st.selectbox("search engine", ['bing', 'brave', 'duckduckgo', 'google', 'grokipedia', 'mojeek', 'startpage', 'yandex', 'yahoo', 'wikipedia'])
        if st.button("search"):
            with st.spinner("running query..."):
                results = search_session.text(query, max_results=5, backend=engine)
            for result in results:
                st.write(f'### {result["title"]}')
                st.write(search_session.extract(result["href"], fmt = "text_plain")["content"])
    
TOOLS_DICT = {
    "time": {
        "description": "Shows your agent the current time.",
        "tool": time_tool
    },
    "file_browser": {
        "description": "Gives agent access to folders on system",
        "tool": file_browser
    },
    "duckduckgo_search": {
        "description": "Allows agent to search the web for information.",
        "tool": search_tool
    }
}

