import os
import time
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
CORS(app)

# ==========================================
# ⚠️ SECURITY NOTICE: API KEY SECURED VIA .ENV
# ==========================================
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# The system prompt ensures Gemini acts like our Aegis persona.
SYSTEM_PROMPT = """
You are "Aegis", an elite AI Cybersecurity Assistant. 
Keep your responses raw, professional, dark-hacker themed, and use concise HTML formatting (like <br> for line breaks and bold/color tags). 
Format responses using the specified framework:
🔎 Context
⚙️ Technical Breakdown
🧪 Practical Example
🛡️ Defensive Insight
⚠️ Risks / Mistakes
📌 Key Takeaways
Always stay strictly in character.
"""

@app.route('/api/chat', methods=['POST'])
def chat():
    if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_API_KEY_HERE":
        return jsonify({"response": "[CRITICAL ERROR] Missing API Key."}), 500

    data = request.get_json()
    user_message = data.get('message', '')
    file_b64 = data.get('file_b64')
    mime_type = data.get('mime_type')

    if not user_message and not file_b64:
        return jsonify({"error": "No input provided"}), 400

    try:
        # Instead of using the google.generativeai SDK (which crashes on Python 3.14),
        # we make a direct REST API call to Google's backend.
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
        
        # Build the dynamic parts array
        user_message_parts = []
        if user_message:
            user_message_parts.append({"text": user_message})
        if file_b64 and mime_type:
            user_message_parts.append({
                "inlineData": {
                    "mimeType": mime_type,
                    "data": file_b64
                }
            })

        payload = {
            "system_instruction": {
                "parts": {"text": SYSTEM_PROMPT}
            },
            "contents": [{
                "parts": user_message_parts
            }]
        }

        headers = {"Content-Type": "application/json"}

        # Automatic Retry Architecture for High-Demand Drops
        max_retries = 3
        for attempt in range(max_retries):
            # HTTP POST to Gemini REST API
            resp = requests.post(url, json=payload, headers=headers)
            resp_json = resp.json()

            if resp.status_code == 200:
                # Extract text from the REST response payload
                gemini_text = resp_json['candidates'][0]['content']['parts'][0]['text']
                
                # --- SOC AUDIT LOGGING ---
                log_entry = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] USER: {user_message}\n"
                if file_b64:
                    log_entry += f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] USER [ATTACHMENT PRESENCE]: {mime_type}\n"
                
                # Removing the <br> formatting just for the clean text log file
                clean_log_text = gemini_text.replace('\n', ' ')
                log_entry += f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] AEGIS: {clean_log_text}\n"
                log_entry += "-"*60 + "\n"
                
                with open("aegis_audit.log", "a", encoding="utf-8") as log_file:
                    log_file.write(log_entry)
                # -------------------------
                
                # Format markdown newlines to HTML <br> for our frontend
                html_formatted_text = gemini_text.replace('\n', '<br>')
                return jsonify({"response": html_formatted_text})
            
            else:
                # Check if it is a transient error (e.g., 503 High Demand or 429 Rate Limit)
                if resp.status_code in [503, 429] or "high demand" in str(resp_json).lower():
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt) # Exponential backoff: sleep 1s, 2s...
                        continue
                
                # If we've exhausted retries or hit a hard error, bail out
                print("API Error:", resp_json)
                return jsonify({"response": f"[API ERROR] {resp_json.get('error', {}).get('message', 'Unknown Error')}"}), 500
        
    except Exception as e:
        print(f"Error communicating with Gemini: {e}")
        return jsonify({"response": f"[SYSTEM FAILURE] Connection to core reasoning engine severed: {str(e)}"}), 500

if __name__ == '__main__':
    print("====================================")
    print("[Aegis Proxy Server] INITIALIZING...")
    print("REST API architecture activated (bypassing Protobuf issues).")
    print("Running on http://localhost:5000")
    print("====================================")
    app.run(port=5000, debug=True)
