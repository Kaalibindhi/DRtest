import os
import re
import secrets
import sys
from flask import Flask, request, session, redirect, render_template_string

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

LOG_FILE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lab.log"), "w", encoding="utf-8")
ANSI = re.compile(r"\[[0-9;]*m")


class Tee:
    def __init__(self, stream):
        self.stream = stream

    def write(self, data):
        self.stream.write(data)
        LOG_FILE.write(ANSI.sub("", data))
        LOG_FILE.flush()

    def flush(self):
        self.stream.flush()

    def __getattr__(self, name):
        return getattr(self.stream, name)


sys.stdout = Tee(sys.stdout)
sys.stderr = Tee(sys.stderr)
os.system("")

USERNAME = "darkrange"
PASSWORD = r"Nuf-c!Cm0a_f9%d6G0B_F^0t"

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
app.config["SESSION_COOKIE_HTTPONLY"] = False
NOTES = []

ESC = chr(27)
R = ESC + "[0m"
B = ESC + "[1m"
RED, GRN, YEL, BLU, MAG, CYN, DIM = (ESC + f"[{c}m" for c in (91, 92, 93, 94, 95, 96, 90))
METHOD_COLOR = {"GET": GRN, "POST": YEL, "PUT": BLU, "DELETE": RED}


def box(title, lines, color=MAG):
    w = max([len(title)] + [len(l) for l in lines]) + 2
    print(f"\n{color}┌" + "─" * w + f"┐{R}")
    print(f"{color}│{R} {B}{title.ljust(w - 1)}{R}{color}│{R}")
    print(f"{color}├" + "─" * w + f"┤{R}")
    for l in lines:
        k, sep, v = l.partition(": ") if ": " in l else l.partition(" = ")
        shown = f"{CYN}{k}{R}{sep}{GRN}{v}{R}" if sep else l
        pad = " " * (w - 1 - len(l))
        print(f"{color}│{R} {shown}{pad}{color}│{R}")
    print(f"{color}└" + "─" * w + f"┘{R}", flush=True)


@app.before_request
def log():
    mc = METHOD_COLOR.get(request.method, CYN)
    print(f"\n{B}{mc}>>> {request.method}{R} {B}{request.full_path.rstrip('?')}{R}  {DIM}from {request.remote_addr}{R}")
    for k, v in request.headers:
        print(f"    {BLU}{k}{R}: {v}")
    if request.method == "POST":
        if request.path == "/login":
            box("LOGIN ATTEMPT", [f"username: {request.form.get('username','')!r}",
                                  f"password: {request.form.get('password','')!r}"], RED)
        else:
            lines = [f"{k} = {v!r}" for k, v in request.form.items()] or ["(empty)"]
            box("POST BODY " + request.path, lines, YEL)


LOGIN = """<!doctype html><title>Login</title>
<body style="display:flex;justify-content:center;align-items:center;height:100vh;margin:0;text-align:center">
<form method="post" action="/login">
<input name="username" placeholder="username"><br><br>
<input name="password" type="password" placeholder="password"><br><br>
<button>Login</button><p>{{ msg }}</p>
</form></body>"""

NOTE = """<!doctype html><title>Note</title>
<body style="display:flex;justify-content:center;align-items:center;height:100vh;margin:0;text-align:center">
<div>
<form method="post" action="/note">
<input name="note" placeholder="note"><br><br>
<button>Save</button>
</form>
<div>{{ notes|safe }}</div>
</div></body>"""


@app.route("/")
def index():
    return redirect("/note" if session.get("user") else "/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("username") == USERNAME and request.form.get("password") == PASSWORD:
            session["user"] = USERNAME
            return redirect("/note")
        return render_template_string(LOGIN, msg="Invalid credentials"), 401
    return render_template_string(LOGIN, msg="")


@app.route("/note", methods=["GET", "POST"])
def note():
    if not session.get("user"):
        return redirect("/login")
    if request.method == "POST":
        NOTES.append(request.form.get("note", ""))
        return redirect("/note")
    return render_template_string(NOTE, notes="".join(f"<p>{n}</p>" for n in NOTES))


if __name__ == "__main__":
    box("CTF LAB", ["URL: http://127.0.0.1:5000", f"username: {USERNAME}", f"password: {PASSWORD}"], GRN)
    app.run(host="0.0.0.0", port=5000)
