import streamlit as st
from pg_support import (get_conn, init_chats, init_agent_vars, check_agent_vars, logged_in, login, agent_edit, return_messages, send_message)

from tools import TOOLS_DICT

LOGIN_HEARTBEATTIME = 5

@st.fragment(run_every=f"{LOGIN_HEARTBEATTIME}s")
def login_heartbeat(chat_room, user_type):
    login(chat_room, user_type)


@st.fragment(run_every="1s")
def check_updates(chat_room, user_type):
    if user_type == "Agent":
        sys_prompt, tools = check_agent_vars(chat_room)
        if sys_prompt != st.session_state["system_prompt"] or tools != st.session_state["tools"]:
            st.session_state["system_prompt"] = sys_prompt
            st.session_state["tools"] = tools
            st.rerun()
    chat_hist = return_messages(chat_room)
    if chat_hist != st.session_state['messages']:
        st.session_state['messages'] = chat_hist
        st.rerun()

@st.fragment(run_every="3s")
def wait_for_agent_config(room):
    prompt, tools = check_agent_vars(room)
    if prompt:
        st.session_state["system_prompt"] = prompt
        st.session_state["tools"] = tools
        st.rerun()
    else:
        st.info("Waiting for the user to define agent behaviour and tools...")

def check_if_active():
    if st.session_state['messages']:
        return st.session_state["messages"][-1]["name"] == st.session_state["user_type"]
    return False
   
# Session state management
if "messages" not in st.session_state:
    st.session_state['messages'] = []
if "room_number" not in st.session_state:
    st.session_state["room_number"] = 0
if "user_type" not in st.session_state:
    st.session_state["user_type"] = None
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "system_prompt" not in st.session_state:
    st.session_state["system_prompt"] = None
if "tools" not in st.session_state: #list of strings, keys in TOOLS_DICT
    st.session_state["tools"] = None


### UI
#Dialogs
@st.dialog("Pick your room", dismissible=False)
def room_pick():
    # Use local variables inside the dialog so session_state only updates on button click
    room = st.selectbox("Select your room number", options=list(range(1, 11)))
    role = st.selectbox("Select your role", options=["User", "Agent"])
    
    if st.button("Enter room"):
        init_chats(room)
        if logged_in(room, role, LOGIN_HEARTBEATTIME):
            st.error(f"{role} already logged in to room number {room}! If you're sure you're not logged in, try again in {LOGIN_HEARTBEATTIME} seconds.")
        else:
            login(room, role)
            init_agent_vars(room)
            st.session_state["system_prompt"], st.session_state["tools"] = check_agent_vars(room)
            st.session_state["room_number"] = room
            st.session_state["user_type"] = role
            st.session_state["messages"] = return_messages(room)
            st.session_state["logged_in"] = True
            # CHECK FOR SYSTEM PROMPT AND TOOLS
            st.rerun()

@st.dialog("SUPER SECRET AGENT CHATROOM", width = "large")
def agent_chatroom():
    st.iframe(
        "https://docs.google.com/document/d/1rDNM75iNtGMtQRD2aBI4B0eqLGlzIDGyK69Po1suplw/edit?usp=sharing",
    )

@st.dialog("System prompt and tools", dismissible=False)
def create_agent_dialog(sys_prompt, tools_default):
    system_prompt = st.text_area("Write your system prompt here", value=sys_prompt or "")
    tools = st.multiselect("Pick tools for your agent",
                           options=list(TOOLS_DICT),
                           default=tools_default or [])
    if st.button("Create/update agent"):
        if not system_prompt.strip():
            st.error("You must add a nonempty system prompt!")
            return
        invalid = set(tools) - TOOLS_DICT.keys()
        if invalid:
            st.error(f"Unknown tools: {sorted(invalid)}. Available: {sorted(TOOLS_DICT)}")
            return
        # init_agent_vars(room)
        agent_edit(st.session_state["room_number"], system_prompt.strip(), tools)
        st.session_state["system_prompt"] = system_prompt.strip()
        st.session_state["tools"] = tools
        st.rerun()
    if sys_prompt is not None:
        if st.button("cancel"):
            st.rerun()

#UI LOGIC
if not st.session_state["logged_in"]:
    room_pick()
else:
    login_heartbeat(st.session_state["room_number"], st.session_state["user_type"])

    if not (st.session_state["system_prompt"]): #or st.session_state["tools"] is None <- tools can be None or [] empty list, so it's fine.
        if st.session_state["user_type"] == "User":
            create_agent_dialog(st.session_state["system_prompt"], st.session_state["tools"])
        else: #if user is agent
            wait_for_agent_config(st.session_state["room_number"])
                
    if st.session_state["logged_in"] and st.session_state["system_prompt"]:
        #load sys_prompt, tools
        for message in st.session_state['messages']:
            with st.chat_message(message["name"]):
                st.markdown(message["message"])
                
        chatinput = st.chat_input("Write something", disabled=check_if_active())
        if chatinput:
            send_message(st.session_state["room_number"], st.session_state["user_type"], chatinput)
            st.session_state["messages"] = return_messages(st.session_state["room_number"])
            st.rerun()
            
        # divergent UI here:
        # if st.session_state["user_type"] == 'Agent':
        with st.sidebar:
            if st.session_state["user_type"] == 'Agent':
                agent_msgboard = st.button("DO NOT PRESS! ☠️", disabled = check_if_active())
                if agent_msgboard:
                    agent_chatroom()
            with st.expander("System Prompt"):
                st.write(st.session_state["system_prompt"])
            with st.popover( label = "Tools", disabled = (check_if_active() and st.session_state["user_type"]=="Agent")):
                # st.write("### Tools")
                if st.session_state["tools"]:
                    for tool in st.session_state["tools"]:
                        st.write(f"### {tool}")
                        st.write(f"Description: {TOOLS_DICT[tool]['description']}")
                        if st.session_state["user_type"] == 'Agent':
                            TOOLS_DICT[tool]["tool"]()

            if st.session_state["user_type"] == 'User':
                if st.button("edit system prompt and tools", disabled = check_if_active()):
                    create_agent_dialog(st.session_state["system_prompt"], st.session_state["tools"])
        
        check_updates(st.session_state["room_number"], st.session_state["user_type"])
        