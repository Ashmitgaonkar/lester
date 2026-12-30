from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import json, datetime, random, ast, operator, urllib.request, re
IST = datetime.timezone(datetime.timedelta(hours=5,minutes=30))
GROQ_KEY = os.environ.get("GROQ_KEY","")

PAGE = """<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lester</title>
<style>
body{font-family:Arial;background:#0f172a;color:#fff;text-align:center;padding:30px;margin:0}
#orb{width:150px;height:150px;border-radius:50%;background:radial-gradient(circle,#38bdf8,#2563eb);margin:30px auto;cursor:pointer;box-shadow:0 0 40px #2563eb}
#chat{max-width:600px;margin:20px auto;text-align:left;background:#1e293b;padding:15px;border-radius:12px;height:220px;overflow-y:auto}
.you{color:#38bdf8}.lester{color:#a7f3d0}
input{width:70%;max-width:450px;padding:12px;border-radius:8px;border:none;font-size:16px}
button{padding:12px 18px;border:none;border-radius:8px;background:#2563eb;color:#fff;cursor:pointer}
</style></head><body>
<h1>Lester</h1><p>Tap the circle and speak, or type below</p>
<div id="orb"></div><p id="status">Ready</p><div id="chat"></div>
<input id="text" placeholder="Ask anything...">
<button onclick="sendText()">Send</button>
<script>
const chat=document.getElementById('chat');
function add(w,m){chat.innerHTML+='<p class="'+w+'"><b>'+(w=='you'?'You':'Lester')+':</b> '+m+'</p>';chat.scrollTop=chat.scrollHeight;}
async function ask(q){
  add('you',q);
  const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:q})});
  const d=await r.json(); add('lester',d.reply);
  const u=new SpeechSynthesisUtterance(d.reply); u.lang='en-IN';
  speechSynthesis.cancel(); speechSynthesis.speak(u);
}
function sendText(){const t=document.getElementById('text');if(t.value){ask(t.value);t.value='';}}
document.getElementById('text').addEventListener('keydown',e=>{if(e.key=='Enter')sendText();});
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
document.getElementById('orb').onclick=()=>{
  if(!SR){ask('hello');return;}
  const r=new SR(); r.lang='en-IN';
  document.getElementById('status').textContent='Listening...';
  r.onresult=e=>ask(e.results[0][0].transcript);
  r.onend=()=>document.getElementById('status').textContent='Ready';
  r.start();
};
</script></body></html>"""

def calculate(expr):
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
    def ev(n):
        if isinstance(n,ast.Constant): return n.value
        if isinstance(n,ast.BinOp): return ops[type(n.op)](ev(n.left),ev(n.right))
        if isinstance(n,ast.UnaryOp): return -ev(n.operand)
        raise ValueError
    return ev(ast.parse(expr,mode='eval').body)

def ask_ai(q):
    data=json.dumps({
        "model":"openai/gpt-oss-20b",
        "messages":[
            {"role":"system","content":"You are Lester, a friendly voice assistant. Answer in 1-2 short sentences. If the user speaks Hindi, reply in Hindi."},
            {"role":"user","content":q}
        ]}).encode()
    req=urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=data,
        headers={"Content-Type":"application/json",
                 "Authorization":"Bearer "+GROQ_KEY,
                 "User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=30) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"].strip()

def lester_reply(q):
    q=q.lower().strip()
    if 'time' in q: return 'The time is '+datetime.datetime.now(IST).strftime('%I:%M %p')
    if 'date' in q: return 'Today is '+datetime.datetime.now(IST).strftime('%A, %d %B %Y')
    if 'hello' in q or q=='hi': return 'Hello! I am Lester. How can I help you?'
    if 'your name' in q: return 'My name is Lester, your voice assistant made in Python.'
    if 'joke' in q: return random.choice([
        'Why did the computer go to the doctor? Because it had a virus!',
        'Why do programmers prefer dark mode? Because light attracts bugs!'])
    # Calculation sirf tab, jab numbers ho
    expr=q.replace('calculate','').replace('what is','').replace('x','*').strip()
    if re.fullmatch(r'[0-9+\-*/.() ]+',expr) and any(c.isdigit() for c in expr):
        try: return 'The answer is '+str(calculate(expr))
        except: pass
    # Baaki sab AI se
    try: return ask_ai(q)
    except Exception as e:
        print('AI error:',e)
        return 'Internet or API key me problem hai. Terminal me error dekho.'

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header('Content-Type','text/html'); self.end_headers()
        self.wfile.write(PAGE.encode())
    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        out=json.dumps({'reply':lester_reply(data.get('q',''))}).encode()
        self.send_response(200); self.send_header('Content-Type','application/json'); self.end_headers()
        self.wfile.write(out)
    def log_message(self,*a): pass

print('Lester is running. Open http://127.0.0.1:8000')
port = int(os.environ.get("PORT",8000))
HTTPServer(("0.0.0.0",port),Handler).serve_forever()
