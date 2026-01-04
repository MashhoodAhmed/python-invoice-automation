import pandas as pd
import os
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
import logging
import sys
import json
import time
import datetime
import shutil
import smtplib
from email.message import EmailMessage
import ssl


def send_email(subject, body, attachment_path=None, email_config=None):
    if not email_config or not email_config.get("enabled"):
        return

    msg = EmailMessage()
    msg["From"] = email_config["sender"]
    msg["To"] = email_config["receiver"]
    msg["Subject"] = subject
    msg.set_content(body)

    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            msg.add_attachment(
                f.read(),
                maintype="application",
                subtype="octet-stream",
                filename=os.path.basename(attachment_path)
            )

    context = ssl.create_default_context()
    with smtplib.SMTP(email_config["smtp_server"], email_config["smtp_port"]) as server:
        server.starttls(context=context)
        server.login(
            email_config["sender"],
            os.getenv("EMAIL_APP_PASSWORD")
        )
        server.send_message(msg)



# -------------------- Load Config --------------------
def load_json_config(filename='config.json'):
    with open(filename, 'r') as f:
        return json.load(f)


start_time = time.perf_counter()

try:
    app_config = load_json_config()
    input_csv = app_config["input_csv"]
    output_dir_name = app_config["output_dir"]
    log_dir = app_config["log_dir"]
    archive_dir = app_config["archive_dir"]
    currency_symbol = app_config["currency_symbol"]
    title = app_config["pdf"]["title"]
    run_if_csv_changed = app_config["run_conditions"]["run_if_csv_changed"]
    previous_timestamp = app_config.get("timestamp")
except Exception:
    sys.exit(1)


# -------------------- Paths --------------------
file_location = os.path.dirname(os.path.abspath(__file__))
csv_file = os.path.join(file_location, input_csv)
output_dir = os.path.join(file_location, output_dir_name)
archive_dir = os.path.join(file_location, archive_dir)
log_path = os.path.join(file_location, log_dir)
os.makedirs(log_path, exist_ok=True)
os.makedirs(output_dir, exist_ok=True)

logsfilepath = os.path.join(log_path, "app.log")


# -------------------- Logging --------------------
logging.basicConfig(
    filename=logsfilepath,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# -------------------- Timestamp Check --------------------
current_timestamp = os.path.getmtime(csv_file)

if run_if_csv_changed and current_timestamp == previous_timestamp:
    logging.info("No change detected in CSV. Script skipped.")
    sys.exit(0)


# -------------------- Script Execution --------------------
try:
    logging.info("Script started")

    # Archive existing invoices
    if os.listdir(output_dir):
        os.makedirs(archive_dir, exist_ok=True)
        time_string = datetime.datetime.fromtimestamp(
            current_timestamp
        ).strftime('%d-%m-%Y_%H-%M-%S')

        archive_subfolder = os.path.join(archive_dir, time_string)
        os.makedirs(archive_subfolder, exist_ok=True)

        for file_name in os.listdir(output_dir):
            shutil.move(
                os.path.join(output_dir, file_name),
                archive_subfolder
            )

    # Load CSV
    df = pd.read_csv(csv_file)
    logging.info("invoices.csv loaded successfully")

    df["Total Amount"] = df["Quantity"] * df["Unit_Price"]
    df["Total Amount"] = currency_symbol + df["Total Amount"].astype(str)
    df["Unit_Price"] = currency_symbol + df["Unit_Price"].astype(str)

    headers = [df.columns.tolist()]
    invoices = df.values.tolist()

    # Generate PDFs
    for row in invoices:
        pdf_filename = f"Invoice_{row[0]}.pdf"
        pdf_path = os.path.join(output_dir, pdf_filename)

        doc = SimpleDocTemplate(pdf_path, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph(title, styles["Heading1"]))
        elements.append(Spacer(1, 12))
        elements.append(Paragraph(f"Invoice No: {row[0]}", styles["Heading3"]))
        elements.append(Spacer(1, 12))
        elements.append(Paragraph(f"Client: {row[1]}", styles["Heading3"]))
        elements.append(Spacer(1, 12))

        table = Table(headers + [row])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))

        elements.append(table)
        doc.build(elements)
        logging.info(f"Generated {pdf_filename}")

    # Update timestamp ONLY after success
    app_config["timestamp"] = current_timestamp
    with open("config.json", "w") as f:
        json.dump(app_config, f, indent=4)

    elapsed = time.perf_counter() - start_time
    logging.info("Script completed successfully")
    logging.info("STATUS: Success")
    logging.info(f"Invoices Generated: {len(invoices)}")
    logging.info(f"Execution time: {elapsed:.4f} seconds")

except Exception:
    logging.exception("Script failed")
    sys.exit(1)
