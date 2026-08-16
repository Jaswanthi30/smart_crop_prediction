from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify
)

import sqlite3
import os
import pickle
import pandas as pd

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# ============================================================
# FLASK APP
# ============================================================

app = Flask(__name__)

app.secret_key = "smart_crop_secret_key_2026"


# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

DATABASE = os.path.join(
    BASE_DIR,
    "smart_crop.db"
)

MODEL_FILE = os.path.join(
    BASE_DIR,
    "crop_yield_model.pkl"
)


# ============================================================
# DATABASE
# ============================================================

def get_db():

    conn = sqlite3.connect(
        DATABASE
    )

    conn.row_factory = sqlite3.Row

    return conn


def init_db():

    conn = get_db()

    cursor = conn.cursor()

    # --------------------------------------------------------
    # USERS TABLE
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            email TEXT UNIQUE NOT NULL,

            password TEXT NOT NULL,

            role TEXT DEFAULT 'farmer',

            created_at
            TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    # --------------------------------------------------------
    # PREDICTIONS TABLE
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER,

            crop TEXT,

            region TEXT,

            soil_type TEXT,

            soil_ph REAL,

            rainfall REAL,

            temperature REAL,

            humidity REAL,

            fertilizer REAL,

            irrigation TEXT,

            pesticides REAL,

            planting_density REAL,

            previous_crop TEXT,

            predicted_yield REAL,

            created_at
            TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
            REFERENCES users(id)

        )
    """)

    conn.commit()

    conn.close()

    print("Database initialized.")


# ============================================================
# LOAD RANDOM FOREST MODEL
# ============================================================

def load_model():

    if not os.path.exists(MODEL_FILE):

        print(
            "WARNING: crop_yield_model.pkl not found."
        )

        return None

    try:

        with open(
            MODEL_FILE,
            "rb"
        ) as file:

            model = pickle.load(file)

        print(
            "Random Forest model loaded."
        )

        return model

    except Exception as error:

        print(
            "Model loading error:",
            error
        )

        return None


# ============================================================
# HOME
# ============================================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# ============================================================
# REGISTER
# ============================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        if not name:

            flash(
                "Please enter your name."
            )

            return redirect(
                url_for("register")
            )

        if not email:

            flash(
                "Please enter your email."
            )

            return redirect(
                url_for("register")
            )

        if not password:

            flash(
                "Please enter a password."
            )

            return redirect(
                url_for("register")
            )

        hashed_password = (
            generate_password_hash(
                password
            )
        )

        conn = get_db()

        try:

            conn.execute(
                """
                INSERT INTO users
                (name, email, password)
                VALUES (?, ?, ?)
                """,

                (
                    name,
                    email,
                    hashed_password
                )
            )

            conn.commit()

            flash(
                "Registration successful! Please login."
            )

            return redirect(
                url_for("login")
            )

        except sqlite3.IntegrityError:

            flash(
                "Email already registered."
            )

            return redirect(
                url_for("register")
            )

        finally:

            conn.close()

    return render_template(
        "register.html"
    )


# ============================================================
# LOGIN
# ============================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        conn = get_db()

        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        conn.close()

        if user:

            if check_password_hash(
                user["password"],
                password
            ):

                # IMPORTANT:
                # This makes Dashboard,
                # Reports and Logout visible.

                session["user_id"] = (
                    user["id"]
                )

                session["name"] = (
                    user["name"]
                )

                session["email"] = (
                    user["email"]
                )

                session["role"] = (
                    user["role"]
                )

                flash(
                    "Welcome back, "
                    + user["name"]
                    + "!"
                )

                return redirect(
                    url_for("dashboard")
                )

        flash(
            "Invalid email or password."
        )

    return render_template(
        "login.html"
    )


# ============================================================
# LOGOUT
# ============================================================

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out successfully."
    )

    return redirect(
        url_for("home")
    )


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:

        flash(
            "Please login first."
        )

        return redirect(
            url_for("login")
        )

    conn = get_db()

    predictions = conn.execute(
        """
        SELECT *
        FROM predictions
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 10
        """,
        (session["user_id"],)
    ).fetchall()

    total_predictions = conn.execute(
        """
        SELECT COUNT(*) AS total
        FROM predictions
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()["total"]

    average_yield = conn.execute(
        """
        SELECT AVG(predicted_yield) AS average
        FROM predictions
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()["average"]

    conn.close()

    if average_yield is None:

        average_yield = 0

    return render_template(
        "dashboard.html",
        predictions=predictions,
        total_predictions=total_predictions,
        average_yield=average_yield
    )


# ============================================================
# RANDOM FOREST PREDICTION
# ============================================================

@app.route(
    "/predict",
    methods=["POST"]
)
def predict():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    try:

        crop = request.form.get(
            "crop",
            ""
        )

        region = request.form.get(
            "region",
            ""
        )

        soil_type = request.form.get(
            "soil_type",
            ""
        )

        soil_ph = float(
            request.form.get(
                "soil_ph",
                0
            )
        )

        rainfall = float(
            request.form.get(
                "rainfall",
                0
            )
        )

        temperature = float(
            request.form.get(
                "temperature",
                0
            )
        )

        humidity = float(
            request.form.get(
                "humidity",
                0
            )
        )

        fertilizer = float(
            request.form.get(
                "fertilizer",
                0
            )
        )

        irrigation = request.form.get(
            "irrigation",
            ""
        )

        pesticides = float(
            request.form.get(
                "pesticides",
                0
            )
        )

        planting_density = float(
            request.form.get(
                "planting_density",
                0
            )
        )

        previous_crop = request.form.get(
            "previous_crop",
            ""
        )

    except ValueError:

        flash(
            "Please enter valid numeric values."
        )

        return redirect(
            url_for("dashboard")
        )


    # --------------------------------------------------------
    # LOAD MODEL
    # --------------------------------------------------------

    model = load_model()

    if model is None:

        flash(
            "Random Forest model not found. "
            "Run train_model.py first."
        )

        return redirect(
            url_for("dashboard")
        )


    # --------------------------------------------------------
    # CREATE DATAFRAME
    # --------------------------------------------------------

    input_data = pd.DataFrame({

        "Crop": [crop],

        "Region": [region],

        "Soil_Type": [soil_type],

        "Soil_pH": [soil_ph],

        "Rainfall_mm": [rainfall],

        "Temperature_C": [temperature],

        "Humidity_pct": [humidity],

        "Fertilizer_Used_kg": [fertilizer],

        "Irrigation": [irrigation],

        "Pesticides_Used_kg": [pesticides],

        "Planting_Density": [planting_density],

        "Previous_Crop": [previous_crop]

    })


    # --------------------------------------------------------
    # PREDICTION
    # --------------------------------------------------------

    try:

        result = model.predict(
            input_data
        )

        predicted_yield = float(
            result[0]
        )

        if predicted_yield < 0:

            predicted_yield = 0

    except Exception as error:

        print(
            "Prediction error:",
            error
        )

        flash(
            "Prediction failed. "
            "Check train_model.py columns."
        )

        return redirect(
            url_for("dashboard")
        )


    # --------------------------------------------------------
    # SAVE PREDICTION
    # --------------------------------------------------------

    conn = get_db()

    conn.execute(
        """
        INSERT INTO predictions
        (
            user_id,
            crop,
            region,
            soil_type,
            soil_ph,
            rainfall,
            temperature,
            humidity,
            fertilizer,
            irrigation,
            pesticides,
            planting_density,
            previous_crop,
            predicted_yield
        )

        VALUES
        (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,

        (
            session["user_id"],
            crop,
            region,
            soil_type,
            soil_ph,
            rainfall,
            temperature,
            humidity,
            fertilizer,
            irrigation,
            pesticides,
            planting_density,
            previous_crop,
            predicted_yield
        )
    )

    conn.commit()

    conn.close()


    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    data = {

        "Crop": crop,

        "Region": region,

        "Soil_Type": soil_type,

        "Soil_pH": soil_ph,

        "Rainfall_mm": rainfall,

        "Temperature_C": temperature,

        "Humidity_pct": humidity,

        "Fertilizer_Used_kg": fertilizer,

        "Irrigation": irrigation,

        "Pesticides_Used_kg": pesticides,

        "Planting_Density": planting_density,

        "Previous_Crop": previous_crop

    }

    return render_template(
        "result.html",
        prediction=predicted_yield,
        data=data
    )


# ============================================================
# HISTORY
# ============================================================

@app.route("/history")
def history():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    conn = get_db()

    rows = conn.execute(
        """
        SELECT *
        FROM predictions
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "reports.html",
        rows=rows,
        predictions=rows
    )


# ============================================================
# REPORTS
# ============================================================

@app.route("/reports")
def reports():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    conn = get_db()

    rows = conn.execute(
        """
        SELECT *
        FROM predictions
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "reports.html",
        rows=rows,
        predictions=rows
    )


# ============================================================
# AI VOICE COMMAND
#
# Browser handles microphone.
# JavaScript sends recognized text here.
# ============================================================

@app.route(
    "/voice-command",
    methods=["POST"]
)
def voice_command():

    if "user_id" not in session:

        return jsonify({

            "success": False,

            "message":
            "Please login first."

        })


    try:

        data = request.get_json()

        message = data.get(
            "message",
            ""
        ).strip()


        if not message:

            return jsonify({

                "success": False,

                "message":
                "No voice message received."

            })


        print()
        print("=" * 55)
        print("AI VOICE ASSISTANT")
        print("=" * 55)

        print(
            "Farmer:",
            message
        )


        reply = generate_voice_response(
            message,
            session["user_id"]
        )


        print(
            "AI:",
            reply
        )

        print("=" * 55)


        return jsonify({

            "success": True,

            "message": message,

            "reply": reply

        })


    except Exception as error:

        print(
            "Voice command error:",
            error
        )

        return jsonify({

            "success": False,

            "message":
            "Unable to process voice command."

        })


# ============================================================
# AI RESPONSE
# ============================================================

def generate_voice_response(
    message,
    user_id
):

    message = (
        message
        .lower()
        .strip()
    )


    conn = get_db()

    latest = conn.execute(
        """
        SELECT *
        FROM predictions
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (user_id,)
    ).fetchone()

    conn.close()


    # --------------------------------------------------------
    # GREETING
    # --------------------------------------------------------

    if (
        "hello" in message
        or "hi" in message
        or "hey" in message
    ):

        return (
            "Hello! I am your Smart Crop "
            "AI Assistant. You can ask me "
            "about crop yield, soil, rainfall, "
            "temperature, humidity, fertilizer "
            "and irrigation."
        )


    # --------------------------------------------------------
    # YIELD
    # --------------------------------------------------------

    if (
        "yield" in message
        or "prediction" in message
    ):

        if latest:

            return (
                f"Your latest crop is "
                f"{latest['crop']}. "

                f"The predicted yield is "
                f"{latest['predicted_yield']:.2f} "
                f"tons per hectare."
            )

        return (
            "You don't have a prediction yet. "
            "Please make a prediction from "
            "the dashboard."
        )


    # --------------------------------------------------------
    # CROP
    # --------------------------------------------------------

    if "crop" in message:

        if latest:

            return (
                f"Your latest selected crop "
                f"is {latest['crop']}."
            )

        return (
            "There is no crop information available."
        )


    # --------------------------------------------------------
    # SOIL
    # --------------------------------------------------------

    if (
        "soil" in message
        or "p h" in message
        or "ph" in message
    ):

        if latest:

            return (
                f"Your soil type is "
                f"{latest['soil_type']}. "

                f"The soil pH is "
                f"{latest['soil_ph']:.2f}."
            )

        return (
            "There is no soil information available."
        )


    # --------------------------------------------------------
    # RAIN
    # --------------------------------------------------------

    if (
        "rain" in message
        or "rainfall" in message
    ):

        if latest:

            return (
                f"The rainfall in your latest "
                f"record was "
                f"{latest['rainfall']:.2f} "
                f"millimeters."
            )

        return (
            "There is no rainfall information available."
        )


    # --------------------------------------------------------
    # TEMPERATURE
    # --------------------------------------------------------

    if (
        "temperature" in message
        or "weather" in message
    ):

        if latest:

            return (
                f"The latest temperature was "
                f"{latest['temperature']:.2f} "
                f"degrees Celsius."
            )

        return (
            "There is no temperature information available."
        )


    # --------------------------------------------------------
    # HUMIDITY
    # --------------------------------------------------------

    if "humidity" in message:

        if latest:

            return (
                f"The latest humidity was "
                f"{latest['humidity']:.2f} percent."
            )

        return (
            "There is no humidity information available."
        )


    # --------------------------------------------------------
    # FERTILIZER
    # --------------------------------------------------------

    if "fertilizer" in message:

        if latest:

            return (
                f"The fertilizer used in your "
                f"latest record was "
                f"{latest['fertilizer']:.2f} kilograms."
            )

        return (
            "There is no fertilizer information available."
        )


    # --------------------------------------------------------
    # IRRIGATION
    # --------------------------------------------------------

    if (
        "irrigation" in message
        or "water" in message
    ):

        if latest:

            return (
                f"Your latest irrigation method "
                f"is {latest['irrigation']}."
            )

        return (
            "There is no irrigation information available."
        )


    # --------------------------------------------------------
    # REGION
    # --------------------------------------------------------

    if (
        "region" in message
        or "location" in message
    ):

        if latest:

            return (
                f"Your latest prediction region "
                f"is {latest['region']}."
            )

        return (
            "There is no region information available."
        )


    # --------------------------------------------------------
    # HELP
    # --------------------------------------------------------

    if "help" in message:

        return (
            "You can ask me: "
            "What is my latest yield? "
            "What crop did I select? "
            "Tell me about my soil. "
            "What was my rainfall? "
            "What was the temperature? "
            "What is my humidity? "
            "What fertilizer did I use? "
            "What is my irrigation method?"
        )


    # --------------------------------------------------------
    # DEFAULT
    # --------------------------------------------------------

    return (
        "I can help you with crop yield, "
        "crop, soil, rainfall, temperature, "
        "humidity, fertilizer and irrigation. "
        "Please ask me about one of these."
    )


# ============================================================
# LATEST PREDICTION API
# ============================================================

@app.route(
    "/api/latest-prediction"
)
def latest_prediction():

    if "user_id" not in session:

        return jsonify({

            "success": False,

            "message":
            "Please login."

        })


    conn = get_db()

    prediction = conn.execute(
        """
        SELECT *
        FROM predictions
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (session["user_id"],)
    ).fetchone()

    conn.close()


    if not prediction:

        return jsonify({

            "success": False,

            "message":
            "No prediction found."

        })


    return jsonify({

        "success": True,

        "crop":
        prediction["crop"],

        "yield":
        prediction["predicted_yield"],

        "soil":
        prediction["soil_type"],

        "soil_ph":
        prediction["soil_ph"],

        "rainfall":
        prediction["rainfall"],

        "temperature":
        prediction["temperature"],

        "humidity":
        prediction["humidity"]

    })


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    init_db()

    print()
    print("=" * 60)
    print("SMART CROP YIELD PREDICTION SYSTEM")
    print("=" * 60)

    if os.path.exists(MODEL_FILE):

        print(
            "Random Forest Model : FOUND"
        )

    else:

        print(
            "Random Forest Model : NOT FOUND"
        )

        print(
            "Run train_model.py first."
        )


    print()
    print(
        "Open: http://127.0.0.1:5000"
    )

    print("=" * 60)


    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    
    )
    