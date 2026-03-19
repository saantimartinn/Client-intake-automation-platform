import re
from typing import Dict


def extract_contact_data(text: str, received_date: str) -> Dict[str, str]:
    text = re.sub(r"\r?\n", "\n", text)

    fields = {
        "Nombre": "",
        "Correo electrónico": "",
        "Telefono": "",
        "Servicio": "",
        "Mensaje": "",
        "Contact_date": received_date,
    }

    patterns = {
        "Nombre": r"Nombre:\s*(.*?)\s*Correo electrónico:",
        "Correo electrónico": r"Correo electrónico:\s*(.*?)\s*Tel[eé]fono:",
        "Telefono": r"Tel[eé]fono:\s*(.*?)\s*Servicio:",
        "Servicio": r"Servicio:\s*(.*?)\s*Mensaje:",
        "Mensaje": r"Mensaje:\s*(.*?)(?=\s*---|$)",
    }

    for field, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match:
            fields[field] = match.group(1).strip()

    return fields


def is_spam_or_irrelevant(body: str) -> bool:
    blocked_patterns = [
        r"\bSEO\b",
        r"Se ha suscrito a la newsletter",
    ]

    return any(re.search(pattern, body, re.IGNORECASE) for pattern in blocked_patterns)