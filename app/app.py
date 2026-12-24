import os
import psycopg
from flask import Flask, jsonify, request, send_from_directory, render_template, redirect
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
import base64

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
    valid_public_keys = []
    try:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT id, content, pubkey, signature, time FROM ledger ORDER BY id ASC"
            ).fetchall()

            full_rows, valid_public_keys = validate_rows(rows)

            vouchings = []
            for row in full_rows:
                if not row[-1]:
                    continue
                if " vouches for " in row[1]:
                    if row[1].split(" vouches for ")[0] == f"{name}@web.jackys.club":
                        vouchings.append(row[1])
                    if row[1].split(" vouches for ")[1] == f"{name}@web.jackys.club":
                        vouchings.append(row[1])
    except Exception as e:
        rows = " "+str(e)
    if f"{name}@web.jackys.club" not in valid_public_keys:
        return render_template("nonexistantpage.html", name=name, publickeylist="")
    return render_template("identitypage.html", name=name, publickeylist="\n\n".join(["-----BEGIN PUBLIC KEY-----\n"+row+"\n-----END PUBLIC KEY-----" for row in valid_public_keys[f"{name}@web.jackys.club"]]), vouchings="\n".join(vouchings))

@app.get("/api/k/<name>")
def page_json(name):
    full_name = f"{name}@web.jackys.club"
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, content, pubkey, signature, time FROM ledger ORDER BY id ASC"
        ).fetchall()

    full_rows, valid_public_keys = validate_rows(rows)
    if full_name not in valid_public_keys:
        return jsonify(error="No such user"), 404

    vouches_for = []
    for row in full_rows:
        if not row[-1]:
            continue
        voucher, separator, vouched = row[1].partition(" vouches for ")
        if separator and voucher == full_name and vouched not in vouches_for:
            vouches_for.append(vouched)

    own_websites = [url for url, categories in categorizations_by_user(full_name).items() if "own_page" in categories]
    return jsonify(name=full_name, vouches_for=vouches_for, own_websites=own_websites)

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
    #
    # if not request.is_json:
    #     return redirect(f"/k/{content.split('@')[0]}")

    return jsonify({"ok": True}), 200

@app.post("/api/ledgerappendseveral")
def add_to_ledger_several():
    data = request.get_json(silent=True) or request.form
    content = [(el or "").strip() for el in data.get("content")]
    pubkey = (data.get("pubkey") or "").strip()
    signature = [(el or "").strip() or None for el in data.get("signature")]
    if not content:
        return jsonify(error="Text cannot be empty"), 400

    with get_conn() as conn:
        for i in range(len(content)):
            row = conn.execute(
                "INSERT INTO ledger (content, pubkey, signature) VALUES (%s, %s, %s) "
                "RETURNING id, content, pubkey, signature, time",
                (content[i], pubkey, signature[i]),
            ).fetchone()

    return jsonify({"ok": True}), 200


def verify_mldsa87(public_key, message, signature):
    pk = serialization.load_der_public_key(public_key)
    try:
        pk.verify(signature, message, None)
        return True
    except InvalidSignature:
        return False

def validate_rows(rows):
    checks_out = []
    full_rows = []
    valid_public_keys = {}
    for row_i,row in enumerate(rows):
        if row[3] is None:
            continue
        valid_signature = verify_mldsa87(base64.b64decode(row[2]),row[1].encode("utf-8"),base64.b64decode(row[3]))
        name = row[1].split(" ")[0]
        if valid_signature:
            if name not in valid_public_keys:
                valid_public_keys[name] = []
                valid_public_keys[name].append(row[2])
            else:
                if row[2] in valid_public_keys[name] and " registers public key " in row[1]:
                    valid_public_keys[name].append(row[1].split(" registers public key ")[1])
        checks_out.append(valid_signature and (row[2] in valid_public_keys[name] if name in valid_public_keys else False))
        full_rows.append([*row,checks_out[-1]])
    return full_rows,valid_public_keys

@app.get("/ledger")
def show_ledger():
    colnames = ["id","content","pubkey","signature","time"]

    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT {', '.join(colnames)} FROM ledger ORDER BY id ASC"
        ).fetchall()

    full_rows, valid_public_keys = validate_rows(rows)

    return render_template("ledger.html", rows=full_rows, colnames=[*colnames,"checks_out"])

@app.get("/mark")
def show_mark():
    return send_from_directory(app.static_folder, "mark.html")

def get_all_users():
    all_users = []
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, content, pubkey, signature, time FROM ledger ORDER BY id ASC"
        ).fetchall()

        full_rows, valid_public_keys = validate_rows(rows)

        for row_i,row in enumerate(full_rows):
            if not row[-1]:
                continue
            row_author = row[1].split(" ")[0]
            all_users.append(row_author)
    return all_users

def get_local_network(origin_user,n):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, content, pubkey, signature, time FROM ledger ORDER BY id ASC"
        ).fetchall()

        full_rows, valid_public_keys = validate_rows(rows)

        vouchings = {}

        for row_i,row in full_rows:
            if not row[-1]:
                continue
            row_author = row[1].split(" ")[0]
            if row_author not in vouchings:
                vouchings[row_author] = []
            if " vouches for " in row[1]:
                vouchings[row_author].append(row[1].split(" vouches for ")[1])

        within_n = []
        if origin_user not in vouchings:
            return []
        within_n.append(origin_user)
        for i in range(n):
            for already_picked in within_n:
                for el in vouchings[already_picked]:
                    if el not in within_n:
                        within_n.append(el)
        return within_n

def categorizations_by_user(name):
    categorizations = {}
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, content, pubkey, signature, time FROM ledger ORDER BY id ASC"
        ).fetchall()

        full_rows, valid_public_keys = validate_rows(rows)

        for row_i,row in enumerate(full_rows):
            if not row[-1]:
                continue
            if " marks " not in row[1]:
                continue
            if row[1].split(" marks ")[0]!=name:
                continue
            url = row[1].split(" marks ")[1].split(" as ")[0]
            categories = row[1].split(" marks ")[1].split(" as ")[1].split(",")
            if categories == ["none"]:
                categories = []
            categorizations[url] = categories
    return categorizations


@app.post("/allusercategorizations")
def get_allusercategorizations():
    all_users = get_all_users()
    by_user = {}
    for user in set(all_users):
        by_user[user] = categorizations_by_user(user)
    return jsonify(by_user)


@app.post("/allvouchers")
def get_allvouchers():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, content, pubkey, signature, time FROM ledger ORDER BY id ASC"
        ).fetchall()

    full_rows, valid_public_keys = validate_rows(rows)

    by_user = {}
    for row in full_rows:
        if not row[-1]:
            continue
        voucher, separator, vouched = row[1].partition(" vouches for ")
        if separator and voucher == row[1].split(" ")[0]:
            by_user.setdefault(voucher, [])
            if vouched not in by_user[voucher]:
                by_user[voucher].append(vouched)
    return jsonify(by_user)


@app.post("/pubkeytoname")
def get_pubkeytoname():
    pubkey_to_name = {}
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, content, pubkey, signature, time FROM ledger ORDER BY id ASC"
        ).fetchall()

        full_rows, valid_public_keys = validate_rows(rows)

        for name in valid_public_keys:
            for pubkey in valid_public_keys[name]:
                pubkey_to_name[pubkey] = name
    return jsonify(pubkey_to_name)