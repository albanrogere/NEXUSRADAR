# État du projet

Version initiale de NEXUS RADAR. Le dépôt contient les sources de l’application et du firmware. Aucun essai physique n’a été réalisé dans cet environnement.

## Validation

| Fonctionnalité | État | Résultat des tests | Problèmes connus | Actions restantes |
|---|---|---|---|---|
| Navigation et dix pages | Implémentées | Test Qt hors écran réussi | Affichage sur écran réel non vérifié | Vérifier les tailles d’écran |
| Tableau de bord et paramètres | Implémentés | Navigation et persistance testées | Traduction anglaise partielle pour les messages dynamiques | Vérifier les libellés |
| Géométrie | Implémentée | Conversion, distance, unités, surface et polygone croisé testés | La précision dépend du capteur | Comparer avec des références physiques |
| Radar et simulation | Implémentés | Acquisition simulée et affichage hors écran testés | Modèle de faisceau approximatif | Essayer différentes scènes |
| Communication série | Implémentée | Analyse des messages et fil avec port simulé testés | Aucun port physique disponible | Tester Uno ou Nano |
| Firmware | Source fournie | Exemples de protocole testés côté PC | Compilation Arduino et montage non vérifiés | Compiler avec Arduino IDE ou CLI |
| Cartographie | Implémentée | Conversion et persistance testées | Vue limitée aux 20 000 dernières mesures | Vérifier de grandes cartes |
| Bibliothèque | Implémentée | Création, export ZIP, import et réouverture testés | Les aperçus PNG et CSV ne sont pas testés automatiquement | Vérifier les dialogues d’export |
| Sauvegarde | Implémentée | Copie, restauration et arrêt brutal d’un processus testés | Rotation des copies non automatique | Surveiller l’espace disque |
| Mesures et annotations | Implémentées | Géométrie et persistance testées | Incertitude physique non chiffrée automatiquement | Mesurer la répétabilité du montage |
| Calibration | Implémentée | Validation et correction de référence testées | Filtrage par plage, sans modèle statistique avancé | Valider sur des distances connues |
| Données et comparaison | Implémentées | Comparaison par voisinage testée | Repère fixe à confirmer par l’utilisateur | Vérifier les graphiques sur des sessions réelles |
| Compilation Windows | Essai réalisé | PyInstaller et lancement de contrôle hors écran | Essai avec Python 3.11.11 | Refaire avec Python 3.12 cible |
| Compilation macOS | Script fourni | Non exécutée | Signature et notarisation absentes | Compiler sur macOS |
| GitHub Actions | Workflow fourni | Non exécuté sur GitHub | Dépend des runners et du réseau | Lancer après publication |

## Essais locaux

15 tests unittest ont réussi sous Windows avec Python 3.11.11, PySide6 6.8.3, NumPy 2.2.6, PyQtGraph 0.13.7 et PySerial 3.5. Le test graphique utilise Qt en mode offscreen. Une compilation PyInstaller 6.22.3 a produit une application Windows dont le contrôle de démarrage a renvoyé 0.

Python 3.12 est la cible documentée pour une nouvelle installation. Le workflow prévoit aussi des essais sur macOS et Linux. Ces environnements restent à vérifier.

## Limites de conception

Les observations sont conservées sans construire automatiquement de murs. Les comparaisons supposent un repère fixe confirmé par l’utilisateur. Les couches d’obstacles estimés ne sont pas générées. Les distances brutes et les coordonnées corrigées restent distinctes. Les cartes de version inconnue sont refusées. Aucune migration d’un ancien format externe n’est fournie.
