# NEXUS RADAR

Application de bureau de cartographie ultrasonique pour Arduino Uno ou Nano.
Signature visuelle **BLACK / GREEN TECHNICAL SYSTEM**.

## Démarrage rapide sous Windows

Installer Python 3.12 depuis python.org avec le lanceur Python, puis ouvrir PowerShell dans le dossier du projet.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
~~~

Le script scripts/run.ps1 automatise ces commandes. Si PowerShell bloque les scripts, les commandes ci-dessus suffisent.

## macOS

Installer Python 3.12, puis ouvrir un terminal dans le projet.

~~~bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
~~~

Le script scripts/run.sh propose le même démarrage.

## Essayer sans Arduino

1. Ouvrir Simulation dans la barre latérale.
2. Conserver la scène JSON proposée, puis cliquer sur Démarrer.
3. Ouvrir Radar direct pour suivre le balayage.
4. Ouvrir Éditeur de carte pour voir les observations.
5. Arrêter la session, puis utiliser Bibliothèque pour exporter la carte en ZIP.

Les données simulées sont identifiées comme telles dans les sessions et la barre d’état. Les observations sont enregistrées au fil de l’acquisition.

## Matériel

Voir [le guide utilisateur](MANUEL.md) pour le câblage, le téléversement et les essais physiques. Le firmware se trouve dans arduino/NexusRadar/NexusRadar.ino. La liaison utilise 115200 bauds par défaut.

## Organisation

| Dossier | Rôle |
|---|---|
| core/ | Géométrie, protocole, liaison série, simulation, stockage et état |
| interfaces/ | Fenêtre principale et pages |
| widgets/ | Affichage radar et carte |
| arduino/ | Programme embarqué |
| maps/ | Emplacement réservé aux cartes exportées manuellement |
| assets/ | Icônes de l’application |
| exports/ | Emplacement réservé aux exports manuels |
| config/ | Emplacement réservé aux exemples de configuration |
| scripts/ | Lancement, génération d’icônes et compilation |
| tests/ | Tests unitaires et graphiques |

La base active est stockée dans le dossier de données de l’utilisateur choisi par Qt. La variable NEXUS_DATA_DIR permet de choisir un autre dossier. Les paramètres et cartes sont conservés dans nexus.sqlite.

## Tests

~~~bash
python -m unittest discover -s tests -v
~~~

Utiliser le Python de l’environnement virtuel. Pour les tests graphiques sans écran, définir QT_QPA_PLATFORM=offscreen. Les tests graphiques sont ignorés si les dépendances Qt sont absentes. Le workflow GitHub Actions exécute les tests sur Windows, macOS et Linux avec Python 3.12.

## Compilation

Sous Windows, depuis PowerShell.

~~~powershell
.\scripts\build-windows.ps1
~~~

Sous macOS, depuis le terminal.

~~~bash
bash scripts/build-macos.sh
~~~

Le résultat apparaît dans dist/. Chaque application doit être compilée sur son système cible. La signature et la notarisation macOS ne sont pas incluses. Les dépendances de compilation figurent dans requirements-build.txt.

## GitHub

Créer un dépôt vide sur GitHub puis, dans ce dossier.

~~~bash
git init
git add .
git commit -m "Initialisation de NEXUS RADAR"
git branch -M main
git remote add origin https://github.com/VOTRE_COMPTE/NEXUS_RADAR.git
git push -u origin main
~~~

Remplacer VOTRE_COMPTE par le nom du compte et adapter le nom du dépôt si nécessaire. Les bases locales et environnements virtuels sont exclus par .gitignore.

## Limites

Le HC-SR04 fournit des observations incertaines dans un faisceau. Aucun mur n’est déduit automatiquement. Une absence d’écho ne prouve pas qu’une zone est libre. Les sessions supposent un capteur fixe dans un repère commun. Une comparaison exige de confirmer cette condition.

La traduction anglaise couvre la navigation, les commandes principales et les paramètres. Certains textes d’aide et messages restent en français. Les limites mécaniques doivent être adaptées au montage avant usage. La compilation Arduino et le fonctionnement physique demandent une vérification sur le matériel réel.

Voir [PROJECT_STATE.md](PROJECT_STATE.md) pour les résultats de validation.
