import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

# ======================
# DATABASE
# ======================
conn = sqlite3.connect("taekwondo.db")
cur = conn.cursor()

cur.executescript("""
CREATE TABLE IF NOT EXISTS Groupe(
    id_groupe INTEGER PRIMARY KEY AUTOINCREMENT,
    age_min INTEGER,
    age_max INTEGER
);

CREATE TABLE IF NOT EXISTS Coach(
    id_coach INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT,
    telephone TEXT
);

CREATE TABLE IF NOT EXISTS Groupe_Coach(
    id_groupe INTEGER,
    id_coach INTEGER,
    PRIMARY KEY (id_groupe, id_coach)
);

CREATE TABLE IF NOT EXISTS Athlete(
    id_athlete INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT, prenom TEXT, date_naissance TEXT,
    sexe TEXT, telephone TEXT, ceinture TEXT,
    actif INTEGER, id_groupe INTEGER
);

CREATE TABLE IF NOT EXISTS Abonnement(
    id_abonnement INTEGER PRIMARY KEY AUTOINCREMENT,
    date_debut TEXT, date_fin TEXT, id_athlete INTEGER
);

CREATE TABLE IF NOT EXISTS Paiement(
    id_paiement INTEGER PRIMARY KEY AUTOINCREMENT,
    montant REAL, date_paiement TEXT, id_abonnement INTEGER
);
""")
conn.commit()

# ======================
# WINDOW
# ======================
root = tk.Tk()
root.title("Gestion Salle Taekwondo")
root.geometry("1050x600")

# ======================
# HEADER (TOTAL)
# ======================
header = tk.Frame(root, pady=5)
header.pack(fill="x")

total_label = tk.Label(header, font=("Arial", 14, "bold"))
total_label.pack()

def update_total():
    cur.execute("""
        SELECT COALESCE(SUM(montant),0)
        FROM Paiement
        WHERE strftime('%Y-%m', date_paiement) = strftime('%Y-%m', 'now')
    """)
    total = cur.fetchone()[0]
    total_label.config(text=f"💰 Total du mois : {total} MAD")

# ======================
# LAYOUT
# ======================
left = tk.Frame(root, padx=10)
left.pack(side="left", fill="y")

center = tk.Frame(root)
center.pack(side="left", expand=True, fill="both")

bottom = tk.Frame(root, padx=10)
bottom.pack(side="bottom", fill="x")

# ======================
# GROUPES
# ======================
tk.Label(left, text="Groupes", font=("Arial", 11, "bold")).pack()

group_list = tk.Listbox(left, height=8)
group_list.pack()

def load_groups():
    group_list.delete(0, tk.END)
    cur.execute("SELECT * FROM Groupe")
    for g in cur.fetchall():
        group_list.insert(tk.END, f"{g[0]} | {g[1]}-{g[2]} ans")

def add_group():
    age_min = simple_input("Âge minimum")
    age_max = simple_input("Âge maximum")
    if age_min and age_max:
        cur.execute("INSERT INTO Groupe VALUES(NULL,?,?)", (age_min, age_max))
        conn.commit()
        load_groups()

def delete_group():
    if not group_list.curselection(): return
    gid = int(group_list.get(group_list.curselection()).split("|")[0])
    if messagebox.askyesno("Confirmation","Supprimer ce groupe ?"):
        cur.execute("DELETE FROM Groupe WHERE id_groupe=?", (gid,))
        conn.commit()
        load_groups()

tk.Button(left, text="+ Groupe", command=add_group).pack(fill="x")
tk.Button(left, text="Supprimer groupe", command=delete_group).pack(fill="x")
# ======================
# COACHS
# ======================
tk.Label(left, text="Coachs", font=("Arial", 11, "bold")).pack(pady=(10,0))

coach_list = tk.Listbox(left, height=6)
coach_list.pack()

def load_coachs():
    coach_list.delete(0, tk.END)
    cur.execute("SELECT id_coach, nom FROM Coach")
    for c in cur.fetchall():
        # Récupérer les groupes associés
        cur.execute("""
            SELECT id_groupe FROM Groupe_Coach WHERE id_coach=?
        """, (c[0],))
        groupes = [str(g[0]) for g in cur.fetchall()]
        coach_list.insert(tk.END, f"{c[0]} | {c[1]} | Groupes: {', '.join(groupes)}")

def add_coach():
    nom = simple_input("Nom du coach")
    if not nom:
        return

    # Ajouter le coach dans la table Coach
    cur.execute("INSERT INTO Coach (nom, telephone) VALUES (?, ?)", (nom, ""))
    conn.commit()

    # Récupérer l'id du coach ajouté
    cur.execute("SELECT id_coach FROM Coach WHERE nom=? ORDER BY id_coach DESC LIMIT 1", (nom,))
    coach_id = cur.fetchone()[0]

    # Choisir les groupes que le coach va encadrer
    cur.execute("SELECT * FROM Groupe")
    groupes = cur.fetchall()
    if not groupes:
        messagebox.showinfo("Info", "Aucun groupe disponible pour associer le coach.")
        load_coachs()
        return

    # Fenêtre pour associer les groupes
    sel_win = tk.Toplevel(root)
    sel_win.title("Associer le coach aux groupes")
    tk.Label(sel_win, text="Sélectionnez les groupes :").pack(pady=5)

    lb = tk.Listbox(sel_win, selectmode="multiple")
    for g in groupes:
        lb.insert(tk.END, f"{g[0]} | {g[1]}-{g[2]} ans")
    lb.pack(padx=10, pady=10)

    def associer():
        selections = lb.curselection()
        for i in selections:
            gid = groupes[i][0]
            try:
                cur.execute("INSERT INTO Groupe_Coach (id_groupe, id_coach) VALUES (?, ?)", (gid, coach_id))
            except:
                pass  # ignore duplicate
        conn.commit()
        sel_win.destroy()
        load_coachs()

    tk.Button(sel_win, text="Associer", command=associer).pack(pady=5)

def delete_coach():
    if not coach_list.curselection(): return
    cid = int(coach_list.get(coach_list.curselection()).split("|")[0])
    if messagebox.askyesno("Confirmation","Supprimer ce coach ?"):
        cur.execute("DELETE FROM Coach WHERE id_coach=?", (cid,))
        conn.commit()
        load_coachs()

tk.Button(left, text="+ Coach", command=add_coach).pack(fill="x")
tk.Button(left, text="Supprimer Coach", command=delete_coach).pack(fill="x")

# ======================
# ATHLETES
# ======================
cols = ("ID","Nom","Prénom","Ceinture")
athletes = ttk.Treeview(center, columns=cols, show="headings", height=10)
for c in cols:
    athletes.heading(c, text=c)
athletes.pack(expand=True, fill="both")

def load_athletes(event=None):
    athletes.delete(*athletes.get_children())
    if not group_list.curselection(): return
    gid = int(group_list.get(group_list.curselection()).split("|")[0])
    cur.execute("SELECT id_athlete, nom, prenom, ceinture FROM Athlete WHERE id_groupe=?", (gid,))
    for a in cur.fetchall():
        athletes.insert("", tk.END, values=a)

group_list.bind("<<ListboxSelect>>", load_athletes)

def add_athlete():
    if not group_list.curselection():
        messagebox.showerror("Erreur", "Sélectionnez d'abord un groupe.")
        return

    gid = int(group_list.get(group_list.curselection()).split("|")[0])

    # Récupérer les limites d'âge du groupe
    cur.execute("SELECT age_min, age_max FROM Groupe WHERE id_groupe=?", (gid,))
    groupe = cur.fetchone()
    if not groupe:
        messagebox.showerror("Erreur", "Groupe invalide.")
        return
    age_min, age_max = groupe

    # Saisie des infos
    nom = simple_input("Nom")
    prenom = simple_input("Prénom")
    date_naissance_str = simple_input("Date de naissance (YYYY-MM-DD)")
    sexe = simple_input("Sexe (M/F)")
    telephone = simple_input("Téléphone")
    ceinture = simple_input("Ceinture")

    # Vérifier que tous les champs obligatoires sont remplis
    if not (nom and prenom and date_naissance_str):
        messagebox.showerror("Erreur", "Nom, prénom et date de naissance sont obligatoires.")
        return

    # Calcul de l'âge
    try:
        annee, mois, jour = map(int, date_naissance_str.split("-"))
        date_naissance = date(annee, mois, jour)
        today = date.today()
        age = today.year - date_naissance.year - ((today.month, today.day) < (date_naissance.month, date_naissance.day))
    except Exception:
        messagebox.showerror("Erreur", "Date de naissance invalide. Utilisez le format YYYY-MM-DD.")
        return

    # Vérification de l'âge selon le groupe
    if age < age_min or age > age_max:
        messagebox.showerror("Erreur d'âge", f"L'âge ({age} ans) n'est pas compatible avec ce groupe ({age_min}-{age_max} ans).")
        return

    # Insertion dans la base
    try:
        cur.execute("""
            INSERT INTO Athlete (nom, prenom, date_naissance, sexe, telephone, ceinture, actif, id_groupe)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
        """, (nom, prenom, date_naissance_str, sexe, telephone, ceinture, gid))
        conn.commit()
        load_athletes()
        update_total()
        messagebox.showinfo("Succès", f"Athlète {nom} {prenom} ajouté avec succès !")
    except Exception as e:
        messagebox.showerror("Erreur", f"Impossible d'ajouter l'athlète.\n{str(e)}")

def delete_athlete():
    sel = athletes.focus()
    if not sel: return
    aid = athletes.item(sel)["values"][0]
    if messagebox.askyesno("Confirmation","Supprimer cet athlète ?"):
        cur.execute("DELETE FROM Paiement WHERE id_abonnement IN (SELECT id_abonnement FROM Abonnement WHERE id_athlete=?)",(aid,))
        cur.execute("DELETE FROM Abonnement WHERE id_athlete=?", (aid,))
        cur.execute("DELETE FROM Athlete WHERE id_athlete=?", (aid,))
        conn.commit()
        load_athletes()
        update_total()

tk.Button(center, text="+ Athlète", command=add_athlete).pack(pady=5)
tk.Button(center, text="Supprimer Athlète", command=delete_athlete).pack(pady=5)
# ======================
# DETAILS & PAIEMENTS
# ======================
info_label = tk.Label(bottom, anchor="w")
info_label.pack(fill="x")

payments = ttk.Treeview(bottom, columns=("ID","Montant","Date"), show="headings", height=4)
for c in ("ID","Montant","Date"):
    payments.heading(c, text=c)
payments.pack(fill="x")

def load_details(event):
    payments.delete(*payments.get_children())
    sel = athletes.focus()
    if not sel: return
    aid = athletes.item(sel)["values"][0]

    cur.execute("SELECT nom, prenom, telephone FROM Athlete WHERE id_athlete=?", (aid,))
    a = cur.fetchone()
    info_label.config(text=f"{a[0]} {a[1]} | Tel: {a[2]}")

    cur.execute("SELECT id_abonnement FROM Abonnement WHERE id_athlete=?", (aid,))
    ab = cur.fetchone()
    if not ab:
        cur.execute("INSERT INTO Abonnement VALUES(NULL,?,?,?)", (date.today(), date.today(), aid))
        conn.commit()
        ab = (cur.lastrowid,)

    cur.execute("SELECT id_paiement, montant, date_paiement FROM Paiement WHERE id_abonnement=?", (ab[0],))
    for p in cur.fetchall():
        payments.insert("", tk.END, values=p)

athletes.bind("<<TreeviewSelect>>", load_details)

def add_payment():
    sel = athletes.focus()
    if not sel: return
    aid = athletes.item(sel)["values"][0]
    cur.execute("SELECT id_abonnement FROM Abonnement WHERE id_athlete=?", (aid,))
    ab = cur.fetchone()
    cur.execute("INSERT INTO Paiement VALUES(NULL,?,?,?)", (100, date.today(), ab[0]))
    conn.commit()
    load_details(None)
    update_total()

def delete_payment():
    sel = payments.focus()
    if not sel: return
    pid = payments.item(sel)["values"][0]
    if messagebox.askyesno("Confirmation","Supprimer paiement ?"):
        cur.execute("DELETE FROM Paiement WHERE id_paiement=?", (pid,))
        conn.commit()
        load_details(None)
        update_total()

tk.Button(bottom, text="+ Paiement (100)", command=add_payment).pack(side="left", padx=5)
tk.Button(bottom, text="Supprimer Paiement", command=delete_payment).pack(side="left")

# ======================
# UTILS
# ======================
def simple_input(title):
    win = tk.Toplevel(root)
    win.title(title)
    e = tk.Entry(win)
    e.pack(padx=10, pady=10)
    res = []
    tk.Button(win, text="OK", command=lambda:(res.append(e.get()), win.destroy())).pack()
    win.wait_window()
    return res[0] if res else None

# ======================
# INIT
# ======================
load_groups()
load_coachs()
update_total()

root.mainloop()
conn.close()