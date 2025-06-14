import socket
import cv2
import numpy as np
import struct
import threading
import select
import math
import json
import websocket    # pip install websocket-client
import logging
import _thread
import time  # Pour gérer l’intervalle de décision

# ------------------------------------------------------------------
#                  PARAMÈTRES DE DÉTECTION COLORIMÉTRIQUE
# ------------------------------------------------------------------
# Pour détecter le vert (robot) :
LOWER_GREEN = np.array([40,  60,  60])
UPPER_GREEN = np.array([90, 255, 255])
# Pour détecter le jaune (avant du robot) :
LOWER_YELLOW = np.array([20, 100, 100])
UPPER_YELLOW = np.array([35, 255, 255])
# Noyau morphologique pour nettoyer les masques
KERNEL = np.ones((5, 5), np.uint8)

# ------------------------------------------------------------------
#                  PARAMÈTRES DE DÉTECTION DE BALLES
# ------------------------------------------------------------------
MIN_AREA              = 10
MAX_AREA              = 80
MIN_RADIUS            = 1
MAX_RADIUS            = 8
CIRCULARITY_THRESHOLD = 0.70
KERNEL_SIZE           = 1

LOWER_RED1  = np.array([0,100,100])
UPPER_RED1  = np.array([10,255,255])
LOWER_RED2  = np.array([160,100,100])
UPPER_RED2  = np.array([179,255,255])
LOWER_BLUE  = np.array([100,150,0])
UPPER_BLUE = np.array([140,255,255])

PERSISTENCE_THRESHOLD = 3
MATCH_DISTANCE        = 20
MAX_FRAMES_MISSING    = 20


tracker = None
tracking = False

front_vector = None

target_ball = None  # Stocke {'x': x, 'y': y, 'color': 'red' ou 'blue'} pour la balle cible

# ------------------------------------------------------------------
#                        POINT DE DÉPÔT (PLAN)
# ------------------------------------------------------------------
deposit_point = (450, 150)

# ------------------------------------------------------------------
#                  ÉTAT GLOBAL POUR LE SUIVI
# ------------------------------------------------------------------
tracked_red_detections   = []
tracked_blue_detections  = []
# robots_pos               = {}  # { id_robot: (x_pixel, y_pixel) }
# robots_orientation       = {}  # { id_robot: angle_de_rotation_en_degrés }
phase = "SEARCHING"       # Phases : SEARCHING, CARRYING, DELIVERING
last_command = None       # Pour comparer la dernière commande envoyée

robots_pos         = {'top': None, 'bot': None}
robots_orientation = {'top': None, 'bot': None}
trackers           = {'top': None, 'bot': None}


# ------------------------------------------------------------------
#                         CLASSE FRAME & THREAD
# ------------------------------------------------------------------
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
        img = cv2.imdecode(np.frombuffer(frame_data, np.uint8), cv2.IMREAD_COLOR)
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
                        gotFullData(buf, frame, cur_id)
                    buf.clear()
                    cur_id = fid
                buf[pid] = payload
        except socket.error:
            pass
    threadRunning.clear()

# ------------------------------------------------------------------
#                   FONCTIONS DE PROJECTION (PLAN 2D)
# ------------------------------------------------------------------
def make_homographies_tb(sides, R_monde=250, C_monde=(300,300)):
    n = len(sides)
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

def get_plan_coordinates(pt, H):
    v = np.array([[pt[0]], [pt[1]], [1.]], np.float32)
    w = H @ v
    w /= w[2,0]
    return (w[0,0], w[1,0])

def interpolate_point(pt, H_top, H_bot, midy):
    x_px, y_px = pt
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
    for (rid, p) in robot_pts:
        if p is None:
            continue
        color = (0,255,0) if rid == 1 else (0,255,255)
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

# ------------------------------------------------------------------
#                     DÉTECTION DU ROBOT EN COULEUR
# ------------------------------------------------------------------
def detect_robot_color(image):
    """
    Détecte la bande verte (corps du robot) et la bande jaune (avant).
    Renvoie :
      - image annotée (rectangle + flèche orientée)
      - center_green : (x, y) ou None
      - angle   : orientation en degrés (0-360) ou None
    """
    annotated = image.copy()
    # (1) Lissage
    blur = cv2.GaussianBlur(annotated, (5, 5), 0)
    # (2) Conversion HSV
    hsv = cv2.cvtColor(blur, cv2.COLOR_BGR2HSV)

    # --- DÉTECTION VERT (corps) ---
    mask_green = cv2.inRange(hsv, LOWER_GREEN, UPPER_GREEN)
    mask_green = cv2.morphologyEx(mask_green, cv2.MORPH_OPEN, KERNEL)
    mask_green = cv2.morphologyEx(mask_green, cv2.MORPH_CLOSE, KERNEL)
    contours_green, _ = cv2.findContours(mask_green, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    center_green = None
    if contours_green:
        cnt_g = max(contours_green, key=cv2.contourArea)
        area_g = cv2.contourArea(cnt_g)
        if area_g > 30:
            M = cv2.moments(cnt_g)
            if M["m00"] != 0:
                cx_g = int(M["m10"] / M["m00"])
                cy_g = int(M["m01"] / M["m00"])
                center_green = (cx_g, cy_g)

    # --- DÉTECTION JAUNE (avant) ---
    mask_yellow = cv2.inRange(hsv, LOWER_YELLOW, UPPER_YELLOW)
    mask_yellow = cv2.morphologyEx(mask_yellow, cv2.MORPH_OPEN, KERNEL)
    mask_yellow = cv2.morphologyEx(mask_yellow, cv2.MORPH_CLOSE, KERNEL)
    contours_yellow, _ = cv2.findContours(mask_yellow, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    center_yellow = None
    if contours_yellow:
        cnt_y = max(contours_yellow, key=cv2.contourArea)
        area_y = cv2.contourArea(cnt_y)
        if area_y > 10:
            M = cv2.moments(cnt_y)
            if M["m00"] != 0:
                cx_y = int(M["m10"] / M["m00"])
                cy_y = int(M["m01"] / M["m00"])
                center_yellow = (cx_y, cy_y)

    # --- RECTANGLE AUTOUR (union vert + jaune) ---
    union_mask = cv2.bitwise_or(mask_green, mask_yellow)
    contours_union, _ = cv2.findContours(union_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours_union:
        cnt_u = max(contours_union, key=cv2.contourArea)
        area_u = cv2.contourArea(cnt_u)
        if area_u > 40:
            x, y, w, h = cv2.boundingRect(cnt_u)
            cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 0), 2)

    # --- FLÈCHE ORIENTATION SI POSSIBLE ---
    angle = None
    if center_green is not None and center_yellow is not None:
        dx = center_yellow[0] - center_green[0]
        dy = center_yellow[1] - center_green[1]
        angle = (math.degrees(math.atan2(dy, dx)) + 360) % 360
        cv2.arrowedLine(
            annotated,
            center_green,
            center_yellow,
            (0, 0, 255),  # rouge
            3,
            tipLength=0.3
        )
        cv2.circle(annotated, center_green, 4, (0, 255, 255), -1)   # centre vert
        cv2.circle(annotated, center_yellow, 4, (255, 255, 0), -1)  # centre jaune

    bbox = None
    if contours_union and area_u > 40:
        x, y, w, h = cv2.boundingRect(cnt_u)
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 0), 2)
        bbox = (x, y, w, h)

    return annotated, center_green, center_yellow, angle, bbox

# ------------------------------------------------------------------
#                SUIVI ET AFFICHAGE DES BALLES
# ------------------------------------------------------------------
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

def detect_and_draw_balls(image, H_top, H_bot, midy):
    global tracked_red_detections, tracked_blue_detections
    red_pos, blue_pos = [], []
    red_pos_plan, blue_pos_plan = [], []  # Positions dans le plan 2D
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # Masques rouge et bleu
    m1 = cv2.inRange(hsv, LOWER_RED1, UPPER_RED1)
    m2 = cv2.inRange(hsv, LOWER_RED2, UPPER_RED2)
    mask_red = cv2.morphologyEx(cv2.bitwise_or(m1, m2),
                                cv2.MORPH_OPEN,
                                np.ones((KERNEL_SIZE,)*2, np.uint8))
    mask_blue = cv2.morphologyEx(cv2.inRange(hsv, LOWER_BLUE, UPPER_BLUE),
                                 cv2.MORPH_OPEN,
                                 np.ones((KERNEL_SIZE,)*2, np.uint8))

    # Contours
    cr = cv2.findContours(mask_red, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cb = cv2.findContours(mask_blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours_red = cr[0] if len(cr) == 2 else cr[1]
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
                    cand_r.append({"x": x, "y": y, "radius": r, "circ": circ})
    # Candidats bleus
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
    tracked_red_detections = update_tracked_detections(cand_r, tracked_red_detections,
                                                      MATCH_DISTANCE, MAX_FRAMES_MISSING)
    tracked_blue_detections = update_tracked_detections(cand_b, tracked_blue_detections,
                                                       MATCH_DISTANCE, MAX_FRAMES_MISSING)

    # Affichage et collecte des balles rouges
    for d in tracked_red_detections:
        if d['count'] >= PERSISTENCE_THRESHOLD:
            x, y, r = int(d['x']), int(d['y']), int(d['radius'])
            circ = d.get('circ', 0.0)
            cv2.circle(image, (x, y), r, (0,0,255), 2)
            txt = f"R{r:.1f} C{circ:.2f}"
            cv2.putText(image, txt, (x - r, y - r - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 1)
            red_pos.append((d['x'], d['y']))
            # Projeter dans le plan 2D
            p_plan = interpolate_point((d['x'], d['y']), H_top, H_bot, midy)
            if p_plan is not None:
                # red_pos_plan.append({'x': p_plan[0], 'y': p_plan[1], 'color': 'red'})
                red_pos_plan.append({
                    'x': p_plan[0], 'y': p_plan[1],
                    'px': d['x'], 'py': d['y'],    # <-- coords pixel
                    'color': 'red'
                })

    # Affichage et collecte des balles bleues
    for d in tracked_blue_detections:
        if d['count'] >= PERSISTENCE_THRESHOLD:
            x, y, r = int(d['x']), int(d['y']), int(d['radius'])
            cv2.circle(image, (x, y), r, (255,0,0), 2)
            cv2.putText(image, "Blue", (x - r, y - r),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)
            blue_pos.append((d['x'], d['y']))
            # Projeter dans le plan 2D
            p_plan = interpolate_point((d['x'], d['y']), H_top, H_bot, midy)
            if p_plan is not None:
                blue_pos_plan.append({'x': p_plan[0], 'y': p_plan[1], 'color': 'blue'})

    return image, red_pos, blue_pos, red_pos_plan, blue_pos_plan
# ------------------------------------------------------------------
#                CALCUL DE DIRECTION VERS UNE BALLE / POINT
# ------------------------------------------------------------------
def compute_direction(robot_pos, ball_pos):
    dx = ball_pos[0] - robot_pos[0]
    dy = ball_pos[1] - robot_pos[1]
    ang = math.degrees(math.atan2(dy, dx))
    return ang, (dx, dy)

def draw_direction(image, robot_pos, ang, _):
    L  = 50
    ex = int(robot_pos[0] + L * math.cos(math.radians(ang)))
    ey = int(robot_pos[1] + L * math.sin(math.radians(ang)))
    cv2.arrowedLine(image, robot_pos, (ex, ey), (0,255,255), 3, tipLength=0.3)
    cv2.putText(image, f"{ang:.1f}°", (robot_pos[0] + 10, robot_pos[1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)
    return image

# ------------------------------------------------------------------
#                    RÉCEPTION WEBSOCKET (PNE)
# ------------------------------------------------------------------
def receive_ws(ws):
    global phase
    while True:
        try:
            msg = ws.recv()
            if msg is None:
                print("[WS] Connexion fermée par le serveur.")
                break
            print(f"[WS reçu] {msg}")
            if msg == "True" and phase == "SEARCHING":
                ws.send("CLOSE")  # Envoyer CLOSE au lieu de OPEN
                logging.info("[WS Envoyé] close (fermeture de la pince)")
                phase = "CARRYING"
        except Exception as e:
            print(f"[WS] Erreur en lecture : {e}")
            break

# ------------------------------------------------------------------
#                            MAIN
# ------------------------------------------------------------------
def main():
    global tracked_red_detections, tracked_blue_detections, robots_pos, robots_orientation, phase, last_command, front_vector, target_ball

    # 1) Initialize the frame object early
    frame = Frame(100, 100)  # Temporary initialization with dummy dimensions

    # 2) Socket & thread de réception UDP
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    sock.bind(("", 8080))
    stopT = threading.Event()
    runT = threading.Event()
    t = threading.Thread(target=captureThread,
                         args=(sock, frame, stopT, runT), daemon=True)
    t.start()

    # 3) Wait for the first valid frame
    while frame.id == -1 or frame.mat is None or frame.mat.shape[0] == 100:
        time.sleep(0.01)  # Small delay to avoid busy-waiting
        if cv2.waitKey(1) & 0xFF in [ord('q'), 27]:
            stopT.set()
            sock.close()
            return

    # 4) Now that we have a valid frame, get its dimensions
    h0, w0 = frame.mat.shape[:2]
    midy0 = h0 // 2

    # 5) Load the configuration for homographies
    with open("sides_config.json", "r") as f:
        sides = json.load(f)
    H_top, H_bot = make_homographies_tb(sides, R_monde=250, C_monde=(300,300))

    # 6) Load the mask (gris → binaire)
    mask_img = cv2.imread("capture1.jpg", cv2.IMREAD_GRAYSCALE)
    if mask_img is None:
        raise FileNotFoundError("Impossible de charger 'capture1.jpg' (masque de l’arène).")
    _, mask_bin = cv2.threshold(mask_img, 127, 255, cv2.THRESH_BINARY)

    # 7) Initialize WebSocket
    WS_URL = "ws://10.42.0.69:8080"  # Adapter si besoin
    logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(message)s')
    ws = websocket.WebSocket()
    ws.connect(WS_URL)
    logging.info(f"WebSocket connecté à {WS_URL}")
    _thread.start_new_thread(receive_ws, (ws,))

    # --- PHASE D'INIT : détecter UNE seule fois le robot pour récupérer bbox & orientation
    tracker = None
    angle_initial = None
    front_vector = None
    robot_region = None  # Store the region of the detected robot

    while True:
        raw = frame.mat.copy()
        # No arena mask here, we want the bbox on raw
        _, center_green, center_yellow, angle_det, bbox = detect_robot_color(raw)
        if bbox is not None and center_green is not None and center_yellow is not None:
            # Valid detection: compute center and region
            x, y, w, h = bbox
            cx, cy = x + w//2, y + h//2
            robot_region = 'top' if cy < midy0 else 'bot'  # Define region based on robot's y-coordinate

            # Get the initial angle and front vector
            angle_initial = angle_det
            dx = center_yellow[0] - center_green[0]
            dy = center_yellow[1] - center_green[1]
            norm = math.hypot(dx, dy) or 1.0
            front_vector = (dx/norm, dy/norm)

            # Create and initialize the tracker for the detected region
            trackers[robot_region] = cv2.TrackerCSRT_create()
            trackers[robot_region].init(raw, tuple(bbox))
            robots_pos[robot_region] = (cx, cy)
            robots_orientation[robot_region] = angle_initial
            break
        if cv2.waitKey(1) & 0xFF in [ord('q'), 27]:
            stopT.set()
            sock.close()
            return

    # Initialize the decision timer
    last_decision_time = time.time()

    # 8) Main loop
    while True:
        raw = frame.mat.copy()
        # Apply the arena mask
        img = cv2.bitwise_and(raw, raw, mask=mask_bin)

        h_img = img.shape[0]
        midy = h_img // 2

        # 4.a) Detect balls
        img, red_balls, blue_balls, red_pos_plan, blue_pos_plan = detect_and_draw_balls(img, H_top, H_bot, midy)

        # 4.b) Update robot detection and tracker
        _, center_green, center_yellow, ang_det, bbox = detect_robot_color(raw)
        if center_green is not None and center_yellow is not None and bbox is not None:
            # Update angle and front vector
            angle_initial = ang_det
            dx = center_yellow[0] - center_green[0]
            dy = center_yellow[1] - center_green[1]
            norm = math.hypot(dx, dy) or 1.0
            front_vector = (dx/norm, dy/norm)
            # Reinitialize tracker
            x, y, w, h = bbox
            cx, cy = x + w//2, y + h//2
            robot_region = 'top' if cy < midy else 'bot'
            trackers[robot_region] = cv2.TrackerCSRT_create()
            trackers[robot_region].init(raw, tuple(bbox))
            robots_pos[robot_region] = (cx, cy)
            robots_orientation[robot_region] = angle_initial

        # 4.c) Track robot
        ok, box = trackers[robot_region].update(raw)
        if ok:
            x, y, w, h = [int(v) for v in box]
            cx, cy = x + w//2, y + h//2
            robots_pos[robot_region] = (cx, cy)
            robots_orientation[robot_region] = angle_initial
            fx = int(cx + front_vector[0]*w)
            fy = int(cy + front_vector[1]*w)
            cv2.arrowedLine(img, (cx,cy), (fx,fy), (0,0,255), 3, tipLength=0.3)
            cv2.rectangle(img, (x, y), (x+w, y+h), (255,0,255), 2)
            cv2.putText(img, "TRACKED", (x, y-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,255), 2)
        else:
            print("Tracker lost → tentative de redétection couleur")
            _, center_green, center_yellow, angle_det, bbox = detect_robot_color(raw)
            if bbox is not None and center_green is not None and center_yellow is not None:
                x, y, w, h = bbox
                dx = center_yellow[0] - center_green[0]
                dy = center_yellow[1] - center_green[1]
                norm = math.hypot(dx, dy) or 1.0
                front_vector = (dx/norm, dy/norm)
                cx, cy = x + w//2, y + h//2
                robot_region = 'top' if cy < midy else 'bot'
                trackers[robot_region] = cv2.TrackerCSRT_create()
                trackers[robot_region].init(raw, tuple(bbox))
                robots_pos[robot_region] = (cx, cy)
                robots_orientation[robot_region] = angle_det
                print("Redetected and re-initialized tracker")
            else:
                print("Redetection échouée, nouvelle tentative plus tard")
                time.sleep(0.1)
                continue

        # 4.d) Phase management
        current_time = time.time()
        if current_time - last_decision_time >= 0.0:
            last_decision_time = current_time
            if robots_pos[robot_region] is not None and robots_orientation[robot_region] is not None:
                rpx = robots_pos[robot_region]
                robot_ang = robots_orientation[robot_region]
                command = "Stop"

                # Calculate robot position in 2D plan
                cy = rpx[1]
                if cy < midy and H_top is not None:
                    x_rplan, y_rplan = get_plan_coordinates(rpx, H_top)
                elif cy >= midy and H_bot is not None:
                    x_rplan, y_rplan = get_plan_coordinates(rpx, H_bot)
                else:
                    x_rplan, y_rplan = None, None

                if phase == "SEARCHING":
                    if x_rplan is not None and y_rplan is not None:
                        all_b_plan = red_pos_plan + blue_pos_plan
                        if all_b_plan:
                            if target_ball is None:
                                dists = [math.hypot(b['x'] - x_rplan, b['y'] - y_rplan) for b in all_b_plan]
                                i_min = dists.index(min(dists))
                                target_ball = all_b_plan[i_min]
                                target_ball['py'] = target_ball.get('py', midy)  # Ensure py is set
                                print(f"[INFO] Nouvelle balle cible sélectionnée : {target_ball}")

                            if target_ball is not None:
                                # Use the robot's region, not the ball's py
                                found = False
                                for b in all_b_plan:
                                    if b['color'] == target_ball['color'] and math.hypot(b['x'] - target_ball['x'], b['y'] - target_ball['y']) < MATCH_DISTANCE:
                                        target_ball['x'] = b['x']
                                        target_ball['y'] = b['y']
                                        target_ball['py'] = b.get('py', target_ball['py'])
                                        found = True
                                        break

                                if found:
                                    ang_to_ball, _ = compute_direction((x_rplan, y_rplan), (target_ball['x'], target_ball['y']))
                                    if rpx is not None:  # Check to avoid NoneType error
                                        img = draw_direction(img, (int(rpx[0]), int(rpx[1])), ang_to_ball, None)

                                    diff = robot_ang - ang_to_ball
                                    diff = (diff + 180) % 360 - 180

                                    dist_to_ball = math.hypot(target_ball['x'] - x_rplan, target_ball['y'] - y_rplan)
                                    if dist_to_ball < 30:
                                        command = "Stop"
                                        ws.send("CLOSE")
                                        logging.info("[WS Envoyé] close (fermeture de la pince)")
                                    else:
                                        if abs(diff) < 30:
                                            command = "Up"
                                        elif 30 <= diff < 50:
                                            command = "Left"
                                        elif -50 < diff <= -30:
                                            command = "Right"
                                        else:
                                            command = "Left" if diff > 0 else "Right"
                                else:
                                    print("[INFO] Balle cible perdue, recherche d'une nouvelle balle")
                                    target_ball = None
                                    command = "Stop"
                        else:
                            command = "Stop"
                            target_ball = None
                    else:
                        command = "Stop"
                        target_ball = None

                elif phase == "CARRYING":
                    phase = "DELIVERING"

                elif phase == "DELIVERING":
                    if x_rplan is not None:
                        tx, ty = deposit_point
                        dx = tx - x_rplan
                        dy = ty - y_rplan
                        ang_to_target = math.degrees(math.atan2(dy, dx))
                        if rpx is not None:  # Check to avoid NoneType error
                            img = draw_direction(img, (int(rpx[0]), int(rpx[1])), ang_to_target, None)

                        diff = robot_ang - ang_to_target
                        diff = (diff + 180) % 360 - 180

                        dist_plan = math.hypot(dx, dy)
                        if dist_plan < 30:
                            command = "Stop"
                            ws.send("OPEN")
                            logging.info("[WS Envoyé] open (ouverture de la pince)")
                            phase = "SEARCHING"
                            target_ball = None
                        else:
                            if abs(diff) < 30:
                                command = "Up"
                            elif 30 <= diff < 150:
                                command = "Left"
                            elif -150 < diff <= -30:
                                command = "Right"
                            else:
                                command = "Left" if diff > 0 else "Right"
                    else:
                        command = "Stop"

        # Display and send command
        cv2.putText(img, f"IA Cmd: {command}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,255), 2)
        print(f"[IA CMD] {command}")

        if command != last_command:
            ws.send(command)
            logging.info(f"[IA CMD envoyé] {command}")
            last_command = command

        # 4.e) Draw 2D plan
        plan = np.zeros((600, 600, 3), np.uint8)
        cv2.circle(plan, (300, 300), 250, (200,200,200), 2)
        for L, ang0 in [('N',90), ('E',0), ('S',270), ('O',180)]:
            r0 = math.radians(ang0)
            pt = (int(300 + 250 * math.cos(r0)), int(300 - 250 * math.sin(r0)))
            cv2.putText(plan, L, pt, cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150,150,150), 2)

        red_m, blue_m = [], []
        for b in red_balls:
            p_plan = interpolate_point(b, H_top, H_bot, midy)
            if p_plan is not None:
                red_m.append(p_plan)
        for b in blue_balls:
            p_plan = interpolate_point(b, H_top, H_bot, midy)
            if p_plan is not None:
                blue_m.append(p_plan)

        robot_m_list = []
        if robot_region in robots_pos and robots_pos[robot_region] is not None:
            cx, cy = robots_pos[robot_region]
            if cy < midy and H_top is not None:
                x_plan, y_plan = get_plan_coordinates((cx, cy), H_top)
                robot_m_list.append((robot_region, (int(round(x_plan)), int(round(y_plan)))))
            elif cy >= midy and H_bot is not None:
                x_plan, y_plan = get_plan_coordinates((cx, cy), H_bot)
                robot_m_list.append((robot_region, (int(round(x_plan)), int(round(y_plan)))))
            else:
                robot_m_list.append((robot_region, None))

        plan = draw_plan(plan, robot_m_list, red_m, blue_m)

        cv2.imshow("Received Frame", img)
        cv2.imshow("Plan 2D", plan)

        # 4.f) Quit
        if cv2.waitKey(1) & 0xFF in [ord('q'), 27]:
            break

    # Cleanup
    stopT.set()
    while runT.is_set():
        pass
    sock.close()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()