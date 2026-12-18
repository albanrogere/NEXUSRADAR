# Manuel utilisateur

## 1. Installation

Installer Python 3.12 et suivre les commandes de [README.md](README.md). Le logiciel crée automatiquement une carte de travail. Utiliser Paramètres pour choisir les unités, la langue, le thème, le port par défaut et le dossier de sauvegarde. Les cartes restent exprimées en centimètres dans la base.

## 2. Montage

Éteindre les alimentations avant de brancher les composants. Vérifier les indications imprimées sur les modules.

| Élément | Connexion |
|---|---|
| HC-SR04 VCC | 5 V |
| HC-SR04 GND | GND |
| HC-SR04 TRIG | D10 |
| HC-SR04 ECHO | D11 |
| SG90 signal | D9 |
| SG90 alimentation | 5 V régulés adaptés au courant du servo |
| SG90 masse | Masse commune avec Arduino |

Ce branchement vise un Uno ou Nano classique en logique 5 V. Vérifier la tension logique si la carte diffère. Un servo peut demander davantage de courant que le port USB ne fournit. Utiliser une alimentation adaptée et éviter de relier deux sorties 5 V d’alimentation entre elles. Vérifier les limites mécaniques avant de fixer le capteur.

## 3. Téléversement

1. Installer Arduino IDE et le support de la carte Uno ou Nano.
2. Ouvrir arduino/NexusRadar/NexusRadar.ino.
3. Vérifier les constantes MECHANICAL_MIN et MECHANICAL_MAX selon le montage.
4. Choisir la carte et son port dans Outils.
5. Téléverser. Fermer le moniteur série avant de connecter NEXUS RADAR.

## 4. Connexion et balayage

Dans Matériel, actualiser les ports, choisir le port et 115200 bauds puis Connexion. Diagnostic demande l’état du firmware. Test de réception envoie PING. Dans Radar direct, démarrer la session. Si aucun port n’est connecté, le bouton démarre une simulation. La barre d’état indique la source. Pause interrompt l’acquisition et Démarrer reprend la session. Arrêter clôt la session.

Les modes classique, persistance, numérique et technique changent l’affichage. La molette sur une carte règle le zoom. Le bouton droit maintenu déplace la vue. Les coordonnées sont orientées avec X vers la droite et Y vers le haut depuis le capteur.

## 5. Cartes

Dans Bibliothèque, créer une carte puis l’ouvrir. Les mesures sont enregistrées automatiquement dans SQLite. La liste permet de renommer, dupliquer, importer et exporter. Une suppression demande confirmation et exige une autre carte active. Un ZIP contient les métadonnées, sessions, mesures et annotations. CSV exporte les mesures et PNG produit un aperçu.

Dans Éditeur de carte, activer les couches souhaitées. Les points bruts représentent les distances avant correction. Les points filtrés utilisent la calibration de leur session. La superposition exige un repère partagé et la confirmation de la position fixe du capteur.

## 6. Mesures et annotations

Dans Mesures, cliquer sur la carte ou saisir X et Y puis Ajouter. Choisir Segment, Ligne brisée, Polygone, Point à l’origine ou Marqueur. Calculer affiche la distance géométrique ou la surface. Enregistrer demande un nom et une description. Les annotations sont associées à la carte. Modifier et Supprimer agissent sur l’élément sélectionné.

Le résultat géométrique dépend des coordonnées. Les décimales affichées ne représentent pas la précision réelle du HC-SR04.

## 7. Calibration

Dans Calibration, régler les angles, le délai et la plage de distance. L’assistant de référence propose une correction à partir d’une distance connue et d’une distance mesurée. Appliquer pour les prochaines sessions. Enregistrer permet de nommer un profil. Les sessions antérieures conservent leurs paramètres.

## 8. Données et simulation

Données présente les mesures de la carte active. Filtrer par session, source ou date puis actualiser. Choisir un graphique et exporter en CSV ou JSON. Comparer recherche les points de la première session sans voisin à 5 cm dans la seconde. Une différence ne démontre pas à elle seule une modification physique.

Simulation accepte une liste JSON de formes rectangulaires, circulaires ou polygonales. Les coordonnées sont en cm. Les paramètres règlent le bruit, la probabilité d’écho parasite et celle de mesure invalide. Le modèle échantillonne trois directions dans le faisceau et reste une approximation.

Exemples de formes.

~~~json
[
  {"type":"rect","x":-200,"y":0,"w":400,"h":300},
  {"type":"circle","x":60,"y":120,"r":25},
  {"type":"poly","points":[[-100,70],[-60,70],[-80,100]]}
]
~~~

## 9. Sauvegardes et récupération

Les transactions SQLite protègent les écritures. Lorsque la sauvegarde automatique est activée, une copie de la base est créée toutes les cinq minutes pendant le fonctionnement. Le dossier est configurable. Pour restaurer une copie, fermer l’application, conserver une copie du dossier de données actuel, puis placer une copie de la sauvegarde sous le nom nexus.sqlite dans un nouveau dossier. Définir NEXUS_DATA_DIR vers ce nouveau dossier avant de lancer le logiciel. Ne pas remplacer une base ouverte.

## 10. Dépannage

- Aucun port visible · vérifier le câble USB de données et le pilote de la carte.
- Port occupé · fermer le moniteur série Arduino et les autres applications utilisant le port.
- Aucun écho · vérifier TRIG, ECHO, masse, alimentation et orientation de la surface.
- Servo instable · vérifier l’alimentation adaptée et la masse commune.
- Mesures incohérentes · éloigner les surfaces obliques et réduire les réflexions.
- Base illisible · conserver les fichiers et essayer une sauvegarde dans un nouveau dossier.

## 11. Protocole NXR1

Les lignes ASCII se terminent par LF. Le PC envoie NXR1 suivi de la commande et de ses arguments séparés par des virgules.

| Commande | Effet |
|---|---|
| NXR1,PING | Réponse PONG,OK |
| NXR1,START | Démarre |
| NXR1,STOP | Arrête |
| NXR1,RESET | Replace le servo à l’angle minimal |
| NXR1,STATUS | Renvoie état, angle, limites et délai |
| NXR1,SET_ANGLE_RANGE,10,170 | Configure les angles dans les limites mécaniques |
| NXR1,SET_SPEED,80 | Configure le délai en millisecondes |

Une mesure valide est de la forme NXR1,MEAS,125,90,850,OK. La distance est en mm. NO_ECHO et RANGE utilisent -1 à la place de la distance. Le firmware impose un intervalle minimal de 60 ms entre impulsions.

## 12. Essai physique

Après téléversement, vérifier PING puis STATUS. Démarrer avec une plage mécanique sûre. Placer une surface plane à une distance connue, vérifier la réception dans la console et observer les points sur la carte. Arrêter puis déconnecter. Le logiciel ne peut pas vérifier automatiquement la présence du capteur ou du servo.

Un essai en ligne de commande est également disponible depuis la racine du projet.

~~~powershell
python -m scripts.test_hardware COM3
python -m scripts.test_hardware COM3 --scan
~~~

Remplacer COM3 par le port réel. La seconde commande actionne le servo pendant l’essai. Sous macOS, utiliser le chemin du port, par exemple /dev/cu.usbmodem1234. Le test envoie STOP à la fin.

Pour compiler le firmware avec Arduino CLI installé.

~~~bash
arduino-cli core update-index
arduino-cli core install arduino:avr
arduino-cli lib install Servo
arduino-cli compile --fqbn arduino:avr:uno arduino/NexusRadar
~~~

Pour un Nano classique, remplacer arduino:avr:uno par arduino:avr:nano. Le choix du processeur et du chargeur de démarrage dépend du Nano utilisé.
