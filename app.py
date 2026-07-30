from flask import Flask, render_template, request, redirect, session, send_file
from reportlab.pdfgen import canvas
from PIL import Image
from werkzeug.utils import secure_filename
from datetime import date

import os
import tempfile
import requests
import cloudinary
import cloudinary.uploader

from database.db import get_db_connection

cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True
)

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "local-development-key")

def calculate_age(birth_date):
    if not birth_date:
        return None

    year, month, day = map(int, birth_date.split("-"))
    today = date.today()

    return today.year - year - (
        (today.month, today.day) < (month, day)
    )


@app.route("/")
def home():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    patients_count = conn.execute(
        "SELECT COUNT(*) FROM patients"
    ).fetchone()[0]

    male_count = conn.execute(
        "SELECT COUNT(*) FROM patients WHERE gender = 'Male'"
    ).fetchone()[0]

    female_count = conn.execute(
        "SELECT COUNT(*) FROM patients WHERE gender = 'Female'"
    ).fetchone()[0]

    recent_patients = conn.execute("""
    SELECT TOP 5 full_name, age, gender, phone
    FROM patients
    ORDER BY id DESC
""").fetchall()

    conn.close()

    current_date = date.today().strftime("%d/%m/%Y")

    return render_template(
        "dashboard.html",
        patients_count=patients_count,
        male_count=male_count,
        female_count=female_count,
        recent_patients=recent_patients,
        current_date=current_date
    )


@app.route("/switch_role/<role>")
def switch_role(role):
    if role not in ["admin", "doctor", "pharmacist"]:
        return "Invalid role"

    users = {
        "admin": {
            "id": 1,
            "full_name": "System Admin",
            "role": "admin"
        },
        "doctor": {
            "id": 2,
            "full_name": "Doctor User",
            "role": "doctor"
        },
        "pharmacist": {
            "id": 3,
            "full_name": "Pharmacist User",
            "role": "pharmacist"
        }
    }
    session["user_id"] = users[role]["id"]
    session["full_name"] = users[role]["full_name"]
    session["role"] = users[role]["role"]

    return redirect("/")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ? AND password = ?",
            (email, password)
        ).fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            return redirect("/")

        return "Invalid email or password"

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/users")
def users_page():
    if session.get("role") != "admin":
        return "Access denied"

    conn = get_db_connection()
    users = conn.execute("SELECT * FROM users").fetchall()
    conn.close()

    return render_template("users.html", users=users)


@app.route("/add_user", methods=["GET", "POST"])
def add_user():
    if session.get("role") != "admin":
        return "Access denied"

    if request.method == "POST":
        conn = get_db_connection()
        conn.execute("""
            INSERT INTO users (full_name, email, password, role)
            VALUES (?, ?, ?, ?)
        """, (
            request.form["full_name"],
            request.form["email"],
            request.form["password"],
            request.form["role"]
        ))
        conn.commit()
        conn.close()

        return redirect("/users")

    return render_template("add_user.html")


@app.route("/edit_user/<int:id>", methods=["GET", "POST"])
def edit_user(id):
    if session.get("role") != "admin":
        return "Access denied"

    conn = get_db_connection()

    if request.method == "POST":
        conn.execute("""
            UPDATE users
            SET full_name = ?, email = ?, password = ?, role = ?
            WHERE id = ?
        """, (
            request.form["full_name"],
            request.form["email"],
            request.form["password"],
            request.form["role"],
            id
        ))

        conn.commit()
        conn.close()

        return redirect("/users")

    user = conn.execute("SELECT * FROM users WHERE id = ?", (id,)).fetchone()
    conn.close()

    return render_template("edit_user.html", user=user)


@app.route("/delete_user/<int:id>")
def delete_user(id):
    if session.get("role") != "admin":
        return "Access denied"

    conn = get_db_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return redirect("/users")


@app.route("/add_patient")
def add_patient_page():
    if session.get("role") not in ["admin", "doctor"]:
        return "Access denied"

    return render_template("add_patient.html")


@app.route("/add_patient", methods=["POST"])
def save_patient():
    if session.get("role") != "admin":
        return "Access denied"

    birth_date = request.form["birth_date"]
    age = calculate_age(birth_date)

    photo_file = request.files.get("photo")
    photo_path = ""

    if photo_file and photo_file.filename:
        os.makedirs("static/uploads/patients", exist_ok=True)
        filename = secure_filename(photo_file.filename)
        photo_path = f"uploads/patients/{filename}"
        photo_file.save(os.path.join("static", photo_path))

    conn = get_db_connection()
    conn.execute("""
        INSERT INTO patients
        (id_number, full_name, email, phone, birth_date, age, gender, pregnant, nursing, photo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        request.form["id_number"],
        request.form["full_name"],
        request.form["email"],
        request.form["phone"],
        birth_date,
        age,
        request.form["gender"],
        request.form.get("pregnant", "No"),
        request.form.get("nursing", "No"),
        photo_path
    ))

    conn.commit()
    conn.close()

    return redirect("/patients")


@app.route("/patients")
def patients_page():
    if session.get("role") not in ["admin", "doctor"]:
        return "Access denied"

    search = request.args.get("search", "")
    conn = get_db_connection()

    if search:
        patients = conn.execute("""
            SELECT * FROM patients
            WHERE full_name LIKE ?
            OR id_number LIKE ?
            ORDER BY id DESC
        """, ("%" + search + "%", "%" + search + "%")).fetchall()
    else:
        patients = conn.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()

    conn.close()

    return render_template("patients.html", patients=patients)


@app.route("/delete_patient/<int:id>")
def delete_patient(id):
    if session.get("role") != "admin":
        return "Access denied"

    conn = get_db_connection()
    conn.execute("DELETE FROM patients WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return redirect("/patients")


@app.route("/edit_patient/<int:id>", methods=["GET", "POST"])
def edit_patient(id):
    if session.get("role") != "admin":
        return "Access denied"

    conn = get_db_connection()

    if request.method == "POST":
        birth_date = request.form["birth_date"]
        age = calculate_age(birth_date)

        current_patient = conn.execute(
            "SELECT * FROM patients WHERE id = ?",
            (id,)
        ).fetchone()

        photo_path = current_patient["photo"]
        photo_file = request.files.get("photo")

        if photo_file and photo_file.filename:
            os.makedirs("static/uploads/patients", exist_ok=True)
            filename = secure_filename(photo_file.filename)
            photo_path = f"uploads/patients/{filename}"
            photo_file.save(os.path.join("static", photo_path))

        conn.execute("""
            UPDATE patients
            SET id_number = ?, full_name = ?, email = ?, phone = ?,
                birth_date = ?, age = ?, gender = ?, pregnant = ?, nursing = ?, photo = ?
            WHERE id = ?
        """, (
            request.form["id_number"],
            request.form["full_name"],
            request.form["email"],
            request.form["phone"],
            birth_date,
            age,
            request.form["gender"],
            request.form.get("pregnant", "No"),
            request.form.get("nursing", "No"),
            photo_path,
            id
        ))

        conn.commit()
        conn.close()
        return redirect("/patients")

    patient = conn.execute("SELECT * FROM patients WHERE id = ?", (id,)).fetchone()
    conn.close()

    return render_template("edit_patient.html", patient=patient)

@app.route("/consult_diagnosis", methods=["POST"])
def consult_diagnosis():
    if session.get("role") not in ["admin", "doctor"]:
        return {"error": "Access denied"}, 403

    diagnosis = request.form.get("diagnosis", "").strip()

    if not diagnosis:
        return {"error": "Please enter a diagnosis."}, 400

    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        return {"error": "TAVILY_API_KEY is not configured."}, 500

    try:
        response = requests.post(
            "https://api.tavily.com/search",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "query": f"Reliable medical information about {diagnosis}: symptoms, treatments and clinical guidelines",
                "search_depth": "basic",
                "include_answer": True,
                "max_results": 3
            },
            timeout=20
        )

        response.raise_for_status()
        data = response.json()
        answer = data.get("answer", "").strip()

        return {"answer": answer or "No reliable information was found."}

    except requests.RequestException as error:
        return {"error": f"Medical search service unavailable: {error}"}, 502


@app.route("/medical_visits", methods=["GET", "POST"])
def medical_visits():
    if session.get("role") not in ["admin", "doctor"]:
        return "Access denied"

    conn = get_db_connection()

    if request.method == "POST":
        patient_id = request.form["patient_id"]
        diagnosis = request.form["diagnosis"]
        medicine_name = request.form["medicine_name"]
        dosage = request.form["dosage"]
        instructions = request.form["instructions"]

        conn.execute("""
            INSERT INTO visits (patient_id, visit_date, doctor_name, diagnosis)
            VALUES (?, ?, ?, ?)
        """, (
            patient_id,
            date.today().strftime("%Y-%m-%d"),
            session.get("full_name"),
            diagnosis
        ))

        conn.execute("""
            INSERT INTO prescriptions
            (patient_id, medicine_name, dosage, instructions, status)
            VALUES (?, ?, ?, ?, 'Open')
        """, (
            patient_id,
            medicine_name,
            dosage,
            instructions
        ))

        conn.commit()
        conn.close()
        return redirect("/medical_visits")

    patients = conn.execute("SELECT * FROM patients ORDER BY full_name").fetchall()

    visits = conn.execute("""
        SELECT visits.*, patients.full_name
        FROM visits
        JOIN patients ON visits.patient_id = patients.id
        ORDER BY visits.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "medical_visits.html",
        visits=visits,
        patients=patients
    )

# TODO: Save PDF to cloud storage instead of local folder
@app.route("/prescriptions")
def prescriptions():
    if session.get("role") not in ["admin", "doctor", "pharmacist"]:
        return "Access denied"

    conn = get_db_connection()
    prescriptions = conn.execute("""
        SELECT prescriptions.*, patients.full_name
        FROM prescriptions
        JOIN patients ON prescriptions.patient_id = patients.id
        ORDER BY prescriptions.id DESC
    """).fetchall()
    conn.close()

    return render_template("prescriptions.html", prescriptions=prescriptions)


@app.route("/prescription_pdf/<int:id>")
def prescription_pdf(id):
    conn = get_db_connection()

    prescription = conn.execute("""
        SELECT prescriptions.*, patients.full_name, patients.id_number
        FROM prescriptions
        JOIN patients ON prescriptions.patient_id = patients.id
        WHERE prescriptions.id = ?
    """, (id,)).fetchone()

    conn.close()

    if not prescription:
        return "Prescription not found", 404

    temp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    file_path = temp_file.name
    temp_file.close()

    try:
        c = canvas.Canvas(file_path)
        c.drawString(100, 800, "Medical Prescription")
        c.drawString(100, 760, f"Patient: {prescription.full_name}")
        c.drawString(100, 740, f"ID Number: {prescription.id_number}")
        c.drawString(100, 700, f"Medicine: {prescription.medicine_name}")
        c.drawString(100, 680, f"Dosage: {prescription.dosage}")
        c.drawString(100, 660, f"Instructions: {prescription.instructions}")
        c.save()

        upload_result = cloudinary.uploader.upload(
            file_path,
            resource_type="raw",
            public_id=f"prescriptions/prescription_{id}.pdf",
            overwrite=True,
            invalidate=True
        )

        return redirect(upload_result["secure_url"])

    finally:
        if os.path.exists(file_path):
            os.remove(file_path)


@app.route("/pharmacy", methods=["GET", "POST"])
def pharmacy():
    if session.get("role") != "pharmacist":
        return "Access denied"

    prescriptions = []
    patient = None

    if request.method == "POST":
        id_number = request.form["id_number"]

        conn = get_db_connection()

        patient = conn.execute(
            "SELECT * FROM patients WHERE id_number = ?",
            (id_number,)
        ).fetchone()

        if patient:
            prescriptions = conn.execute("""
                SELECT prescriptions.*, patients.full_name, patients.id_number
                FROM prescriptions
                JOIN patients ON prescriptions.patient_id = patients.id
                WHERE patients.id_number = ?
                ORDER BY prescriptions.id DESC
            """, (id_number,)).fetchall()

        conn.close()

    return render_template(
        "pharmacy.html",
        prescriptions=prescriptions,
        patient=patient
    )


@app.route("/drug_search", methods=["POST"])
def drug_search():
    if session.get("role") != "pharmacist":
        return "Access denied"

    medicine = request.form.get("medicine", "").strip()

    if not medicine:
        return render_template(
            "pharmacy.html",
            prescriptions=[],
            patient=None,
            side_effects="Please enter a medicine name."
        )

    side_effects = "No cloud result found for this medicine."

    searches = [
        f'openfda.generic_name:"{medicine}"',
        f'openfda.brand_name:"{medicine}"',
        medicine
    ]

    try:
        for search_query in searches:
            response = requests.get(
                "https://api.fda.gov/drug/label.json",
                params={
                    "search": search_query,
                    "limit": 1
                },
                timeout=10
            )

            if response.status_code != 200:
                continue

            data = response.json()

            if not data.get("results"):
                continue

            result = data["results"][0]

            effects = (
                result.get("adverse_reactions")
                or result.get("warnings")
                or result.get("warnings_and_cautions")
            )

            if effects:
                side_effects = effects[0]
                break

    except requests.RequestException:
        side_effects = "Cloud service is currently unavailable."

    return render_template(
        "pharmacy.html",
        prescriptions=[],
        patient=None,
        side_effects=side_effects
    )


@app.route("/dispense/<int:id>")
def dispense_prescription(id):
    if session.get("role") != "pharmacist":
        return "Access denied"

    conn = get_db_connection()
    conn.execute(
        "UPDATE prescriptions SET status = 'Dispensed' WHERE id = ?",
        (id,)
    )
    conn.commit()
    conn.close()

    return redirect("/pharmacy")


@app.route("/ocr", methods=["GET", "POST"])
def ocr():
    if session.get("role") != "pharmacist":
        return "Access denied"

    extracted_text = None

    if request.method == "POST":
        image_file = request.files.get("image")

        if not image_file or not image_file.filename:
            extracted_text = "Please select an image."
        else:
            try:
                api_key = os.getenv("OCR_SPACE_API_KEY", "helloworld")

                response = requests.post(
                    "https://api.ocr.space/parse/image",
                    headers={"apikey": api_key},
                    files={
                        "file": (
                            secure_filename(image_file.filename),
                            image_file.stream,
                            image_file.mimetype
                        )
                    },
                    data={
                        "language": "eng",
                        "isOverlayRequired": "false",
                        "OCREngine": "2",
                        "scale": "true",
                        "detectOrientation": "true"
                    },
                    timeout=30
                )

                response.raise_for_status()
                data = response.json()

                if data.get("IsErroredOnProcessing"):
                    error_message = data.get(
                        "ErrorMessage",
                        "OCR service returned an error."
                    )

                    if isinstance(error_message, list):
                        error_message = " ".join(error_message)

                    extracted_text = f"OCR error: {error_message}"

                elif data.get("ParsedResults"):
                    extracted_text = data["ParsedResults"][0].get(
                        "ParsedText",
                        ""
                    ).strip()

                    if not extracted_text:
                        extracted_text = "No text was detected in the image."

                else:
                    extracted_text = "No text was detected in the image."

            except requests.RequestException as error:
                extracted_text = f"OCR cloud service error: {error}"

            except Exception as error:
                extracted_text = f"OCR error: {error}"

    return render_template(
        "ocr.html",
        extracted_text=extracted_text
    )

@app.route("/clinical_trials", methods=["GET"])
def clinical_trials():
    if session.get("role") != "doctor":
        return "Access denied", 403

    diagnosis = request.args.get("diagnosis", "").strip()
    trials = []
    error = None

    if diagnosis:
        try:
            response = requests.get(
                "https://clinicaltrials.gov/api/v2/studies",
                params={
                    "query.cond": diagnosis,
                    "pageSize": 10,
                    "format": "json"
                },
                timeout=15
            )
            response.raise_for_status()

            for study in response.json().get("studies", []):
                protocol = study.get("protocolSection", {})
                identification = protocol.get("identificationModule", {})
                status = protocol.get("statusModule", {})

                trials.append({
                    "nct_id": identification.get("nctId", "N/A"),
                    "title": identification.get("briefTitle", "No title"),
                    "status": status.get("overallStatus", "Unknown")
                })

        except requests.RequestException:
            error = "Could not retrieve clinical trials."

    return render_template(
        "clinical_trials.html",
        diagnosis=diagnosis,
        trials=trials,
        error=error
    )

if __name__ == "__main__":
    app.run(debug=True)