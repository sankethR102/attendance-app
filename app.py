from flask import Flask,render_template,request,redirect,session
from werkzeug.security import generate_password_hash,check_password_hash
from db import get_db

app=Flask(__name__)
app.secret_key="secret"

# ---------------- SIGNUP ----------------

@app.route("/signup",methods=["GET","POST"])
def signup():
    if request.method=="POST":
        name=request.form["name"]
        email=request.form["email"]
        password=generate_password_hash(request.form["password"])
        role=request.form["role"]

        db=get_db()
        cur=db.cursor()

        cur.execute("""
        INSERT INTO users(name,email,password,role)
        VALUES(%s,%s,%s,%s)
        """,(name,email,password,role))

        db.commit()
        return redirect("/")

    return render_template("signup.html")

# ---------------- LOGIN ----------------

@app.route("/",methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form["email"]
        password=request.form["password"]

        db=get_db()
        cur=db.cursor()

        cur.execute("SELECT id,role,password FROM users WHERE email=%s",(email,))
        user=cur.fetchone()

        if user and check_password_hash(user[2],password):
            session["user_id"]=user[0]
            session["role"]=user[1]

            if user[1]=="teacher":
                return redirect("/teacher")
            else:
                return redirect("/student")

    return render_template("login.html")

# ---------------- TEACHER DASHBOARD ----------------

@app.route("/teacher")
def teacher():
    db = get_db()
    cur = db.cursor()

    # Teacher name
    cur.execute("SELECT name FROM users WHERE id=%s",(session["user_id"],))
    teacher_name = cur.fetchone()[0]

    # Subjects
    cur.execute("SELECT id,name FROM subjects WHERE teacher_id=%s",(session["user_id"],))
    subjects = cur.fetchall()

    return render_template("teacher_dashboard.html",
                           subjects=subjects,
                           teacher_name=teacher_name)


# ---------------- ADD SUBJECT ----------------

@app.route("/add_subject",methods=["POST"])
def add_subject():
    name=request.form["name"]

    db=get_db()
    cur=db.cursor()

    cur.execute("""
    INSERT INTO subjects(name,teacher_id)
    VALUES(%s,%s)
    """,(name,session["user_id"]))

    db.commit()
    return redirect("/teacher")

# ---------------- TAKE ATTENDANCE ----------------

@app.route("/attendance/<int:subject_id>",methods=["GET","POST"])
def attendance(subject_id):
    db=get_db()
    cur=db.cursor()

    if request.method=="POST":
        cur.execute("INSERT INTO attendance_sessions(subject_id) VALUES(%s) RETURNING id",(subject_id,))
        session_id=cur.fetchone()[0]

        students=request.form.getlist("student")

        for s in students:
            cur.execute("""
            INSERT INTO attendance_records(session_id,student_id,present)
            VALUES(%s,%s,true)
            """,(session_id,s))

        db.commit()
        return redirect("/teacher")

    cur.execute("SELECT id,name FROM users WHERE role='student'")
    students=cur.fetchall()

    return render_template("take_attendance.html",students=students)

# ---------------- STUDENT DASHBOARD ----------------

@app.route("/student")
def student():
    db = get_db()
    cur = db.cursor()

    # Student name
    cur.execute("SELECT name FROM users WHERE id=%s",(session["user_id"],))
    student_name = cur.fetchone()[0]

    # Attendance with percentage
    cur.execute("""
    SELECT subjects.name,

    COUNT(attendance_records.id) FILTER (WHERE attendance_records.present=true) AS attended,

    COUNT(attendance_sessions.id) AS total,

    ROUND(
        (COUNT(attendance_records.id) FILTER (WHERE attendance_records.present=true) * 100.0)
        / NULLIF(COUNT(attendance_sessions.id),0),
    2)

    FROM subjects
    JOIN attendance_sessions ON subjects.id=attendance_sessions.subject_id
    LEFT JOIN attendance_records
    ON attendance_sessions.id=attendance_records.session_id
    AND attendance_records.student_id=%s

    GROUP BY subjects.name
    """,(session["user_id"],))

    data = cur.fetchall()

    return render_template("student_dashboard.html",
                           data=data,
                           student_name=student_name)



# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__=="__main__":
    app.run(debug=True)
