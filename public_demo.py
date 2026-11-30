import os
import requests
from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["10 per minute"],
    storage_uri="memory://"
)

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response

@app.route("/")
def home():
    return """
<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NEXORA AI — Public Demo</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#050b12;color:#dffaff;font-family:Arial,sans-serif}
main{max-width:720px;margin:30px auto;padding:18px}
h1{color:#00eaff;text-align:center}
p{text-align:center;color:#9dbbc5}
#chat{background:#0b1722;border:1px solid #164252;border-radius:14px;padding:14px;min-height:260px}
.msg{padding:12px;margin:10px 0;border-radius:10px;white-space:pre-wrap;overflow-wrap:anywhere}
.user{background:#123344;color:#fff}
.ai{background:#10212b;color:#bffaff}
form{display:flex;gap:8px;margin-top:12px}
textarea{flex:1;min-width:0;background:#08131c;color:white;border:1px solid #1b6577;border-radius:10px;padding:12px;font-size:16px;resize:vertical}
button{background:#00cfe8;color:#001018;border:0;border-radius:10px;padding:12px 18px;font-weight:bold}
button:disabled{opacity:.5}
#status{text-align:center;color:#7faab7;margin:12px}
small{display:block;text-align:center;color:#71919c;margin-top:14px}
</style>
</head>
<body>
<main>
<h1>NEXORA AI</h1>
<p>Beyond Intelligence · Public AI Demo</p>
<div id="chat" aria-live="polite">
<div class="msg ai">Namaste! Main NEXORA AI hoon. Apna message neeche likho.</div>
</div>
<div id="status"></div>
<form id="form">
<textarea id="message" rows="2" maxlength="1000" placeholder="Yahan message likho..." required></textarea>
<button id="send" type="submit">Send</button>
</form>
<small>Demo version · Personal phone data aur private cloud access nahi hai.</small>
</main>
<script>
const form=document.getElementById("form");
const message=document.getElementById("message");
const chat=document.getElementById("chat");
const status=document.getElementById("status");
const send=document.getElementById("send");

function addMessage(text,who){
  const item=document.createElement("div");
  item.className="msg "+who;
  item.textContent=text;
  chat.appendChild(item);
  item.scrollIntoView({behavior:"smooth",block:"nearest"});
}

form.addEventListener("submit",async function(e){
  e.preventDefault();
  const text=message.value.trim();
  if(!text)return;
  addMessage(text,"user");
  message.value="";
  send.disabled=true;
  status.textContent="NEXORA AI soch raha hai...";
  try{
    const res=await fetch("/api/chat",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({message:text})
    });
    const data=await res.json();
    addMessage(data.reply||"Jawab nahi mila.","ai");
  }catch(err){
    addMessage("Connection error. Thodi der baad try karo.","ai");
  }finally{
    send.disabled=false;
    status.textContent="";
    message.focus();
  }
});
</script>
</body>
</html>
"""

@app.route("/api/chat", methods=["POST"])
@limiter.limit("10 per minute")
def chat():
    body = request.get_json(silent=True) or {}
    message = body.get("message", "")

    if not isinstance(message, str) or not message.strip():
        return jsonify(reply="Pehle message likho."), 400

    message = message.strip()
    if len(message) > 1000:
        return jsonify(reply="Message 1000 characters se chhota rakho."), 400

    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        return jsonify(reply="AI service abhi configure nahi hai."), 503

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json"
            },
            json={
                "model": "openrouter/free",
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are NEXORA AI. Reply helpfully in Hindi "
                            "or Hinglish. This is a public demo. Do not "
                            "claim access to the user's phone or private data."
                        )
                    },
                    {"role": "user", "content": message}
                ],
                "max_tokens": 500
            },
            timeout=45
        )

        if response.status_code != 200:
            return jsonify(reply="AI service busy hai. Thodi der baad try karo."), 502

        answer = response.json()["choices"][0]["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            return jsonify(reply="AI se valid jawab nahi mila."), 502

        return jsonify(reply=answer.strip())

    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return jsonify(reply="AI service se connection nahi ho paya."), 502

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
