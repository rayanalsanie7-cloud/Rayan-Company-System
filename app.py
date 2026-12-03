import streamlit as st
import sqlite3
from contextlib import closing

st.set_page_config(
    page_title="نظام ريان لإدارة الشركات",
    page_icon="🏢",
    layout="wide"
)
import hmac

st.markdown("""
<style>
.stApp {
    background: #0B1220;
    color: #F1F5F9;
    direction: rtl;
}
[data-testid="stSidebar"] {
    background: #111E33;
    direction: rtl;
}
[data-testid="stMetric"] {
    background: #172B46;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #29466B;
}
.stButton button, .stFormSubmitButton button {
    background: #2563EB;
    color: white;
    border-radius: 10px;
    border: none;
}
h1, h2, h3 {
    text-align: right;
    color: #F1F5F9;
}
</style>
""", unsafe_allow_html=True)



if "role" not in st.session_state:
    st.session_state.role = None

if not st.session_state.role:
    st.title("نظام ريان لإدارة الشركات")
    st.subheader("تسجيل الدخول الآمن")

    with st.form("login_form"):
        username = st.text_input("اسم المستخدم")
        password = st.text_input("كلمة المرور", type="password")

        if st.form_submit_button("تسجيل الدخول"):
            if username == st.secrets["username"] and hmac.compare_digest(password.encode(), st.secrets["password"].encode()):
                st.session_state.role = "Admin"
                st.rerun()
            elif username == "hr" and st.secrets.get("hr_password") and hmac.compare_digest(password.encode(), st.secrets["hr_password"].encode()):
                st.session_state.role = "HR"
                st.rerun()
            else:
                st.error("اسم المستخدم أو كلمة المرور غير صحيحة")

    st.stop()


def log_action(db, action, details):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    db.execute(
        """INSERT INTO audit_log
        (role, action, details, created_at)
        VALUES (?, ?, ?, ?)""",
        (
            st.session_state.role,
            action,
            str(details),
            datetime.now(
                ZoneInfo("Asia/Riyadh")
            ).isoformat(timespec="seconds")
        )
    )

st.sidebar.success("Role: " + st.session_state.role)

if st.sidebar.button("تسجيل الخروج"):
    st.session_state.clear()
    st.rerun()


with closing(sqlite3.connect("company.db")) as conn:
    conn.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age INTEGER,
        department TEXT,
        salary REAL
    )
    """)
    conn.commit()

    employees = conn.execute(
        "SELECT * FROM employees"
    ).fetchall()

st.title("🏢 نظام ريان لإدارة الشركات")
st.caption("نظام متكامل لإدارة الشركات")

menu_labels = {
    "Dashboard": "لوحة التحكم",
    "Employees": "الموظفون",
    "Attendance": "الحضور والانصراف",
    "Payroll": "الرواتب",
    "Audit Log": "سجل العمليات"
}

menu = st.sidebar.radio(
    "القائمة الرئيسية",
    ["Dashboard", "Employees", "Attendance", "Payroll", "Audit Log"] if st.session_state.role == "Admin" else ["Employees", "Attendance"],
    format_func=lambda x: menu_labels[x]
)

if menu == "Audit Log":
    if st.session_state.role != "Admin":
        st.error("Access denied")
        st.stop()

    import pandas as pd
    st.header("Audit Log")
    with closing(sqlite3.connect("company.db")) as db:
        logs = pd.read_sql_query(
            "SELECT * FROM audit_log ORDER BY id DESC", db
        )
    st.dataframe(logs, use_container_width=True)
    st.stop()

if menu == "Dashboard":
    import pandas as pd

    st.header("لوحة التحكم الإدارية")

    total = sum(e[4] for e in employees)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("عدد الموظفين", len(employees))
    c2.metric("عدد الأقسام", len(set(e[3] for e in employees)))
    if st.session_state.role == "Admin":
        c3.metric("إجمالي الرواتب", f"{total:,.0f} ريال")
    if st.session_state.role == "Admin":
        c4.metric("متوسط الرواتب", f"{total / max(len(employees), 1):,.0f} ريال")

    st.divider()

    if employees:
        df = pd.DataFrame(employees, columns=[
            "ID", "Name", "Age", "Department", "Salary"
        ])

        st.subheader("توزيع الموظفين حسب القسم")
        st.bar_chart(df.groupby("Department").size())

        if st.session_state.role == "Admin":
            st.subheader("Salaries by Department")
        if st.session_state.role == "Admin":
            st.bar_chart(df.groupby("Department")["Salary"].sum())

    else:
        st.info("No employees found")









elif menu == "Employees":
    st.header("إدارة الموظفين")

    with st.form("add_employee"):
        name = st.text_input("اسم الموظف")
        age = st.number_input("العمر", 18, 100)
        department = st.selectbox(
            "Department",
            ["IT", "HR", "Finance", "Management", "Sales"]
        )
        salary = st.number_input("الراتب بالريال", min_value=0.0) if st.session_state.role == "Admin" else 0.0

        submitted = st.form_submit_button("إضافة موظف")

    if submitted:
        if name.strip():
            with closing(sqlite3.connect("company.db")) as conn:
                conn.execute(
                    "INSERT INTO employees (name, age, department, salary) VALUES (?, ?, ?, ?)",
                    (name.strip(), age, department, salary)
                )
                log_action(conn, "Add Employee", f"Name: {name.strip()}")
                conn.commit()
            st.rerun()
        else:
            st.error("يرجى إدخال اسم الموظف")

    st.subheader("سجلات الموظفين")

    st.dataframe([
        {
            "ID": e[0],
            "Name": e[1],
            "Age": e[2],
            "Department": e[3],
            **({"Salary": e[4]} if st.session_state.role == "Admin" else {})
        }
        for e in employees
    ])
    st.divider()
    if st.session_state.role == "Admin":
        st.subheader("Delete Employee")

        delete_id = st.number_input(
            "Employee ID",
            min_value=1,
            step=1
        )

        confirm = st.checkbox("Confirm deletion")

        if st.button("Delete Employee"):
            if confirm:
                import sqlite3
                with sqlite3.connect("company.db") as db:
                    result = db.execute(
                        "DELETE FROM employees WHERE id = ?",
                        (int(delete_id),)
                    )
                if result.rowcount:
                    log_action(db, "Delete Employee", f"Employee ID: {delete_id}")
                    db.commit()
                    st.success("تم حذف الموظف بنجاح")
                    st.rerun()
                else:
                    st.error("الموظف غير موجود")
            else:
                st.warning("يرجى تأكيد الحذف")
        st.divider()
    st.subheader("Edit Employee")

    if employees:
        selected_id = st.selectbox(
            "Select Employee ID",
            [e[0] for e in employees]
        )

        emp = next(e for e in employees if e[0] == selected_id)

        with st.form("edit_employee"):
            new_name = st.text_input("New Name", emp[1])
            new_age = st.number_input("New Age", 18, 100, int(emp[2]))
            new_department = st.text_input("New Department", emp[3])
            new_salary = st.number_input("New Salary", min_value=0.0, value=float(emp[4])) if st.session_state.role == "Admin" else float(emp[4])

            if st.form_submit_button("Update Employee"):
                with closing(sqlite3.connect("company.db")) as db:
                    if st.session_state.role == "Admin":
                        db.execute(
                            "UPDATE employees SET name=?, age=?, department=?, salary=? WHERE id=?",
                            (new_name, new_age, new_department, new_salary, selected_id)
                        )
                    elif st.session_state.role == "HR":
                        db.execute(
                            "UPDATE employees SET name=?, age=?, department=? WHERE id=?",
                            (new_name, new_age, new_department, selected_id)
                        )
                    log_action(db, "Update Employee", f"Employee ID: {selected_id}")
                    db.commit()

                st.rerun()
    else:
        st.info("No employees found")
elif menu == "Attendance":
    from datetime import datetime
    from zoneinfo import ZoneInfo

    st.header("Attendance Management")

    with closing(sqlite3.connect("company.db")) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER,
                name TEXT,
                status TEXT,
                date TEXT,
                time TEXT
            )
        """)
        db.commit()

        if employees:
            employee = st.selectbox(
                "اختر الموظف",
                employees,
                format_func=lambda e: f"{e[0]} - {e[1]}"
            )

            col1, col2 = st.columns(2)

            check_in = col1.button("Check In")
            check_out = col2.button("Check Out")

            if check_in or check_out:
                now = datetime.now(ZoneInfo("Asia/Riyadh"))
                status = "Check In" if check_in else "Check Out"

                db.execute(
                    "INSERT INTO attendance (employee_id, name, status, date, time) VALUES (?, ?, ?, ?, ?)",
                    (employee[0], employee[1], status,
                     now.strftime("%Y-%m-%d"),
                     now.strftime("%H:%M:%S"))
                )
                db.commit()
                st.success("Attendance recorded!")

        else:
            st.warning("أضف الموظفين أولاً")

        st.divider()
        st.subheader("Attendance Records")

        records = db.execute(
            "SELECT * FROM attendance ORDER BY id DESC"
        ).fetchall()

        st.dataframe([
            {
                "Employee ID": r[1],
                "Name": r[2],
                "Status": r[3],
                "Date": r[4],
                "Time": r[5]
            }
            for r in records
        ])
    
    

elif menu == "Payroll":
    st.header("إدارة الرواتب")

    st.metric(
        "إجمالي الرواتب الأساسية",
        f"{sum(e[4] for e in employees):,.2f} ريال"
    )

    st.divider()

    if employees:
        employee = st.selectbox(
            "اختر الموظف",
            employees,
            format_func=lambda e: f"{e[0]} - {e[1]}"
        )

        basic = float(employee[4])

        st.metric("الراتب الأساسي", f"{basic:,.2f} ريال")

        housing = st.number_input(
            "بدل السكن", min_value=0.0
        )

        transport = st.number_input(
            "بدل النقل", min_value=0.0
        )

        bonus = st.number_input(
            "المكافآت", min_value=0.0
        )

        deductions = st.number_input(
            "الخصومات", min_value=0.0
        )

        net = basic + housing + transport + bonus - deductions

        st.divider()

        st.metric("صافي الراتب", f"{net:,.2f} ريال")

        if st.button("حساب الراتب"):
            if net < 0:
                st.error("الخصومات تتجاوز الراتب")
            else:
                st.success(f"صافي الراتب: {net:,.2f} ريال")

    else:
        st.warning("أضف الموظفين أولاً")


