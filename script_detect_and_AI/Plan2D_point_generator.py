import socket
import cv2
import numpy as np
import struct
import threading
import select
import math
import json

# -------------------- CONFIGURATION --------------------
N_SIDES       = 20
OUTPUT_FILE   = "sides_config.json"
UDP_PORT      = 8080  # même port que votre script de détection

# -------------------- CLASSE FRAME & THREAD --------------------
class Frame:
    def __init__(self, w, h):
        self.mat = np.zeros((h, w, 3), np.uint8)
        self.id = -1

def incomingFrame(frame_img, iframe, frame_id):
    iframe.mat = frame_img.copy()
    iframe.id = frame_id

def gotFullData(data_buffer, iframe, frame_id):
    data = b''.join(data_buffer[i] for i in sorted(data_buffer))
    length = struct.unpack("I", data[:4])[0]
    frame_data = data[4:]
    if len(frame_data) == length:
        img = cv2.imdecode(np.frombuffer(frame_data, np.uint8), 1)
        if img is not None:
            incomingFrame(img, iframe, frame_id)

def captureThread(sock, frame, stopThread, threadRunning):
    MAX_PKT = 1400
    timeout = 0.01
    buf = {}
    cur_id = -1
    threadRunning.set()
    while not stopThread.is_set():
        try:
            r, _, _ = select.select([sock], [], [], timeout)
            if r:
                pkt, _ = sock.recvfrom(MAX_PKT)
                pid, fid = struct.unpack("II", pkt[:8])
                payload = pkt[8:]
                if fid != cur_id:
                    if cur_id != -1:
                        gotFullData(buf, frame, fid)
                    buf.clear()
                    cur_id = fid
                buf[pid] = payload
        except socket.error:
            pass
    threadRunning.clear()

# -------------------- CALIBRATION BAS/HAUT --------------------
def calibrate_sides_tb(frame, n_sides=N_SIDES):
    """
    Pour chaque côté i:
     - cliquez HAUT (y < midy) ou 'n' pour ignorer
     - cliquez BAS  (y >= midy) ou 'n' pour ignorer
    Retourne une liste de paires [[pt_top|None, pt_bot|None], …].
    Chaque pt est [x, y] ou None.
    """
    h, w = frame.shape[:2]
    midy = h // 2
    clone = frame.copy()
    sides = []
    click = {}

    def on_mouse(evt, x, y, flags, param):
        if evt == cv2.EVENT_LBUTTONDOWN:
            click['pt'] = (int(x), int(y))

    cv2.namedWindow("Calibrage Bas/Haut")
    cv2.setMouseCallback("Calibrage Bas/Haut", on_mouse)

    for i in range(n_sides):
        pair = [None, None]

        # Étape HAUT
        click.clear()
        msg = f"Côté {i+1}/{n_sides} → HAUT (y < {midy}) ou 'n' pour passer"
        while True:
            disp = clone.copy()
            cv2.line(disp, (0, midy), (w, midy), (255,255,0), 2)
            cv2.putText(disp, msg, (10,30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
            cv2.imshow("Calibrage Bas/Haut", disp)
            k = cv2.waitKey(1) & 0xFF
            if k == ord('n'):
                break
            if 'pt' in click:
                x, y = click['pt']
                if y < midy:
                    pair[0] = [x, y]
                    cv2.circle(clone, (x,y), 5, (0,255,0), -1)
                    cv2.putText(clone, str(i+1), (x+5,y-5),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)
                    break
                click.clear()

        # Étape BAS
        click.clear()
        msg = f"Côté {i+1}/{n_sides} → BAS (y >= {midy}) ou 'n' pour passer"
        while True:
            disp = clone.copy()
            cv2.line(disp, (0, midy), (w, midy), (255,255,0), 2)
            cv2.putText(disp, msg, (10,30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
            cv2.imshow("Calibrage Bas/Haut", disp)
            k = cv2.waitKey(1) & 0xFF
            if k == ord('n'):
                break
            if 'pt' in click:
                x, y = click['pt']
                if y >= midy:
                    pair[1] = [x, y]
                    cv2.circle(clone, (x,y), 5, (0,0,255), -1)
                    cv2.putText(clone, str(i+1), (x+5,y-5),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,255), 2)
                    break
                click.clear()

        sides.append(pair)

    cv2.destroyWindow("Calibrage Bas/Haut")
    return sides

# -------------------- CALIBRATION VIA FLUX CAMERA --------------------
def main():
    # 1) Ouvre la socket UDP pour recevoir le flux vidéo
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    sock.bind(("", UDP_PORT))

    frame = Frame(100, 100)
    stopT = threading.Event()
    runT  = threading.Event()
    t = threading.Thread(target=captureThread,
                         args=(sock, frame, stopT, runT),
                         daemon=True)
    t.start()

    # 2) Attendre la première image complète
    while frame.id == -1:
        pass

    # On fige la première trame reçue pour la calibration
    first_frame = frame.mat.copy()

    # 3) Faire la calibration « bas/haut » sur cette image
    sides = calibrate_sides_tb(first_frame, n_sides=N_SIDES)

    # 4) Sauvegarder dans un fichier JSON
    with open(OUTPUT_FILE, "w") as f:
        json.dump(sides, f, indent=2)
    print(f"→ Calibration terminée, données enregistrées dans « {OUTPUT_FILE} ».")

    # On arrête le thread et la socket UDP
    stopT.set()
    while runT.is_set():
        pass
    sock.close()

if __name__ == "__main__":
    main()
