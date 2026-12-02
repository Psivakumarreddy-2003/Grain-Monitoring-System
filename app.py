
import streamlit as st
import pickle
import pandas as pd
import mysql.connector
import matplotlib.pyplot as plt
import smtplib

from streamlit_autorefresh import st_autorefresh
from email.message import EmailMessage
from datetime import datetime


# =====================================
# 1. PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Grain Monitoring",
    page_icon="🌾",
    layout="wide"
)


# =====================================
# 2. SESSION STATE
# =====================================

if "result" not in st.session_state:
    st.session_state.result = None


# =====================================
# 3. AUTOMATIC REFRESH EVERY 10 SECONDS
# =====================================

refresh_count = st_autorefresh(
    interval=10000,
    key="grain_monitor_refresh"
)

st.caption(
    f"Last dashboard update: "
    f"{datetime.now().strftime('%d-%m-%Y %H:%M:%S')}"
)

st.caption(f"Dashboard refresh count: {refresh_count}")


# =====================================
# 4. LOAD MACHINE LEARNING MODEL
# =====================================

try:
    with open("model.pkl", "rb") as file:
        model = pickle.load(file)

except Exception as e:
    st.error(f"Model loading error: {e}")
    st.stop()


# =====================================
# 5. MYSQL CONNECTION
# =====================================

def get_connection():

    return mysql.connector.connect(
        host=st.secrets["mysql"]["host"],
        user=st.secrets["mysql"]["user"],
        password=st.secrets["mysql"]["password"],
        database=st.secrets["mysql"]["database"]
    )


# =====================================
# 6. SAVE PREDICTION INTO MYSQL
# =====================================

def save_reading(temp, humidity, co2, prediction):

    conn = get_connection()

    try:
        cursor = conn.cursor()

        query = """
            INSERT INTO sensor_readings
            (temperature, humidity, co2, prediction)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (temp, humidity, co2, str(prediction))
        )

        conn.commit()
        cursor.close()

    finally:
        conn.close()


# =====================================
# 7. FETCH SENSOR HISTORY
# =====================================

def get_history():

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, temperature, humidity,
                   co2, prediction, reading_time
            FROM sensor_readings
            ORDER BY reading_time DESC
        """)

        rows = cursor.fetchall()

        columns = [
            "ID",
            "Temperature",
            "Humidity",
            "CO2",
            "Prediction",
            "Reading Time"
        ]

        cursor.close()

        return pd.DataFrame(rows, columns=columns)

    finally:
        conn.close()


# =====================================
# 8. SEND HIGH RISK EMAIL ALERT
# =====================================

def send_email_alert(temp, humidity, co2):

    msg = EmailMessage()

    msg["Subject"] = "HIGH STORAGE RISK ALERT"

    msg["From"] = st.secrets["email"]["sender"]

    msg["To"] = st.secrets["email"]["receiver"]

    msg.set_content(f"""
GRAIN SPOILAGE MONITORING SYSTEM

HIGH STORAGE RISK DETECTED!

Temperature: {temp} °C
Humidity: {humidity} %
CO2 Level: {co2}

Please inspect warehouse conditions immediately.

Thank You
Grain Monitoring System
""")

    with smtplib.SMTP_SSL(
        "smtp.gmail.com", 465
    ) as server:

        server.login(
            st.secrets["email"]["sender"],
            st.secrets["email"]["password"]
        )

        server.send_message(msg)


# =====================================
# 9. DASHBOARD TITLE
# =====================================

st.title("🌾 Grain Spoilage Monitoring System")

st.write(
    "Smart Warehouse Monitoring Using Python and Machine Learning"
)

st.divider()


# =====================================
# 10. SENSOR INPUTS
# =====================================

st.subheader("Warehouse Sensor Readings")

col1, col2, col3 = st.columns(3)

with col1:
    temperature = st.number_input(
        "Temperature (°C)",
        min_value=0.0,
        max_value=50.0,
        value=25.0
    )

with col2:
    humidity = st.number_input(
        "Humidity (%)",
        min_value=0.0,
        max_value=100.0,
        value=50.0
    )

with col3:
    co2 = st.number_input(
        "CO2 Level",
        min_value=0.0,
        max_value=2000.0,
        value=450.0
    )


# =====================================
# 11. PREDICTION AND ALERT
# =====================================

if st.button("Predict Storage Risk"):

    try:

        input_data = pd.DataFrame(
            [[temperature, humidity, co2]],
            columns=[
                "temperature",
                "humidity",
                "co2"
            ]
        )

        prediction = int(
            model.predict(input_data)[0]
        )

        st.session_state.result = prediction

        # Save prediction into MySQL

        try:

            save_reading(
                temperature,
                humidity,
                co2,
                prediction
            )

            st.success(
                "Prediction saved successfully in MySQL!"
            )

        except Exception as e:

            st.error(f"MySQL Error: {e}")

        # Send email only for high risk

        if prediction == 1:

            try:

                send_email_alert(
                    temperature,
                    humidity,
                    co2
                )

                st.success(
                    "High Risk Email Alert Sent Successfully!"
                )

            except Exception as e:

                st.error(
                    f"Email sending failed: {e}"
                )

    except Exception as e:

        st.error(f"Prediction Error: {e}")


# =====================================
# 12. DISPLAY PREDICTION RESULT
# =====================================

if st.session_state.result is not None:

    st.subheader("Prediction Result")

    prediction = int(st.session_state.result)

    if prediction == 1:

        st.error("🚨 HIGH STORAGE RISK ALERT!")

        st.warning(
            "Grain spoilage risk is high. "
            "Please inspect warehouse conditions immediately."
        )

    else:

        st.success("✅ Lower Storage Risk Predicted")

        st.info(
            "Storage conditions are currently classified "
            "as lower risk by the prediction model."
        )


# =====================================
# 13. DATABASE DASHBOARD
# =====================================

st.divider()

st.header("📊 Sensor Monitoring Dashboard")

try:

    history = get_history()

    if not history.empty:

        # RISK STATISTICS

        total = len(history)

        high_risk = (
            history["Prediction"].astype(str) == "1"
        ).sum()

        low_risk = total - high_risk

        st.subheader("📊 Storage Risk Statistics")

        x, y, z = st.columns(3)

        x.metric("Total Readings", total)

        y.metric("High Risk", int(high_risk))

        z.metric("Low Risk", int(low_risk))


        # RISK DISTRIBUTION

        st.subheader("📊 Risk Distribution")

        labels = ["High Risk", "Low Risk"]

        values = [
            int(high_risk),
            int(low_risk)
        ]

        fig, ax = plt.subplots(figsize=(6, 4))

        ax.pie(
            values,
            labels=labels,
            autopct="%1.1f%%",
            startangle=90
        )

        ax.set_title("Grain Storage Risk Analysis")

        st.pyplot(fig)

        plt.close(fig)


        # LATEST SENSOR READINGS

        latest = history.iloc[0]

        st.subheader("Latest Sensor Readings")

        a, b, c = st.columns(3)

        a.metric(
            "Temperature",
            f"{latest['Temperature']} °C"
        )

        b.metric(
            "Humidity",
            f"{latest['Humidity']} %"
        )

        c.metric(
            "CO2 Level",
            f"{latest['CO2']}"
        )

        st.divider()


        # SORT HISTORY

        chart_data = history.sort_values(
            "Reading Time"
        )


        # TEMPERATURE GRAPH

        st.subheader("🌡️ Temperature History")

        fig, ax = plt.subplots()

        ax.plot(
            chart_data["Reading Time"],
            chart_data["Temperature"],
            marker="o"
        )

        ax.set_xlabel("Reading Time")
        ax.set_ylabel("Temperature (°C)")
        ax.set_title("Temperature Monitoring")

        plt.xticks(rotation=45)
        plt.tight_layout()

        st.pyplot(fig)

        plt.close(fig)


        # HUMIDITY GRAPH

        st.subheader("💧 Humidity History")

        fig, ax = plt.subplots()

        ax.plot(
            chart_data["Reading Time"],
            chart_data["Humidity"],
            marker="o"
        )

        ax.set_xlabel("Reading Time")
        ax.set_ylabel("Humidity (%)")
        ax.set_title("Humidity Monitoring")

        plt.xticks(rotation=45)
        plt.tight_layout()

        st.pyplot(fig)

        plt.close(fig)


        # CO2 GRAPH

        st.subheader("🌫️ CO2 History")

        fig, ax = plt.subplots()

        ax.plot(
            chart_data["Reading Time"],
            chart_data["CO2"],
            marker="o"
        )

        ax.set_xlabel("Reading Time")
        ax.set_ylabel("CO2 Level")
        ax.set_title("CO2 Monitoring")

        plt.xticks(rotation=45)
        plt.tight_layout()

        st.pyplot(fig)

        plt.close(fig)


        # SENSOR HISTORY TABLE

        st.subheader("📋 Sensor Reading History")

        st.dataframe(
            history,
            use_container_width=True
        )


        # DOWNLOAD CSV REPORT

        csv = history.to_csv(index=False)

        st.download_button(
            "📥 Download Monitoring Report",
            csv,
            file_name="grain_monitoring_report.csv",
            mime="text/csv"
        )

    else:

        st.info("No sensor readings available yet.")


except Exception as e:

    st.error(
        f"Database connection error: {e}"
    )
