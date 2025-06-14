import cv2
import cv2.aruco as aruco
import numpy as np

# Utiliser le dictionnaire prédéfini
aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_6X6_250)
marker_id = 20
marker_id2 = 30
marker_size = 200  # taille en pixels

# Créer une image vide pour le marqueur
marker_img = np.zeros((marker_size, marker_size), dtype=np.uint8)
marker_img2 = np.zeros((marker_size, marker_size), dtype=np.uint8)
# Générer l'image du marqueur avec generateImageMarker
aruco.generateImageMarker(aruco_dict, marker_id, marker_size, marker_img, 1)

aruco.generateImageMarker(aruco_dict, marker_id2, marker_size, marker_img2, 1)

# Sauvegarder et afficher le marqueur
cv2.imwrite("aruco_marker_1.png", marker_img)
cv2.imwrite("aruco_marker_2.png", marker_img2)

cv2.imshow("ArUco Marker", marker_img)
cv2.imshow("ArUco Marker2", marker_img2)

cv2.waitKey(0)
cv2.destroyAllWindows()
