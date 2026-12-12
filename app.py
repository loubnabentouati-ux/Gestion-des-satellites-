import json
import sqlite3
from flask import Flask, g, redirect, render_template, request, url_for
 
app = Flask(__name__)
DB = "satellites.db"
 
# (clé, libellé, type, options) — regroupés par section
SAT_SECTIONS = {
    "Satellite et orbite": [
        ("name", "Nom du satellite", "text", None),
        ("norad_id", "Identifiant (NORAD / COSPAR)", "text", None),
        ("orbit_type", "Type d'orbite", "select", ["GEO", "MEO", "LEO"]),
        ("longitude", "Longitude orbitale (° E, pour GEO)", "number", None),
        ("tle1", "TLE ligne 1", "text", None),
        ("tle2", "TLE ligne 2", "text", None),
        ("inclination", "Inclinaison (°)", "number", None),
        ("altitude", "Altitude orbitale (km)", "number", None),
    ],
    "Radiofréquence": [
        ("band", "Bande", "select", ["S", "C", "X", "Ku", "Ka", "UHF", "VHF"]),
        ("uplink_freq", "Fréquence Uplink (GHz)", "number", None),
        ("downlink_freq", "Fréquence Downlink (GHz)", "number", None),
        ("polarization", "Polarisation", "select", ["RHCP", "LHCP", "Horizontale", "Verticale"]),
        ("bandwidth", "Largeur de bande (MHz)", "number", None),
        ("tx_power", "Puissance d'émission (dBW)", "number", None),
        ("eirp", "EIRP (dBW)", "number", None),
        ("sat_antenna_gain", "Gain antenne embarquée (dBi)", "number", None),
        ("freq_stability", "Stabilité / tolérance de fréquence (ppm)", "number", None),
    ],
    "Modulation et codage": [
        ("modulation", "Modulation", "select", ["BPSK", "QPSK", "OQPSK", "8PSK", "16APSK"]),
        ("bit_rate", "Débit binaire (kbps)", "number", None),
        ("symbol_rate", "Débit symbole (ksps)", "number", None),
        ("rolloff", "Facteur de roll-off", "number", None),
        ("fec", "Codage FEC", "text", None),
        ("scrambling", "Scrambling / randomization", "text", None),
        ("frame_length", "Longueur de trame (octets)", "number", None),
        ("asm", "Mot de synchronisation (ASM)", "text", None),
    ],
    "Bilan de liaison": [
        ("eirp_nom", "EIRP nominale (dBW)", "number", None),
        ("eirp_min", "EIRP minimale (dBW)", "number", None),
        ("psd", "Densité spectrale / puissance reçue prévue", "text", None),
        ("ebn0_min", "Eb/N0 minimal requis (dB)", "number", None),
        ("cn_req", "C/N ou C/N0 requis (dB / dBHz)", "text", None),
        ("margin", "Marge de liaison recommandée (dB)", "number", None),
        ("rx_sensitivity", "Sensibilité minimale du récepteur (dBm)", "number", None),
    ],
}
 
 
GS_SECTIONS = {
    "Station sol": [
        ("name", "Nom de la station", "text", None),
        ("latitude", "Latitude (°)", "number", None),
        ("longitude", "Longitude (°)", "number", None),
        ("altitude", "Altitude (m)", "number", None),
    ],
    "Antenne - caractéristiques RF": [
        ("bands", "Bandes supportées (S, C, X, Ku, Ka...)", "text", None),
        ("tx_min", "Émission (Uplink) fréquence min (GHz)", "number", None),
        ("tx_max", "Émission (Uplink) fréquence max (GHz)", "number", None),
        ("rx_min", "Réception (Downlink) fréquence min (GHz)", "number", None),
        ("rx_max", "Réception (Downlink) fréquence max (GHz)", "number", None),
        ("gain_tx", "Gain en émission (dBi)", "number", None),
        ("gain_rx", "Gain en réception (dBi)", "number", None),
        ("polarization", "Polarisation supportée", "select", ["RHCP", "LHCP", "Horizontale", "Verticale", "RHCP + LHCP", "H + V"]),
        ("rf_bandwidth", "Bande passante RF (MHz)", "number", None),
        ("axial_ratio", "Rapport axial (dB)", "number", None),
        ("pattern", "Diagramme de rayonnement (description / fichier)", "text", None),
        ("sidelobes", "Niveau des lobes secondaires (dB)", "number", None),
        ("front_back", "Rapport avant/arrière (dB)", "number", None),
    ],
}
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute(
            "CREATE TABLE IF NOT EXISTS satellites ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, data TEXT NOT NULL)"
        )
        g.db.execute(
            "CREATE TABLE IF NOT EXISTS ground_stations ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, data TEXT NOT NULL)"
        )
    return g.db
 
 
@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()
 
 
@app.route("/")
def index():
    rows = get_db().execute("SELECT * FROM satellites ORDER BY id DESC").fetchall()
    sats = [type("S", (), {"id": r["id"], "name": r["name"], "d": json.loads(r["data"])}) for r in rows]
    rows = get_db().execute("SELECT * FROM ground_stations ORDER BY id DESC").fetchall()
    stations = [type("G", (), {"id": r["id"], "name": r["name"], "d": json.loads(r["data"])}) for r in rows]
    return render_template("index.html", sats=sats, sections=SAT_SECTIONS,
                                  stations=stations, gs_sections=GS_SECTIONS)
 
 
@app.route("/satellites/add", methods=["POST"])
def add_satellite():
    data = {k: request.form.get(k, "").strip()
            for fields in SAT_SECTIONS.values() for k, *_ in fields}
    db = get_db()
    db.execute("INSERT INTO satellites (name, data) VALUES (?, ?)",
               (data["name"], json.dumps(data)))
    db.commit()
    return redirect(url_for("index"))
 
 
@app.route("/satellites/<int:sid>/delete", methods=["POST"])
def delete_satellite(sid):
    db = get_db()
    db.execute("DELETE FROM satellites WHERE id = ?", (sid,))
    db.commit()
    return redirect(url_for("index"))
 
 
@app.route("/stations/add", methods=["POST"])
def add_station():
    data = {k: request.form.get(k, "").strip()
            for fields in GS_SECTIONS.values() for k, *_ in fields}
    db = get_db()
    db.execute("INSERT INTO ground_stations (name, data) VALUES (?, ?)",
               (data["name"], json.dumps(data)))
    db.commit()
    return redirect(url_for("index"))
 
 
@app.route("/stations/<int:gid>/delete", methods=["POST"])
def delete_station(gid):
    db = get_db()
    db.execute("DELETE FROM ground_stations WHERE id = ?", (gid,))
    db.commit()
    return redirect(url_for("index"))
 
 
if __name__ == "__main__":
    app.run(debug=True)
 
