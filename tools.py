import os

import requests
from dotenv import load_dotenv

from database import SessionLocal
from models import Ticket


load_dotenv()


def create_ticket(query):
    # Save a new support ticket in MySQL.
    db = SessionLocal()

    try:
        ticket = Ticket(user_query=query, status="open")
        db.add(ticket)
        db.commit()
        db.refresh(ticket)
        return ticket.id
    finally:
        db.close()


def trigger_n8n_webhook(ticket_id, query):
    # Send the ticket details to n8n if a webhook URL is configured.
    webhook_url = os.getenv("N8N_WEBHOOK_URL")

    if not webhook_url:
        return None

    payload = {
        "ticket_id": ticket_id,
        "message": query,
    }

    try:
        response = requests.post(webhook_url, json=payload, timeout=10)
        # print(f"n8n webhook response: {response.status_code} - {response.text}")
        return response.status_code
    except requests.RequestException:
        # print("Failed to trigger n8n webhook.")
        return None
