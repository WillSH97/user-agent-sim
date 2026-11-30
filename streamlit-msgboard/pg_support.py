import psycopg2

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

def logged_in(chat_room, user_type, LOGIN_HEARTBEATTIME):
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