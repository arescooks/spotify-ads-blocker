# Scripts d'installation personnalisée de Spotify et de blocage des publicités

Ce dépôt contient deux scripts Python indépendants, chacun avec une sortie console colorée et structurée :

1. **`install_spotify_custom.py`** – Télécharge, installe Spotify, déplace le dossier d'installation hors de `%APPDATA%` et crée un lien symbolique (junction) pour maintenir la compatibilité.
2. **`block_ads.py`** – Sauvegarde puis modifie le fichier `hosts` de Windows afin de bloquer les domaines publicitaires connus de Spotify.

Les deux scripts sont conçus pour s'exécuter sous Windows avec Python 3.x. Ils nécessitent les privilèges administrateur uniquement pour les opérations qui y sont obligatoires (déplacement du dossier, création du lien, modification du fichier hosts). La partie téléchargement/installation peut être effectuée en tant qu'utilisateur standard.

---

## Prérequis

- Windows 10/11 (ou toute version prenant en charge les junctions NTFS).
- Python 3.x installé et accessible depuis la ligne de commande (`python` ou `py`).
- Connexion Internet pour télécharger l'installateur de Spotify.
- Pour exécuter les parties nécessitant des droits administrateur, lancer le script **depuis une console élevée** (ou laisser le script s'élever lui‑même via UAC).

---

## Utilisation

### 1. Installation de Spotify

```powershell
# Ouvrir PowerShell ou CMD en tant qu'utilisateur standard (pas besoin d'admin pour commencer)
cd C:\Users\GERMAIN\Desktop\polymarket\V9
python install_spotify_custom.py
```

**Déroulement :**

1. Le script vous demande le chemin d'installation personnalisé (ex. `D:\Logiciels\Spotify`).
2. Il télécharge l'installateur officiel depuis `https://download.scdn.co/SpotifySetup.exe` (avec secours vers `https://scdn.co/`).
3. Lance l'installation silencieuse (`/Silent`).
4. Tue le processus `Spotify.exe` s'il se lance automatiquement.
5. Puis il se relance avec élévation dPrivileges (UAC) pour :
   - Déplacer le dossier `%APPDATA%\Spotify` vers le dossier choisi.
   - Créer un junction (`mklink /D`) de `%APPDATA%\Spotify` vers ce nouveau dossier.
6. À la fin, un résumé coloré indique le chemin d'installation réel et l'emplacement du lien.

> **Remarque** : Si vous préférez effectuer vous‑même l'élévation, ouvrez une console **en tant qu'administrateur** et relancez le script avec l'argument `--admin-tasks` :
> ```powershell
> python install_spotify_custom.py --admin-tasks
> ```
> Dans ce cas, le script supposera que vous avez déjà fourni le chemin d'installation lors de l'exécution précédente.

### 2. Blocage des publicités (hosts)

Après avoir installé Spotify (ou à tout moment), exécutez :

```powershell
# Cette étape nécessite des droits administrateur dès le départ
python block_ads.py
```

**Déroulement :**

1. Le script vérifie que vous êtes administrateur (ou vous invite à relancer en admin).
2. Sauvegarde le fichier hosts existant en `hosts.bak` dans le même répertoire.
3. Ajoute les lignes `127.0.0.1 <domaine>` pour chaque domaine publicitaire connu, en évitant les doublons.
4. Affiche un récapitulatif coloré et vous rappelle de vider le cache DNS si nécessaire (`ipconfig /flushdns`).

---

## Sortie console améliorée

Les deux scripts utilisent des couleurs ANSI pour offrir une expérience claire :

- **En-tête** (`=====`) en cyan gras.
- **Étapes** numérotées en cyan.
- **Succès** en vert avec ✓.
- **Avertissements** en jaune avec !.
- **Erreurs** en rouge avec ✗.

Ces couleurs fonctionnent dans les terminaux Windows modernes (PowerShell, Windows Terminal, CMD avec activation du traitement VT). Si votre terminal ne supporte pas les couleurs, les messages restent lisibles sans elles.

---

## Réversibilité

### Annuler le déplacement du dossier et le junction

1. Supprimez le junction (en tant qu'administrateur) :
   ```powershell
   rmdir "%APPDATA%\Spotify"
   ```
2. Restaurez le contenu depuis votre dossier d'installation personnalisé :
   ```powershell
   move /Y "D:\Logiciels\Spotify\*" "%APPDATA%\Spotify"
   rmdir /S /Q "D:\Logiciels\Spotify"
   ```
   (Ajustez le chemin selon votre choix.)

### Restaurer le fichier hosts

- Remplacez le fichier hosts actuel par sa sauvegarde :
  ```powershell
  copy /Y "%SystemRoot%\System32\drivers\etc\hosts.bak" "%SystemRoot%\System32\drivers\etc\hosts"
  ```
- Ou éditez manuellement le fichier pour retirer les lignes ajoutées.

### Gestion des mises à jour de Spotify

Spotify se met à jour automatiquement et peut écraser le junction ou restaurer son emplacement d'origine. Pour conserver votre personnalisation :

- **Option 1** : Relancez périodiquement `install_spotify_custom.py` (il déplacera et recréera le junction à chaque exécution).
- **Option 2** : Bloquez les domaines de mise à jour de Spotify dans le fichier hosts (ajoutez‑les à la liste `AD_DOMAINS` dans `block_ads.py` puis relancez ce script).

---

## Licence

Ces scripts sont fournis **en l'état**, sans garantie d'aucune sorte. Vous êtes libres de les modifier et de les utiliser à des fins personnelles. Toute utilisation visant à contourner des restrictions de licence ou à accéder à du contenu payant sans autorisation est interdite.

---

*Créé avec ❤️ pour la communauté.*