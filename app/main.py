import os

from flask import Flask, jsonify

from app.logging_config import setup_logging

setup_logging()

app = Flask(__name__)


@app.route("/", methods=["GET"])
def healthcheck():
    return jsonify({"status": "ok", "service": "client-intake-automation-platform"}), 200


@app.route("/run/email-to-notion", methods=["POST"])
def email_to_notion():
    from app.flows.email_to_notion import run_email_to_notion

    result = run_email_to_notion()
    return jsonify(result), 200


@app.route("/run/notion-to-drive", methods=["POST"])
def notion_to_drive():
    from app.flows.notion_to_drive import run_notion_to_drive

    result = run_notion_to_drive()
    return jsonify(result), 200


@app.route("/run/all", methods=["POST"])
def run_all():
    from app.flows.email_to_notion import run_email_to_notion
    from app.flows.notion_to_drive import run_notion_to_drive

    result_email = run_email_to_notion()
    result_drive = run_notion_to_drive()

    return jsonify(
        {
            "email_to_notion": result_email,
            "notion_to_drive": result_drive,
        }
    ), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)