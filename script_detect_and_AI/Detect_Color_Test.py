import socket
import cv2
import numpy as np
import math
import struct
import threading
import select
import time

# ---------------------- PARAMÈTRES COLORIMÉTRIQUES ----------------------
LOWER_GREEN = np.array([100, 150, 50])
UPPER_GREEN = np.array([130, 255, 255])

LOWER_YELLOW1 = np.array([0, 120, 70])
UPPER_YELLOW1 = np.array([10, 255, 255])
LOWER_YELLOW2 = np.array([170, 120, 70])
UPPER_YELLOW2 = np.array([180, 255, 255])

# ——————————————————————————————————————————————————————————————
#   PLAGE DE COULEUR POUR LA PEAU (échantillon pipette #d8a68f)
# ——————————————————————————————————————————————————————————————
# 1) Couleur cible en BGR (hex #d8a68f → BGR(143,166,216))
_skin_bgr = np.uint8([[[143, 166, 216]]])
# 2) Conversion en HSV
_skin_hsv = cv2.cvtColor(_skin_bgr, cv2.COLOR_BGR2HSV)[0][0]
h0, s0, v0 = int(_skin_hsv[0]), int(_skin_hsv[1]), int(_skin_hsv[2])
# 3) Tolérances autour de l’échantillon
tol_h = 10   # H ±10
tol_s = 60   # S ±60
tol_v = 60   # V ±60
# 4) Calcul des bornes en s’assurant de rester dans [0,179]/[0,255]
LOWER_SKIN = np.array([ max(h0 - tol_h, 0),
                        max(s0 - tol_s, 0),
                        max(v0 - tol_v, 0) ])
UPPER_SKIN = np.array([ min(h0 + tol_h, 179),
                        min(s0 + tol_s, 255),
                        min(v0 + tol_v, 255) ])

KERNEL = np.ones((5,5), np.uint8)

LOWER_RED1  = np.array([0,100,100])
UPPER_RED1  = np.array([10,255,255])
LOWER_RED2  = np.array([160,100,100])
UPPER_RED2  = np.array([179,255,255])
LOWER_BLUE  = np.array([100,150,0])
UPPER_BLUE  = np.array([140,255,255])

MIN_AREA, MAX_AREA = 10, 80
MIN_RADIUS, MAX_RADIUS = 1, 8
CIRC_THRESHOLD = 0.70
KERNEL_BALL = 1
MATCH_DISTANCE = 20
MAX_MISSING = 20
PERSISTENCE = 3

# (classe Frame, fonctions incomingFrame, gotFullData, captureThread restent inchangées)
class Frame:
    def __init__(self, w=100, h=100):
        self.mat = np.zeros((h, w, 3), np.uint8)
        self.id  = -1

def incomingFrame(frame_img, iframe, fid):
    iframe.mat = frame_img.copy()
    iframe.id  = fid

def gotFullData(buffer, iframe, fid):
    data = b''.join(buffer[i] for i in sorted(buffer))
    length = struct.unpack('I', data[:4])[0]
    payload = data[4:]
    if len(payload) == length:
        img = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_COLOR)
        if img is not None:
            incomingFrame(img, iframe, fid)

def captureThread(sock, frame, stopEvt, runningEvt):
    MAX_PKT = 1400
    timeout = 0.01
    buf = {}
    cur_id = -1
    runningEvt.set()
    while not stopEvt.is_set():
        r, _, _ = select.select([sock], [], [], timeout)
        if r:
            pkt, _ = sock.recvfrom(MAX_PKT)
            pid, fid = struct.unpack('II', pkt[:8])
            if fid != cur_id:
                if cur_id != -1:
                    gotFullData(buf, frame, cur_id)
                buf.clear()
                cur_id = fid
            buf[pid] = pkt[8:]
    runningEvt.clear()

# (fonctions detect_robot, update_tracked, detect_balls restent inchangées)
def detect_robot(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask_body = cv2.morphologyEx(cv2.inRange(hsv, LOWER_GREEN, UPPER_GREEN), cv2.MORPH_OPEN, KERNEL)
    mask_body = cv2.morphologyEx(mask_body, cv2.MORPH_CLOSE, KERNEL)
    cnts, _ = cv2.findContours(mask_body, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    center = None
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        if cv2.contourArea(c) > 30:
            M = cv2.moments(c)
            if M['m00']:
                center = (int(M['m10']/M['m00']), int(M['m01']/M['m00']))
    m1 = cv2.inRange(hsv, LOWER_YELLOW1, UPPER_YELLOW1)
    m2 = cv2.inRange(hsv, LOWER_YELLOW2, UPPER_YELLOW2)
    mask_front = cv2.bitwise_or(m1, m2)
    mask_front = cv2.morphologyEx(mask_front, cv2.MORPH_OPEN, KERNEL)
    mask_front = cv2.morphologyEx(mask_front, cv2.MORPH_CLOSE, KERNEL)
    cnts, _ = cv2.findContours(mask_front, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    front = None
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        if cv2.contourArea(c) > 10:
            M = cv2.moments(c)
            if M['m00']:
                front = (int(M['m10']/M['m00']), int(M['m01']/M['m00']))
    vis = img.copy()
    if center and front:
        cv2.arrowedLine(vis, center, front, (0,0,255), 3, tipLength=0.3)
        cv2.circle(vis, center, 4, (0,255,0), -1)
    return vis, center

def update_tracked(cands, tracked):
    for d in tracked: d['matched'] = False
    for c in cands:
        found = False
        for d in tracked:
            if math.hypot(d['x']-c['x'], d['y']-c['y']) < MATCH_DISTANCE:
                d['x'] = (d['x']*d['count']+c['x'])/(d['count']+1)
                d['y'] = (d['y']*d['count']+c['y'])/(d['count']+1)
                d['radius']=c['radius']
                d['count']+=1; d['miss']=0; d['matched']=True
                found=True; break
        if not found:
            n = c.copy(); n.update({'count':1,'miss':0,'matched':True}); tracked.append(n)
    out=[]
    for d in tracked:
        if not d['matched']: d['miss']+=1
        if d['miss']<=MAX_MISSING: out.append(d)
    return out

def detect_balls(img):
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
    r1=cv2.inRange(hsv,LOWER_RED1,UPPER_RED1)
    r2=cv2.inRange(hsv,LOWER_RED2,UPPER_RED2)
    mr=cv2.morphologyEx(cv2.bitwise_or(r1,r2),cv2.MORPH_OPEN, np.ones((KERNEL_BALL,)*2, np.uint8))
    mb=cv2.morphologyEx(cv2.inRange(hsv,LOWER_BLUE,UPPER_BLUE),cv2.MORPH_OPEN,np.ones((KERNEL_BALL,)*2,np.uint8))
    cnts_r,_=cv2.findContours(mr,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    cnts_b,_=cv2.findContours(mb,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    cands_r=[]; cands_b=[]
    for c in cnts_r:
        a=cv2.contourArea(c)
        if MIN_AREA<a<MAX_AREA:
            p=cv2.arcLength(c,True)
            if p>0 and (4*math.pi*a/(p*p))>=CIRC_THRESHOLD:
                (x,y),r=cv2.minEnclosingCircle(c)
                if MIN_RADIUS<r<MAX_RADIUS: cands_r.append({'x':x,'y':y,'radius':r})
    for c in cnts_b:
        a=cv2.contourArea(c)
        if MIN_AREA<a<MAX_AREA:
            p=cv2.arcLength(c,True)
            if p>0 and (4*math.pi*a/(p*p))>=CIRC_THRESHOLD:
                (x,y),r=cv2.minEnclosingCircle(c)
                if MIN_RADIUS<r<MAX_RADIUS: cands_b.append({'x':x,'y':y,'radius':r})
    global tracked_r, tracked_b
    tracked_r=update_tracked(cands_r, tracked_r)
    tracked_b=update_tracked(cands_b, tracked_b)
    vis=img.copy(); balls=[]
    for d in tracked_r:
        if d['count']>=PERSISTENCE:
            x,y,r=int(d['x']),int(d['y']),int(d['radius'])
            cv2.circle(vis,(x,y),r,(0,0,255),2); balls.append(d)
    for d in tracked_b:
        if d['count']>=PERSISTENCE:
            x,y,r=int(d['x']),int(d['y']),int(d['radius'])
            cv2.circle(vis,(x,y),r,(255,0,0),2); balls.append(d)
    return vis, balls

# ---------- DÉTECTION DE LA PEAU ----------
def detect_skin(img, min_area=100, max_area=1000, max_w=50, max_h=50):
    hsv  = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, LOWER_SKIN, UPPER_SKIN)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  KERNEL)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, KERNEL)

    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    skins = []
    vis   = img.copy()

    for c in cnts:
        area = cv2.contourArea(c)
        if area < min_area or area > max_area:
            continue
        x, y, w, h = cv2.boundingRect(c)
        if w > max_w or h > max_h:
            continue
        skins.append({'x':x,'y':y,'w':w,'h':h,'area':area})
        cv2.rectangle(vis, (x,y), (x+w,y+h), (147,20,255), 2)

    return vis, skins

# (fonctions draw_arrow_to_closest, main, et initialisation tracked restent inchangés)
def draw_arrow_to_closest(img, robot, balls):
    if not robot or not balls: return img
    dists=[math.hypot(b['x']-robot[0],b['y']-robot[1]) for b in balls]
    tgt=balls[int(np.argmin(dists))]
    ang=math.degrees(math.atan2(tgt['y']-robot[1],tgt['x']-robot[0]))
    ex=int(robot[0]+50*math.cos(math.radians(ang)))
    ey=int(robot[1]+50*math.sin(math.radians(ang)))
    cv2.arrowedLine(img,robot,(ex,ey),(0,255,255),3,tipLength=0.3)
    return img


def main():
    mask_img = cv2.imread("capture1.jpg", cv2.IMREAD_GRAYSCALE)
    if mask_img is None:
        raise FileNotFoundError("Impossible de charger 'capture1.jpg'.")
    _, mask_bin = cv2.threshold(mask_img, 127, 255, cv2.THRESH_BINARY)

    frame = Frame()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    sock.bind(("", 8080))
    stopEvt = threading.Event()
    runEvt  = threading.Event()
    threading.Thread(target=captureThread,
                     args=(sock, frame, stopEvt, runEvt),
                     daemon=True).start()

    while frame.id == -1 or frame.mat is None:
        time.sleep(0.01)

    while True:
        raw = frame.mat.copy()
        masked = cv2.bitwise_and(raw, raw, mask=mask_bin)

        vis_robot, robot = detect_robot(masked)
        vis_balls, balls = detect_balls(vis_robot)
        vis_arrow = draw_arrow_to_closest(vis_balls, robot, balls)
        vis_skin, skins = detect_skin(masked,
                              min_area=30,
                              max_area=80,
                              max_w=40, max_h=40)

        final = vis_arrow.copy()
        for s in skins:
            cv2.rectangle(final,
                          (s['x'], s['y']),
                          (s['x'] + s['w'], s['y'] + s['h']),
                          (147, 20, 255),
                          2)

        cv2.imshow("Detection", final)
        if cv2.waitKey(1) & 0xFF in [ord('q'), 27]:
            break

    stopEvt.set()
    sock.close()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    tracked_r = []
    tracked_b = []
    main()
