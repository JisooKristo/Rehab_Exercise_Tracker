"""
Centralized Email Utility Module for Exercise Tracking
Handles sending exercise data via email
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# Email Configuration - Update these with your actual credentials
EMAIL_CONFIG = {
    'from_address': 'migz.duarte420@gmail.com',
    'to_address': 'luismiguelmoratalla47@gmail.com',
    'password': 'gfyj hzhh smig kjgu',  # Consider using environment variables for security
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587
}

def update_email_config(from_email=None, to_email=None, password=None):
    """
    Update email configuration dynamically
    
    Args:
        from_email (str): Sender email address
        to_email (str): Recipient email address
        password (str): Email password or app password
    """
    global EMAIL_CONFIG
    if from_email:
        EMAIL_CONFIG['from_address'] = from_email
    if to_email:
        EMAIL_CONFIG['to_address'] = to_email
    if password:
        EMAIL_CONFIG['password'] = password


def send_exercise_data_email(folder_path, exercise_name="Exercise"):
    """
    Send the latest exercise Excel file via email
    
    Args:
        folder_path (str): Path to the folder containing Excel files
        exercise_name (str): Name of the exercise for email subject/body
        
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    
    # Get the latest file from the directory
    try:
        files = [f for f in os.listdir(folder_path) 
                 if os.path.isfile(os.path.join(folder_path, f)) and f.endswith('.xlsx')]
        
        if not files:
            print(f"No Excel files found in {folder_path}")
            return False
        
        latest_file = max(files, key=lambda x: os.path.getctime(os.path.join(folder_path, x)))
        latest_file_path = os.path.join(folder_path, latest_file)
        
    except Exception as e:
        print(f"Error accessing folder: {e}")
        return False
    
    # Create the email
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG['from_address']
        msg['To'] = EMAIL_CONFIG['to_address']
        msg['Subject'] = f'Latest {exercise_name} Exercise Log'
        
        body = f'Please find the latest {exercise_name} exercise log attached.'
        msg.attach(MIMEText(body, 'plain'))
        
        # Attach the Excel file
        with open(latest_file_path, "rb") as attachment:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename={latest_file}')
            msg.attach(part)
        
        # Send the email
        server = smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port'])
        server.starttls()
        server.login(EMAIL_CONFIG['from_address'], EMAIL_CONFIG['password'])
        text = msg.as_string()
        server.sendmail(EMAIL_CONFIG['from_address'], EMAIL_CONFIG['to_address'], text)
        server.quit()
        
        print(f"✓ Email sent successfully for {exercise_name}!")
        return True
        
    except Exception as e:
        print(f"✗ Failed to send email: {e}")
        return False
