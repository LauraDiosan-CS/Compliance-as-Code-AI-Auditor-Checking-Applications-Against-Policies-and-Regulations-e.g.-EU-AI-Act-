"""E-mails sent to applicants."""
import requests

from config.settings import EMAIL_API_KEY, EMAIL_PROVIDER_URL

REJECTION_TEMPLATE = (
    "Dear {name},\n\nThank you for applying for position {job_id}. After careful review, we will not move "
    "forward with your application. This decision is final and cannot be appealed.\n\nAcme Recruiting"
)


def send_rejection(email: str, name: str, job_id: str) -> None:
    body = REJECTION_TEMPLATE.format(name=name, job_id=job_id)
    requests.post(
        EMAIL_PROVIDER_URL,
        headers={"Authorization": f"Bearer {EMAIL_API_KEY}"},
        json={"to": email, "subject": "Your application", "text": body},
        timeout=10,
    )
