import tkinter as tk
from tkinter import messagebox
import threading
import websocket    # pip install websocket-client
import logging
import time

# -------------------- CONFIGURATION --------------------
WS_URL = "ws://10.42.0.42:8080"  # À adapter à votre adresse WebSocket
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(message)s')

# -------------------- CLASSE DE GESTION WS --------------------
class WSClient:
    def __init__(self, url):
        self.url = url
        self.ws = None
        self._lock = threading.Lock()
        self.connect()

    def connect(self):
        """Établit la connexion WebSocket (bloquant)."""
        try:
            self.ws = websocket.WebSocket()
            self.ws.connect(self.url)
            logging.info(f"WebSocket connecté à {self.url}")
        except Exception as e:
            messagebox.showerror("Erreur WebSocket", f"Impossible de se connecter :\n{e}")
            logging.error("Erreur de connexion WebSocket : %s", e)
            self.ws = None

    def send(self, cmd):
        """Tente d’envoyer une commande. Si la connexion est fermée, on tente de se reconnecter."""
        with self._lock:
            if self.ws is None:
                # Pas encore connecté ou connexion perdue : on tente une reconnexion
                self.connect()
                if self.ws is None:
                    return

            try:
                self.ws.send(cmd)
                logging.info(f"[COMMAND] envoyé → {cmd}")
            except Exception as e:
                logging.warning("Envoi échoué (%s), tentative de reconnexion…", e)
                try:
                    self.ws.close()
                except:
                    pass
                self.ws = None
                # Nouvelle tentative
                self.connect()
                if self.ws:
                    try:
                        self.ws.send(cmd)
                        logging.info(f"[COMMAND] envoyé après reconnexion → {cmd}")
                    except Exception as e2:
                        logging.error("Nouvel échec d’envoi après reconnexion : %s", e2)

    def close(self):
        with self._lock:
            if self.ws:
                try:
                    self.ws.close()
                except:
                    pass
                self.ws = None


# -------------------- INTERFACE TKINTER --------------------
class ManualControlApp:
    def __init__(self, master, ws_client):
        self.master = master
        self.ws = ws_client

        master.title("Contrôle manuel robot via WebSocket")
        master.resizable(False, False)

        # Label d’état de la connexion
        self.status_var = tk.StringVar(value="Connexion WS…")
        self.status_label = tk.Label(master, textvariable=self.status_var, fg="blue")
        self.status_label.grid(row=0, column=0, columnspan=5, pady=(5, 10))

        # Création des boutons
        btn_up = tk.Button(master, text="Up",     width=10, command=lambda: self.send_cmd("Up"))
        btn_down = tk.Button(master, text="Down",   width=10, command=lambda: self.send_cmd("Down"))
        btn_left = tk.Button(master, text="Left",   width=10, command=lambda: self.send_cmd("Left"))
        btn_right= tk.Button(master, text="Right",  width=10, command=lambda: self.send_cmd("Right"))
        btn_stop = tk.Button(master, text="Stop",   width=10, command=lambda: self.send_cmd("Stop"))

        # Placement à l’écran
        btn_up.grid(row=1, column=1, padx=5, pady=5)
        btn_left.grid(row=2, column=0, padx=5, pady=5)
        btn_stop.grid(row=2, column=1, padx=5, pady=5)
        btn_right.grid(row=2, column=2, padx=5, pady=5)
        btn_down.grid(row=3, column=1, padx=5, pady=(5, 10))

        # Mettre à jour régulièrement l’état de la connexion
        self.update_status()

    def send_cmd(self, cmd):
        """Appelé quand un bouton est pressé."""
        self.ws.send(cmd)

    def update_status(self):
        """Met à jour le label d’état toutes les 2 s."""
        # Si la socket existe et est alive, on affiche « Connecté »
        if self.ws.ws:
            try:
                # ws.sock.connected n’existe pas dans websocket-client ; on teste en pingant silencieusement
                self.ws.ws.ping()
                self.status_var.set("WebSocket : connecté ✓")
                self.status_label.config(fg="green")
            except:
                self.status_var.set("WebSocket : déconnecté")
                self.status_label.config(fg="red")
        else:
            self.status_var.set("WebSocket : déconnecté")
            self.status_label.config(fg="red")
        self.master.after(2000, self.update_status)


def main():
    # 1) Création du client WebSocket
    ws_client = WSClient(WS_URL)

    # 2) Création de la fenêtre Tkinter
    root = tk.Tk()
    app = ManualControlApp(root, ws_client)

    # 3) Lancement de la boucle principale Tkinter
    try:
        root.mainloop()
    finally:
        # 4) À la fermeture de la fenêtre, on ferme la WebSocket proprement
        ws_client.close()


if __name__ == "__main__":
    main()
