import socket
import cv2
import cv2.aruco as aruco
import numpy as np
import struct
import threading
import select
import math
import json
import websocket    # pip install websocket-client
import logging
import _thread
import time


phase = "SEARCHING"

# en tête de fichier, après vos imports
robot_tracker = None       # l’objet Tracker CSRT
tracking_active = False    # True si on est en mode “tracker”
last_robot_bbox = None     # dernière bounding-box connue pour initier le tracker
last_robot_pos = None      # dernière position (x,y) connue



deposit_point = (450, 150)



# -------------------- CONFIGURATION --------------------
MIN_AREA              = 10
MAX_AREA              = 80
MIN_RADIUS            = 1
MAX_RADIUS            = 8
CIRCULARITY_THRESHOLD = 0.70  # renforcé pour n’accepter que les contours très ronds
KERNEL_SIZE           = 1

LOWER_RED1  = np.array([0,100,100])
UPPER_RED1  = np.array([10,255,255])
LOWER_RED2  = np.array([160,100,100])
UPPER_RED2  = np.array([179,255,255])
LOWER_BLUE  = np.array([100,150,0])
UPPER_BLUE  = np.array([140,255,255])

PERSISTENCE_THRESHOLD = 3
MATCH_DISTANCE        = 20
MAX_FRAMES_MISSING    = 20

# -------------------- ARUCO --------------------
# aruco_dict       = aruco.getPredefinedDictionary(aruco.DICT_6X6_250)
# parameters       = aruco.DetectorParameters()
ROBOT_MARKER_IDS = [30, 20]  # IDs des deux robots à détecter

# -------------------- ARUCO --------------------
aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_6X6_250)
parameters = aruco.DetectorParameters()

# Copier-coller ces lignes (valeurs validées en test) :
parameters.adaptiveThreshWinSizeMin     = 3
parameters.adaptiveThreshWinSizeMax     = 30
parameters.adaptiveThreshWinSizeStep    = 10
parameters.adaptiveThreshConstant       = 7

parameters.cornerRefinementMethod       = aruco.CORNER_REFINE_SUBPIX
parameters.cornerRefinementWinSize      = 3
parameters.cornerRefinementMaxIterations= 50

parameters.minMarkerPerimeterRate       = 0.003
parameters.maxMarkerPerimeterRate       = 2.0
parameters.minCornerDistanceRate        = 0.05

parameters.perspectiveRemovePixelPerCell = 1
parameters.perspectiveRemoveIgnoredMarginPerCell = 0.1

# -------------------- ÉTAT GLOBAL --------------------
tracked_red_detections   = []
tracked_blue_detections  = []
robots_pos               = {}  # { id_robot: (x_pixel, y_pixel) }
robots_orientation       = {}  # { id_robot: angle_de_rotation_en_degrés }
last_robot_pos           = None

# -------------------- CLASSE FRAME & THREAD --------------------
class Frame:
    def __init__(self, w, h):
        self.mat = np.zeros((h, w, 3), np.uint8)
        self.id  = -1

def incomingFrame(frame_img, iframe, frame_id):
    iframe.mat = frame_img.copy()
    iframe.id  = frame_id

def gotFullData(data_buffer, iframe, frame_id):
    data       = b''.join(data_buffer[i] for i in sorted(data_buffer))
    length     = struct.unpack("I", data[:4])[0]
    frame_data = data[4:]
    if len(frame_data) == length:
        img = cv2.imdecode(np.frombuffer(frame_data, np.uint8), 1)
        if img is not None:
            incomingFrame(img, iframe, frame_id)

def captureThread(sock, frame, stopThread, threadRunning):
    MAX_PKT = 1400
    timeout = 0.01
    buf     = {}
    cur_id  = -1
    threadRunning.set()
    while not stopThread.is_set():
        try:
            r, _, _ = select.select([sock], [], [], timeout)
            if r:
                pkt, _   = sock.recvfrom(MAX_PKT)
                pid, fid = struct.unpack("II", pkt[:8])
                payload  = pkt[8:]
                if fid != cur_id:
                    if cur_id != -1:
                        gotFullData(buf, frame, fid)
                    buf.clear()
                    cur_id = fid
                buf[pid] = payload
        except socket.error:
            pass
    threadRunning.clear()

# -------------------- HOMOGRAPHIES BAS/HAUT --------------------
def make_homographies_tb(sides, R_monde=250, C_monde=(300,300)):
    n = len(sides)
    # Coordonnées "monde" autour d'un cercle
    world = []
    for i in range(n):
        ang = math.radians(90 - i*(360/n))
        wx  = C_monde[0] + R_monde * math.cos(ang)
        wy  = C_monde[1] - R_monde * math.sin(ang)
        world.append([wx, wy])
    world = np.array(world, np.float32)

    top_src = np.array([p[0] for p in sides if p[0] is not None], np.float32)
    top_dst = np.array([world[i] for i,p in enumerate(sides) if p[0] is not None], np.float32)

    bot_src = np.array([p[1] for p in sides if p[1] is not None], np.float32)
    bot_dst = np.array([world[i] for i,p in enumerate(sides) if p[1] is not None], np.float32)

    H_top = cv2.findHomography(top_src, top_dst, cv2.RANSAC)[0] if len(top_src) >= 4 else None
    H_bot = cv2.findHomography(bot_src, bot_dst, cv2.RANSAC)[0] if len(bot_src) >= 4 else None

    return H_top, H_bot

# -------------------- UTILITAIRES --------------------
def get_plan_coordinates(pt, H):
    """
    Projette un point pixel (x_px, y_px) via H,
    retourne (x_plan, y_plan) en float.
    """
    v = np.array([[pt[0]],[pt[1]],[1.]], np.float32)
    w = H @ v
    w /= w[2,0]
    return (w[0,0], w[1,0])

def interpolate_point(pt, H_top, H_bot, midy):
    """
    Interpolation linéaire pour une balle entre H_top et H_bot selon y_px.
    Si y_px < midy, H_top est favorisée, sinon H_bot.
    Retourne (x_plan, y_plan) en int, ou None si aucune homographie valide.
    """
    x_px, y_px = pt
    # Poids pour H_top : 1 quand y_px = 0, 0 quand y_px = midy
    w_top = (midy - y_px) / float(midy)
    w_top = max(0.0, min(1.0, w_top))
    w_bot = 1.0 - w_top

    p_top = None
    p_bot = None
    if H_top is not None:
        xt, yt = get_plan_coordinates(pt, H_top)
        p_top = (xt, yt)
    if H_bot is not None:
        xb, yb = get_plan_coordinates(pt, H_bot)
        p_bot = (xb, yb)

    if p_top is None and p_bot is None:
        return None
    if p_top is None:
        return (int(round(p_bot[0])), int(round(p_bot[1])))
    if p_bot is None:
        return (int(round(p_top[0])), int(round(p_top[1])))

    x_interp = w_top * p_top[0] + w_bot * p_bot[0]
    y_interp = w_top * p_top[1] + w_bot * p_bot[1]
    return (int(round(x_interp)), int(round(y_interp)))

def draw_plan(plan, robot_pts, red_pts, blue_pts):
    """
    Dessine sur le `plan` 2D :
    - robot_pts : liste de (id_robot, (x_plan, y_plan))
      * ID 1 → cercle vert + "R1"
      * ID 2 → cercle jaune + "R2"
    - red_pts, blue_pts : listes de (x_plan, y_plan) en rouge/bleu
    """
    for (rid, p) in robot_pts:
        if p is None:
            continue
        color = (0,255,0) if rid == 30 else (0,255,255)
        cv2.circle(plan, p, 10, color, -1)
        cv2.putText(plan, f"R{rid}", (p[0]+12, p[1]+5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    for p in red_pts:
        if p is not None:
            cv2.circle(plan, p, 8, (0,0,255), -1)
    for p in blue_pts:
        if p is not None:
            cv2.circle(plan, p, 8, (255,0,0), -1)
    return plan

# -------------------- DÉTECTION DU ROBOT (ArUco) --------------------
def detect_robot_aruco(image):
    """
    Détecte tous les marqueurs ArUco. Si l'ID est 1 ou 2, on enregistre
    robots_pos[id] = (x_pixel, y_pixel), et calcule l’orientation en degrés
    par rapport au premier coin (coin[0]) du marqueur.
    Affiche "R1"/"R2" et une flèche d’orientation sur l'image.
    """
    global robots_pos, robots_orientation
    
    corners, ids, _ = aruco.detectMarkers(image, aruco_dict, parameters=parameters)
    if ids is not None:
        aruco.drawDetectedMarkers(image, corners, ids)
        for i, m in enumerate(ids):
            rid = int(m[0])
            if rid in ROBOT_MARKER_IDS:
                pts = corners[i][0]  # 4 coins (x,y)
                cx, cy = int(pts[:,0].mean()), int(pts[:,1].mean())
                robots_pos[rid] = (cx, cy)

                # Orientation : prendre le vecteur centre → coin[0]
                vx = pts[0,0] - cx
                vy = pts[0,1] - cy
                angle = math.degrees(math.atan2(vy, vx))
                angle = (angle + 40) % 360 
                robots_orientation[rid] = angle

                # Affichage du marqueur et de l’étiquette
                color_txt = (0,255,0) if rid == 30 else (0,255,255)
                cv2.putText(image, f"R{rid}", (cx + 10, cy + 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color_txt, 2)

                # Dessiner une flèche d’orientation sur le flux caméra
                length = 40
                ex = int(cx + length * math.cos(math.radians(angle)))
                ey = int(cy + length * math.sin(math.radians(angle)))
                cv2.arrowedLine(image, (cx, cy), (ex, ey), color_txt, 2, tipLength=0.3)

    return image

# -------------------- SUIVI DES BALLES --------------------
def update_tracked_detections(cand, tracked, md, mf):
    for d in tracked:
        d['matched'] = False
    for c in cand:
        found = False
        for d in tracked:
            if math.hypot(d['x'] - c['x'], d['y'] - c['y']) < md:
                d['x']      = (d['x']*d['count'] + c['x'])/(d['count']+1)
                d['y']      = (d['y']*d['count'] + c['y'])/(d['count']+1)
                d['radius'] = c['radius']
                d['count'] += 1
                d['miss']   = 0
                d['matched'] = True
                found = True
                break
        if not found:
            n = c.copy()
            n.update({'count':1, 'miss':0, 'matched':True})
            tracked.append(n)
    out = []
    for d in tracked:
        if not d['matched']:
            d['miss'] += 1
        if d['miss'] <= mf:
            out.append(d)
    return out

# -------------------- DÉTECTION ET DESSIN DES BALLES --------------------
def detect_and_draw_balls(image):
    global tracked_red_detections, tracked_blue_detections
    red_pos, blue_pos = [], []
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # Masques rouge et bleu
    m1       = cv2.inRange(hsv, LOWER_RED1, UPPER_RED1)
    m2       = cv2.inRange(hsv, LOWER_RED2, UPPER_RED2)
    mask_red = cv2.morphologyEx(cv2.bitwise_or(m1, m2),
                                cv2.MORPH_OPEN,
                                np.ones((KERNEL_SIZE,)*2, np.uint8))
    mask_blue = cv2.morphologyEx(cv2.inRange(hsv, LOWER_BLUE, UPPER_BLUE),
                                 cv2.MORPH_OPEN,
                                 np.ones((KERNEL_SIZE,)*2, np.uint8))

    # Contours
    cr = cv2.findContours(mask_red,  cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cb = cv2.findContours(mask_blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours_red  = cr[0] if len(cr) == 2 else cr[1]
    contours_blue = cb[0] if len(cb) == 2 else cb[1]

    # Candidats rouges
    cand_r = []
    for cnt in contours_red:
        a = cv2.contourArea(cnt)
        if MIN_AREA < a < MAX_AREA:
            p = cv2.arcLength(cnt, True)
            circ = (4 * math.pi * a / (p*p)) if p > 0 else 0
            if circ >= CIRCULARITY_THRESHOLD:
                (x, y), r = cv2.minEnclosingCircle(cnt)
                if MIN_RADIUS < r < MAX_RADIUS:
                    # On stocke aussi la circularité et le radius pour affichage
                    cand_r.append({"x": x, "y": y, "radius": r, "circ": circ})

    # Candidats bleus (inchangé)
    cand_b = []
    for cnt in contours_blue:
        a = cv2.contourArea(cnt)
        if MIN_AREA < a < MAX_AREA:
            p = cv2.arcLength(cnt, True)
            circ = (4 * math.pi * a / (p*p)) if p > 0 else 0
            if circ >= CIRCULARITY_THRESHOLD:
                (x, y), r = cv2.minEnclosingCircle(cnt)
                if MIN_RADIUS < r < MAX_RADIUS:
                    cand_b.append({"x": x, "y": y, "radius": r})

    # Mise à jour du suivi
    tracked_red_detections  = update_tracked_detections(cand_r, tracked_red_detections,
                                                       MATCH_DISTANCE, MAX_FRAMES_MISSING)
    tracked_blue_detections = update_tracked_detections(cand_b, tracked_blue_detections,
                                                       MATCH_DISTANCE, MAX_FRAMES_MISSING)

    # Affichage et collecte des balles rouges (avec circularité et radius)
    for d in tracked_red_detections:
        if d['count'] >= PERSISTENCE_THRESHOLD:
            x, y, r = int(d['x']), int(d['y']), int(d['radius'])
            circ = d.get('circ', 0.0)  # récupère la circularité stockée plus tôt
            # Dessiner le cercle autour de la balle
            cv2.circle(image, (x, y), r, (0,0,255), 2)
            # Afficher “Red” + valeur de la circularité + radius
            txt = f"R{r:.1f} C{circ:.2f}"
            cv2.putText(image, txt, (x - r, y - r - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 1)
            red_pos.append((d['x'], d['y']))

    # Affichage des balles bleues (inchangé)
    for d in tracked_blue_detections:
        if d['count'] >= PERSISTENCE_THRESHOLD:
            x, y, r = int(d['x']), int(d['y']), int(d['radius'])
            cv2.circle(image, (x, y), r, (255,0,0), 2)
            cv2.putText(image, "Blue", (x - r, y - r),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)
            blue_pos.append((d['x'], d['y']))

    return image, red_pos, blue_pos

# -------------------- CALCUL DE LA DIRECTION (flux vidéo) --------------------
def compute_direction(robot_pos, ball_pos):
    dx = ball_pos[0] - robot_pos[0]
    dy = ball_pos[1] - robot_pos[1]
    ang = math.degrees(math.atan2(dy, dx))
    return ang, (dx, dy)

def draw_direction(image, robot_pos, ang, _):
    L  = 50
    ex = int(robot_pos[0] + L * math.cos(math.radians(ang)))
    ey = int(robot_pos[1] + L * math.sin(math.radians(ang)))
    cv2.arrowedLine(image, robot_pos, (ex, ey), (0,255,255), 3)
    cv2.putText(image, f"{ang:.1f}°", (robot_pos[0] + 10, robot_pos[1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)
    return image

def receive_ws(ws):
    """
    Boucle infinie qui attend les messages entrants sur la WebSocket.
    Chaque message reçu est traité ici.
    """
    global phase

    while True:
        try:
            msg = ws.recv()   # Bloque jusqu’à la réception d’un message
            if msg is None:
                print("[WS] Connexion fermée par le serveur.")
                break

            print(f"[WS reçu] {msg}")

            # Si le message WS est exactement la chaîne "True", on change de phase :
            if msg == "CONFIRMED" and phase == "SEARCHING":
                # On vient de prendre une balle → on ferme la pince et on passe en “DELIVERING”
                logging.info("DELIVERING")
                phase = "DELIVERING"
                ws.send("SHOOT")  # Fermer la pince
                # NOTE : on passe tout de suite en CARRYING, puis dans la boucle vidéo 
                #        on basculera vers DELIVERING dès qu’on aura confirmé la pince fermée.
            # Vous pouvez aussi prévoir d’autres messages venant de la WS, par ex. "cancel", etc.

        except Exception as e:
            print(f"[WS] Erreur en lecture : {e}")
            break

# -------------------- MAIN --------------------
def main():
    global tracked_red_detections, tracked_blue_detections, robots_pos, robots_orientation
    global robot_tracker, tracking_active, last_robot_bbox, last_robot_pos

    # 1) Charger la configuration préalablement enregistrée
    with open("sides_config.json", "r") as f:
        sides = json.load(f)
    H_top, H_bot = make_homographies_tb(sides, R_monde=250, C_monde=(300,300))

    # 1.bis) Charger le masque (en niveaux de gris), puis en binaire
    mask_img = cv2.imread("capture1.jpg", cv2.IMREAD_GRAYSCALE)
    _, mask_bin = cv2.threshold(mask_img,  127, 255, cv2.THRESH_BINARY)

        # 1.ter) Initialiser la WebSocket (et logger)
    WS_URL = "ws://10.42.0.42:8081"  # adapter si besoin
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(message)s')
    ws = websocket.WebSocket()
    ws.connect(WS_URL)
    logging.info(f"WebSocket connecté à {WS_URL}")
    last_command = None

    # Démarrage d’un thread dédié à la réception (non bloquant)
    _thread.start_new_thread(receive_ws, (ws,))




    # 2) Socket & thread de réception UDP
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    sock.bind(("", 8080))
    frame = Frame(100, 100)
    stopT = threading.Event()
    runT  = threading.Event()
    t = threading.Thread(target=captureThread,
                         args=(sock, frame, stopT, runT), daemon=True)
    t.start()

    # 3) Attendre la première frame
    while frame.id == -1:
        pass

    # 4) Boucle principale
    while True:
        raw = frame.mat.copy()
        img = cv2.bitwise_and(raw, raw, mask=mask_bin)

        # 4.a) Détection des balles et robots ArUco
        img, red_balls, blue_balls = detect_and_draw_balls(img)
        # 4.a) détection ArUco
        img_aruco = detect_robot_aruco(img)
        aruco_found = 30 in robots_pos

        if aruco_found:
            # on a retrouvé le marqueur → on désactive le tracker
            if tracking_active:
                robot_tracker = None
                tracking_active = False
            # on met à jour last_robot_pos pour pouvoir ré-init le tracker plus tard
            last_robot_pos = robots_pos[30]
        else:
            # ARUCO perdu
            if not tracking_active and last_robot_pos is not None:
                # on crée une bbox autour de last_robot_pos pour initier le tracker
                x, y = map(int, last_robot_pos)
                w = h = 50  # taille de la fenêtre de tracking (à ajuster)
                last_robot_bbox = (x - w//2, y - h//2, w, h)
                robot_tracker = cv2.TrackerCSRT_create()
                tracking_active = robot_tracker.init(raw, last_robot_bbox)
            
            if tracking_active:
                ok, bbox = robot_tracker.update(raw)
                if ok:
                    # bbox = (x, y, w, h)
                    cx = bbox[0] + bbox[2]/2
                    cy = bbox[1] + bbox[3]/2
                    # mise à jour position
                    robots_pos[30] = (cx, cy)
                    # orientation estimée par le mouvement
                    if last_robot_pos is not None:
                        dx = cx - last_robot_pos[0]
                        dy = cy - last_robot_pos[1]
                        angle = math.degrees(math.atan2(dy, dx))
                        robots_orientation[1] = angle % 360
                    last_robot_pos = (cx, cy)
                else:
                    # tracker perdu → on repasse en mode ArUco-only
                    robot_tracker = None
                    tracking_active = False


        # 4.b) GESTION DE LA PHASE (SEARCHING → CARRYING → DELIVERING → retour à SEARCHING)
        if 30 in robots_pos and robots_pos[30] is not None and 30 in robots_orientation:
            rpx       = robots_pos[30]
            robot_ang = robots_orientation[30]
            command   = "Stop"
            global phase

            if phase == "SEARCHING":
                # Phase normale → on cherche la balle comme avant
                if red_balls or blue_balls:
                    all_b = red_balls + blue_balls
                    dists = [math.hypot(b[0] - rpx[0], b[1] - rpx[1]) for b in all_b]
                    if dists:
                        i_min       = dists.index(min(dists))
                        ang_to_ball, _ = compute_direction(rpx, all_b[i_min])
                        img = draw_direction(img, (int(rpx[0]), int(rpx[1])), ang_to_ball, None)

                        diff = robot_ang - ang_to_ball
                        diff = (diff + 180) % 360 - 180

                        if abs(diff) < 30:
                            command = "Up"
                        elif 30 <= diff < 50:
                            command = "Left"
                        elif -50 < diff <= -30:
                            command = "Right"
                        else:
                            # balle derrière → on fait simplement tourner dans le sens moindre
                            if diff > 0:
                                command = "Left"
                            else:
                                command = "Right"
                else:
                    command = "Stop"

                # (On n’envoie pas de commande de déplacement immédiatement ici,
                #  on attend la boucle suivante pour diriger vers le point de dépôt)
            elif phase == "DELIVERING":
                # Phase DELIVERY : reculer 1 s, s'arrêter, ouvrir la pince
                ws.send("Down")
                logging.info("[WS Envoyé] Down (reculer)")
                time.sleep(1)
                ws.send("Stop")
                logging.info("[WS Envoyé] Stop")
                ws.send("OPEN")
                logging.info("[WS Envoyé] OPEN (ouverture de la pince)")
                # on revient à la recherche
                phase = "SEARCHING"
                command = "Stop"
                # cy = rpx[1]
                # h_img = img.shape[0]
                # midy  = h_img // 2
                # if cy < midy and H_top is not None:
                #     x_rplan, y_rplan = get_plan_coordinates(rpx, H_top)
                # elif cy >= midy and H_bot is not None:
                #     x_rplan, y_rplan = get_plan_coordinates(rpx, H_bot)
                # else:
                #     x_rplan, y_rplan = None, None

                # if x_rplan is not None:
                #     # Calculer direction vers deposit_point
                #     tx, ty = deposit_point
                #     dx = tx - x_rplan
                #     dy = ty - y_rplan
                #     ang_to_target = math.degrees(math.atan2(dy, dx))
                #     img = draw_direction(img, (int(rpx[0]), int(rpx[1])), ang_to_target, None)
                #     # Calculer l’écart d’orientation
                #     diff = robot_ang - ang_to_target
                #     diff = (diff + 180) % 360 - 180

                #     dist_plan = math.hypot(dx, dy)
                #     # Si on est “assez proche” du point (distance plan < tolérance), on lâche la balle
                #     # Sinon, on continue à diriger
                #     if abs(diff) < 30:
                #         command = "Up"
                #     elif 30 <= diff < 150:
                #         command = "Left"
                #     elif -150 < diff <= -30:
                #         command = "Right"
                #     else:
                #         if diff > 0:
                #             command = "Left"
                #         else:
                #             command = "Right"
                # else:
                #     # Si on ne peut pas projeter le robot sur le plan, on s'arrête par sécurité
                #     command = "Stop"

            # Affichage de la commande IA sur le flux
            cv2.putText(img, f"IA Cmd: {command}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,255), 2)
            # print(f"[IA CMD] {command}")

            # Envoi au WebSocket si la commande a changé
            if command != last_command:
                ws.send(command)
                # logging.info(f"[IA CMD envoyé] {command}")
                last_command = command


        cv2.imshow("Received Frame", img)

        # 4.c) Construction du plan 2D
        h_img = img.shape[0]
        midy  = h_img // 2

        plan = np.zeros((600, 600, 3), np.uint8)
        cv2.circle(plan, (300, 300), 250, (200,200,200), 2)
        for L, ang0 in [('N',90), ('E',0), ('S',270), ('O',180)]:
            r0 = math.radians(ang0)
            pt = (int(300 + 250 * math.cos(r0)), int(300 - 250 * math.sin(r0)))
            cv2.putText(plan, L, pt, cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150,150,150), 2)

        # 4.d) Projection interpolée des balles sur le plan
        red_m, blue_m = [], []
        for b in red_balls:
            p_plan = interpolate_point(b, H_top, H_bot, midy)
            if p_plan is not None:
                red_m.append(p_plan)
        for b in blue_balls:
            p_plan = interpolate_point(b, H_top, H_bot, midy)
            if p_plan is not None:
                blue_m.append(p_plan)

        # 4.e) Projection simple des robots sur le plan (ID 1 et ID 2)
        robot_m_list = []
        for rid, rpx in robots_pos.items():
            cx, cy = rpx
            if cy < midy and H_top is not None:
                x_plan, y_plan = get_plan_coordinates(rpx, H_top)
                robot_m_list.append((rid, (int(round(x_plan)), int(round(y_plan)))))
            elif cy >= midy and H_bot is not None:
                x_plan, y_plan = get_plan_coordinates(rpx, H_bot)
                robot_m_list.append((rid, (int(round(x_plan)), int(round(y_plan)))))
            else:
                robot_m_list.append((rid, None))

        # 4.f) Dessiner tout sur le plan
        plan = draw_plan(plan, robot_m_list, red_m, blue_m)
        cv2.imshow("Plan 2D", plan)

        # 4.g) Quitter si on appuie sur 'q' ou Échap
        if cv2.waitKey(1) & 0xFF in [ord('q'), 27]:
            break

    stopT.set()
    while runT.is_set():
        pass
    sock.close()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
