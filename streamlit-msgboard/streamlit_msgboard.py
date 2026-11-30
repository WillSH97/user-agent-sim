import streamlit as st
import psycopg2
from datetime import datetime

LOGIN_HEARTBEATTIME = 5

# TOOLS FUNCTIONS

def time_tool():
    with st.expander("Time tool"):
        if st.button("show time", disabled = check_if_active()):
            st.write(datetime.now())
    
TOOLS_DICT = {
    "time": {
        "description": "Shows your agent the current time.",
        "tool": time_tool
    
    }
}






def get_conn():
    return psycopg2.connect(
        host="db",
        database="test",
        user="myuser",
        password="mypassword",
        port="5432"
    )

def init_chats(chat_room):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f'''
        CREATE TABLE IF NOT EXISTS msgboard_{int(chat_room)}(
            id SERIAL PRIMARY KEY,
            name VARCHAR NOT NULL,
            message VARCHAR NOT NULL
        )
    ''')
    cur.execute(f'''
        CREATE TABLE IF NOT EXISTS statuses_{int(chat_room)}(
            user_type VARCHAR PRIMARY KEY,
            sign_in_activity TIMESTAMP NOT NULL
        )
    ''')
    conn.commit()
    cur.close()
    conn.close()

def init_agent_vars(chat_room):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f'''
        CREATE TABLE IF NOT EXISTS agent_{int(chat_room)}(
            singleton_id BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (singleton_id),
            system_prompt VARCHAR,
            tools TEXT[]
        )
    ''')
    conn.commit()
    cur.close()
    conn.close()

def check_agent_vars(chat_room):
    '''returns sys_prompt and tools list if avail, otherwise tuple of None and None'''
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        f'''
        SELECT * FROM public.agent_{int(chat_room)}
        ''',
    )
    results = cur.fetchone()
    cur.close()
    conn.close()
    if results is None:
        return None, None
    else:
        return results[1], results[2] #system_prompt, tools

def logged_in(chat_room, user_type):
    '''Returns True if user_type had a heartbeat within LOGIN_HEARTBEATTIME seconds'''
    conn = get_conn()
    cur = conn.cursor()
    # Let Postgres handle the time comparison to avoid UTC vs local timezone mismatches
    cur.execute(
        f'''
        SELECT 1 FROM public.statuses_{int(chat_room)}
        WHERE user_type = %s
          AND sign_in_activity > NOW() - INTERVAL '%s seconds'
        ''',
        (user_type, LOGIN_HEARTBEATTIME)
    )
    is_active = cur.fetchone() is not None
    cur.close()
    conn.close()
    return is_active

def login(chat_room, user_type):
    '''Inserts user or updates heartbeat timestamp if already present'''
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        f'''
        INSERT INTO public.statuses_{int(chat_room)} (user_type, sign_in_activity)
        VALUES (%s, NOW())
        ON CONFLICT (user_type)
        DO UPDATE SET sign_in_activity = NOW()
        ''',
        (user_type,)
    )
    conn.commit()
    cur.close()
    conn.close()

def agent_edit(chat_room, system_prompt: str, tools: list[str]):
    '''edit agent sys prompt, tools etc'''
    # invalid = set(tools) - TOOLS_DICT.keys()
    # if invalid:
    #     st.error(f"Unknown tools: {sorted(invalid)}. Available: {sorted(TOOLS_DICT)}")
    #     return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        f'''
        INSERT INTO public.agent_{int(chat_room)} (singleton_id, system_prompt, tools)
        VALUES (TRUE, %s, %s)
        ON CONFLICT (singleton_id)
        DO UPDATE SET
            system_prompt = EXCLUDED.system_prompt,
            tools = EXCLUDED.tools
        ''',
        (system_prompt, tools)
    )
    conn.commit()
    cur.close()
    conn.close()

@st.fragment(run_every=f"{LOGIN_HEARTBEATTIME}s")
def login_heartbeat(chat_room, user_type):
    login(chat_room, user_type)

def return_messages(chat_room):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f'SELECT name, message FROM public.msgboard_{int(chat_room)} ORDER BY id ASC')
    return_list = [{"name": row[0], "message": row[1]} for row in cur.fetchall()]
    cur.close()
    conn.close()
    return return_list

def send_message(chat_room, user_type, message):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        f'INSERT INTO public.msgboard_{int(chat_room)} (name, message) VALUES (%s, %s)',
        (user_type, message)
    )
    conn.commit()
    cur.close()
    conn.close()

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
        if logged_in(room, role):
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
            with st.container(border = True):
                st.write("### Tools")
                if st.session_state["tools"]:
                    for tool in st.session_state["tools"]:
                        st.write(f"### {tool}")
                        st.write(f"Description: {TOOLS_DICT[tool]['description']}")
                        if st.session_state["user_type"] == 'Agent':
                            TOOLS_DICT[tool]["tool"]()
    
            # if st.session_state["user_type"] == 'Agent':
            #     if st.button("refresh system prompt and tools"):
            #         st.session_state["system_prompt"], st.session_state["tools"] = check_agent_vars(st.session_state["room_number"])
            #         st.rerun()
            if st.session_state["user_type"] == 'User':
                if st.button("edit system prompt and tools", disabled = check_if_active()):
                    create_agent_dialog(st.session_state["system_prompt"], st.session_state["tools"])
        
        check_updates(st.session_state["room_number"], st.session_state["user_type"])
        