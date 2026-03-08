import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
from contextlib import contextmanager

# --- CONFIGURATION ---
DB_FILE = "bachelor_house_pro.db"
st.set_page_config(page_title="Bachelor Manager Pro", layout="wide", page_icon="🏠")

# --- CUSTOM CSS ---
st.markdown("""
    <style>
    .stButton>button { width: 100%; border-radius: 5px; height: 3em; background-color: #007BFF; color: white; }
    .stExpander { border: 1px solid #f0f2f6; border-radius: 10px; }
    [data-testid="stMetricValue"] { font-size: 24px; color: #007BFF; }
    div[data-testid="column"] { padding: 15px; border-radius: 10px; background-color: #f8f9fa; margin: 5px; border: 1px solid #e9ecef; }
    </style>
    """, unsafe_allow_html=True)

# --- DATABASE ENGINE ---
@contextmanager
def db_conn():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    try: yield conn
    finally: conn.close()

def init_db():
    with db_conn() as conn:
        c = conn.cursor()
        c.execute('CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY, name TEXT UNIQUE)')
        c.execute('''CREATE TABLE IF NOT EXISTS expenses 
                     (id INTEGER PRIMARY KEY, date TEXT, category TEXT, 
                      amount REAL, description TEXT, paid_by TEXT, created_at TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS meals 
                     (id INTEGER PRIMARY KEY, date TEXT, member_name TEXT, 
                      meal_count REAL, host_member TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS deposits 
                     (id INTEGER PRIMARY KEY, date TEXT, member_name TEXT, 
                      amount REAL, note TEXT)''')
        conn.commit()

def get_members():
    with db_conn() as conn:
        df = pd.read_sql("SELECT name FROM members", conn)
    return df['name'].tolist()

def save_admin_changes(table_name, edited_df):
    with db_conn() as conn:
        conn.execute(f"DELETE FROM {table_name}")
        edited_df.to_sql(table_name, conn, if_exists="append", index=False)
    st.success(f"♻️ {table_name} updated successfully!")
    st.rerun()

# --- PAGE FUNCTIONS ---




def page_summary():
    st.title("📊 Final Financial Summary")
    
    # Selection for period
    col_y, col_m = st.columns(2)
    y = col_y.selectbox("Year", [2025, 2026], index=1)
    m_idx = col_m.selectbox("Month", range(1, 13), index=datetime.now().month-1)
    m_str = f"{y}-{str(m_idx).zfill(2)}"
    
    members = get_members()
    if not members:
        st.info("Please add members in the sidebar to begin tracking.")
        return

    with db_conn() as conn:
        # Global Calculations
        market = pd.read_sql("SELECT SUM(amount) FROM expenses WHERE date LIKE ? AND category='Market'", conn, params=(f"{m_str}%",)).iloc[0,0] or 0.0
        meals_t = pd.read_sql("SELECT SUM(meal_count) FROM meals WHERE date LIKE ?", conn, params=(f"{m_str}%",)).iloc[0,0] or 0.0
        util_t = pd.read_sql("SELECT SUM(amount) FROM expenses WHERE date LIKE ? AND category='Utility'", conn, params=(f"{m_str}%",)).iloc[0,0] or 0.0
        
        rate = market / meals_t if meals_t > 0 else 0.0
        avg_u = util_t / len(members) if len(members) > 0 else 0.0
        
        st.metric("Current Meal Rate", f"{rate:.2f} ৳")
        st.divider()

        summary_data = []
        for m in members:
            # 1. Meal Data
            mm = pd.read_sql("SELECT SUM(meal_count) FROM meals WHERE date LIKE ? AND host_member=?", conn, params=(f"{m_str}%", m)).iloc[0,0] or 0.0
            meal_cost = mm * rate
            
            # 2. Rent Data
            rent_only = pd.read_sql("SELECT SUM(amount) FROM expenses WHERE date LIKE ? AND category='Rent' AND description LIKE ?", conn, params=(f"{m_str}%", f"%{m}%")).iloc[0,0] or 0.0
            rent_plus_utility = rent_only + avg_u
            
            # 3. Bua Data
            bua_cost = pd.read_sql("SELECT SUM(amount) FROM expenses WHERE date LIKE ? AND category='Bua' AND description LIKE ?", conn, params=(f"{m_str}%", f"%{m}%")).iloc[0,0] or 0.0
            
            # 4. Deposit/Contribution Data
            direct_dep = pd.read_sql("SELECT SUM(amount) FROM deposits WHERE date LIKE ? AND member_name=?", conn, params=(f"{m_str}%", m)).iloc[0,0] or 0.0
            shopping_paid = pd.read_sql("SELECT SUM(amount) FROM expenses WHERE date LIKE ? AND paid_by=? AND category != 'Rent'", conn, params=(f"{m_str}%", m)).iloc[0,0] or 0.0
            total_deposit = direct_dep + shopping_paid

            # Totals
            total_bill = rent_plus_utility + meal_cost + bua_cost
            net_payable = total_bill - total_deposit
            
            summary_data.append({
                "Name": m,
                "Rent + Utility": round(rent_plus_utility, 2),
                "Meal Cost": round(meal_cost, 2),
                "Bua": round(bua_cost, 2),
                "Total": round(total_bill, 2),
                "Deposit": round(total_deposit, 2),
                "Net Payable": round(net_payable, 2),
                "Paid or Not": False # This is the key for the checkbox
            })

    df_final = pd.DataFrame(summary_data)
    st.subheader(f"Account Statement: {m_str}")
    
    # The Editor allows interactive checkboxes
    edited_df = st.data_editor(
        df_final,
        column_config={
            "Paid or Not": st.column_config.CheckboxColumn(
                "Settled",
                help="Tick this only when the member has fully paid their Net Payable.",
                default=False,
            ),
            "Net Payable": st.column_config.NumberColumn("Net Payable (৳)", format="%.2f ৳"),
        },
        disabled=["Name", "Rent + Utility", "Meal Cost", "Bua", "Total", "Deposit", "Net Payable"],
        hide_index=True, 
        use_container_width=True
    )

    # --- UPDATED LOGIC HERE ---
    total_members = len(members)
    settled_members = edited_df["Paid or Not"].sum() # Counts how many are True
    
    if settled_members == total_members:
        st.balloons()
        st.success(f"🎊 Excellent! All {total_members} members have cleared their dues for {m_str}.")
    else:
        remaining = total_members - settled_members
        unpaid_amount = edited_df[edited_df["Paid or Not"] == False]["Net Payable"].sum()
        
        st.warning(f"⏳ Waiting for {remaining} member(s) to settle. Total collection remaining: {unpaid_amount:.2f} ৳")




def page_market():
    st.title("🛒 Market Management")
    members = get_members()
    if not members: return
    
    with st.form("market_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        d, p_by = col1.date_input("Date"), col2.selectbox("Paid By", members)
        amt = st.number_input("Amount (৳)", min_value=0.0)
        desc = st.text_input("Details (Optional)")
        if st.form_submit_button("Save Market Entry"):
            if amt > 0:
                with db_conn() as conn:
                    conn.execute("INSERT INTO expenses (date, category, amount, description, paid_by, created_at) VALUES (?,?,?,?,?,?)",
                                (str(d), "Market", amt, desc if desc else "Market", p_by, datetime.now().strftime("%Y-%m-%d %I:%M %p")))
                    conn.commit()
                st.success("🛒 Saved!"); st.rerun()

    st.divider()
    st.subheader("📋 Market History")
    m_str = datetime.now().strftime('%Y-%m')
    with db_conn() as conn:
        df = pd.read_sql("SELECT date as Date, description as Items, amount as Amount, paid_by as Buyer, created_at as 'Entry Time' FROM expenses WHERE category='Market' AND date LIKE ? ORDER BY date DESC", conn, params=(f"{m_str}%",))
    st.dataframe(df, use_container_width=True, hide_index=True)

def page_utility():
    st.title("⚡ Utility Tracking")
    members = get_members()
    m_str = datetime.now().strftime('%Y-%m')
    with db_conn() as conn:
        total_util = pd.read_sql("SELECT SUM(amount) FROM expenses WHERE date LIKE ? AND category='Utility'", conn, params=(f"{m_str}%",)).iloc[0,0] or 0.0
    avg_u = total_util / len(members) if len(members) > 0 else 0.0
    st.markdown(f"## Current Avg Utility: {avg_u:.2f} ৳")
    st.divider()
    c1, c2 = st.columns([1, 2])
    with c1:
        with st.form("u_form", clear_on_submit=True):
            d, desc, a = st.date_input("Date"), st.text_input("Bill Name"), st.number_input("Amount", min_value=0.0)
            p = st.selectbox("Paid By", members)
            if st.form_submit_button("Save Utility"):
                with db_conn() as conn:
                    conn.execute("INSERT INTO expenses (date, category, amount, description, paid_by, created_at) VALUES (?,?,?,?,?,?)",
                                (str(d), "Utility", a, desc, p, datetime.now().strftime("%Y-%m-%d %H:%M")))
                    conn.commit()
                st.success("💡 Saved!"); st.rerun()
    with c2:
        with db_conn() as conn: df = pd.read_sql("SELECT date, description, amount, created_at FROM expenses WHERE category='Utility' ORDER BY id DESC LIMIT 10", conn)
        st.dataframe(df, use_container_width=True)

def page_rent_utility():
    st.title("🏠 Rent & Utility")
    members = get_members()
    if not members: return
    m_str = datetime.now().strftime('%Y-%m')
    with db_conn() as conn: total_util = pd.read_sql("SELECT SUM(amount) FROM expenses WHERE date LIKE ? AND category='Utility'", conn, params=(f"{m_str}%",)).iloc[0,0] or 0.0
    avg_u = total_util / len(members) if len(members) > 0 else 0.0
    st.info(f"Monthly Avg Utility: {avg_u:.2f} ৳")
    with st.form("rent_form"):
        col1, col2 = st.columns(2)
        d, collector = col1.date_input("Date"), col2.selectbox("Collector", members)
        rent_vals = {m: st.number_input(f"Rent for {m}", min_value=0.0, key=f"r_{m}") for m in members}
        if st.form_submit_button("Save Rent"):
            with db_conn() as conn:
                for m, amt in rent_vals.items():
                    if amt > 0: conn.execute("INSERT INTO expenses (date, category, amount, description, paid_by, created_at) VALUES (?,?,?,?,?,?)", (str(d), "Rent", amt, f"Rent for {m}", collector, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
            st.success("🏠 Saved!")

def page_bua():
    st.title("🧹 Bua Bill")
    members = get_members()
    with st.form("bua_form"):
        col1, col2 = st.columns(2)
        d, p = col1.date_input("Date"), col2.selectbox("Payer", members)
        amt = st.number_input("Charge per Member", min_value=0.0)
        status = {m: st.toggle(m, value=True) for m in members}
        if st.form_submit_button("Save Bua"):
            sel = [m for m, v in status.items() if v]
            with db_conn() as conn:
                for m in sel: conn.execute("INSERT INTO expenses (date, category, amount, description, paid_by, created_at) VALUES (?,?,?,?,?,?)", (str(d), "Bua", amt, f"Bua for {m}", p, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
            st.success("✅ Saved!")

def page_meals():
    st.title("🍲 Daily Meal Counter")
    members = get_members()
    if not members: return
    with st.container():
        d = st.date_input("Meal Date", datetime.now())
        m_cols = st.columns(4 if len(members) >= 4 else len(members))
        m_data = {m: m_cols[i % 4].number_input(f"🍽️ {m}", 0.0, 10.0, 0.0, 0.5, key=f"meal_{m}") for i, m in enumerate(members)}
        if st.button("🚀 Save All Meals", type="primary"):
            with db_conn() as conn:
                for n, c in m_data.items():
                    if c > 0: conn.execute("INSERT INTO meals (date, member_name, meal_count, host_member) VALUES (?,?,?,?)", (str(d), n, c, n))
                conn.commit()
            st.success("🍱 Saved!"); st.rerun()

    st.divider()
    m_str = datetime.now().strftime('%Y-%m')
    with db_conn() as conn:
        df = pd.read_sql("SELECT date as Date, member_name as Member, meal_count as Count FROM meals WHERE date LIKE ? ORDER BY date DESC", conn, params=(f"{m_str}%",))
    if not df.empty:
        pivot = df.pivot_table(index='Date', columns='Member', values='Count', aggfunc='sum').fillna(0)
        pivot['Total Day'] = pivot.sum(axis=1)
        st.dataframe(pivot, use_container_width=True)

def page_deposits():
    st.title("💵 Member Deposits")
    members = get_members()
    if not members: return
    col1, col2 = st.columns([1, 1.2])
    with col1:
        with st.form("dep_form", clear_on_submit=True):
            d, m_target = st.date_input("Date"), st.selectbox("Member", members)
            amt, note = st.number_input("Amount", min_value=0.0), st.text_input("Note")
            if st.form_submit_button("💰 Save Deposit"):
                if amt > 0:
                    with db_conn() as conn: conn.execute("INSERT INTO deposits (date, member_name, amount, note) VALUES (?,?,?,?)", (str(d), m_target, amt, note)); conn.commit()
                    st.success("✅ Saved!"); st.rerun()
    with col2:
        m_str = datetime.now().strftime('%Y-%m')
        with db_conn() as conn: df_totals = pd.read_sql("SELECT m.name as Member, SUM(d.amount) as Total FROM members m LEFT JOIN deposits d ON m.name = d.member_name AND d.date LIKE ? GROUP BY m.name", conn, params=(f"{m_str}%",))
        df_totals['Total'] = df_totals['Total'].fillna(0).apply(lambda x: f"{x:.2f} ৳")
        st.dataframe(df_totals, use_container_width=True, hide_index=True)

def page_admin():
    st.title("🛠️ Admin Controls")
    cat = st.selectbox("Category", ["Market", "Utility", "Rent", "Bua", "Meals", "Deposits"])
    with db_conn() as conn:
        if cat in ["Market", "Utility", "Rent", "Bua"]: df = pd.read_sql(f"SELECT * FROM expenses WHERE category='{cat}'", conn)
        elif cat == "Meals": df = pd.read_sql("SELECT * FROM meals", conn)
        else: df = pd.read_sql("SELECT * FROM deposits", conn)
    if not df.empty:
        edf = st.data_editor(df, num_rows="dynamic")
        if st.button(f"Save {cat} Changes"): save_admin_changes(cat.lower() if cat != "Meals" else "meals", edf)
    else: st.info("No records.")

def main():
    init_db()
    with st.sidebar:
        st.title("🏠 Manager Pro")
        p = st.radio("Navigation", ["Summary", "Market", "Utility", "Rent & Utility", "Bua", "Meals", "Deposits", "Admin"])
        st.divider()
        st.subheader("👥 Member Settings")
        
        # Wrapped in form so it clears upon clicking 'Add Member'
        with st.form("sidebar_member_form", clear_on_submit=True):
            n = st.text_input("Add Member Name")
            add_btn = st.form_submit_button("➕ Add Member")
            if add_btn:
                new_name = n.strip()
                if not new_name: st.error("⚠️ Enter a name.")
                else:
                    existing = get_members()
                    if new_name in existing: st.warning(f"🚫 '{new_name}' already exists!")
                    else:
                        with db_conn() as conn: conn.execute("INSERT INTO members (name) VALUES (?)", (new_name,)); conn.commit()
                        st.success(f"✅ Added {new_name}"); st.rerun()
        
        cur = get_members()
        if cur:
            with st.expander("🗑️ Delete Member"):
                del_name = st.selectbox("Select to Delete", cur)
                if st.button("❌ Remove Member") and st.checkbox(f"Confirm {del_name}"):
                    with db_conn() as conn: conn.execute("DELETE FROM members WHERE name=?", (del_name,)); conn.commit()
                    st.rerun()

    if p == "Summary": page_summary()
    elif p == "Market": page_market()
    elif p == "Utility": page_utility()
    elif p == "Rent & Utility": page_rent_utility()
    elif p == "Bua": page_bua()
    elif p == "Meals": page_meals()
    elif p == "Deposits": page_deposits()
    elif p == "Admin": page_admin()

if __name__ == "__main__":
    main()
