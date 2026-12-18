import os
import psycopg
from flask import Flask, jsonify, request, send_from_directory, render_template, redirect

app = Flask(__name__, static_folder="static")
DATABASE_URL = os.environ["DATABASE_URL"]


def get_conn():
    return psycopg.connect(DATABASE_URL)


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/jacky.png")
def jackyimage():
    return send_from_directory(app.static_folder, "jacky.png")


@app.get("/icon128px.png")
def iconimage():
    return send_from_directory(app.static_folder, "icon128px.png")


@app.get("/k/<name>")
def page(name):
    rows = "srsd"
    valid_public_keys = []
    try:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT id, content, pubkey, signature, time FROM ledger ORDER BY id ASC"
            ).fetchall()
            valid_public_keys = []
            vouchings = []
            for row in rows:
                if " registers public key " in row[1]:
                    if row[1].split(" registers public key ")[0] == f"{name}@web.jackys.club":
                        valid_public_keys.append(row[1].split(" registers public key ")[1])
                if " vouches for " in row[1]:
                    if row[1].split(" vouches for ")[0] == f"{name}@web.jackys.club":
                        vouchings.append(row[1])
                    if row[1].split(" vouches for ")[1] == f"{name}@web.jackys.club":
                        vouchings.append(row[1])
    except Exception as e:
        rows = " "+str(e)
    if len(rows)==0:
        return render_template("nonexistantpage.html", name=name, publickeylist="")
    return render_template("identitypage.html", name=name, publickeylist="\n\n".join(["-----BEGIN PUBLIC KEY-----\n"+row+"\n-----END PUBLIC KEY-----" for row in valid_public_keys]), vouchings="\n".join(vouchings))


@app.post("/api/ledgerappend")
def add_to_ledger():
    data = request.get_json(silent=True) or request.form
    content = (data.get("content") or "").strip()
    pubkey = (data.get("pubkey") or "").strip()
    signature = (data.get("signature") or "").strip() or None
    if not content:
        return jsonify(error="Text cannot be empty"), 400

    with get_conn() as conn:
        row = conn.execute(
            "INSERT INTO ledger (content, pubkey, signature) VALUES (%s, %s, %s) "
            "RETURNING id, content, pubkey, signature, time",
            (content, pubkey, signature),
        ).fetchone()

    if not request.is_json:
        return redirect(f"/k/{content.split('@')[0]}")


@app.get("/ledger")
def show_ledger():
    colnames = ["id","content","time"]

    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT {', '.join(colnames)} FROM ledger ORDER BY id DESC"
        ).fetchall()

    # tablehead = "\n".join(f"<th>{colname}</th>")
    # for row in rows:

    return render_template("ledger.html", rows=rows, colnames=colnames)