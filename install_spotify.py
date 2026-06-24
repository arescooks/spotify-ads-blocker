#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script d'installation de Spotify (sans blocage des publicités).
Fonctionnalités :
1. Télécharge l'installateur officiel de Spotify.
2. Lance l'installation silencieuse (/Silent).
3. Ferme le processus Spotify.exe s'il se lance automatiquement.
4. Demande élévation de privilèges uniquement pour :
   - Déplacer le dossier installé depuis %APPDATA%\Spotify vers un dossier choisi.
   - Créer un lien symbolique (junction) de %APPDATA%\Spotify vers ce nouveau dossier.
Tout cela avec une sortie console colorée, centrée et uniforme.
"""

import os
import sys
import ctypes
import subprocess
import shutil
import urllib.request
import tempfile
import time
from pathlib import Path

# ---------------------------- Terminal width & centering ---------------------------
def get_term_width():
    try:
        return shutil.get_terminal_size(fallback=(80, 20)).columns
    except Exception:
        return 80

TERM_WIDTH = get_term_width()

def center(text: str) -> str:
    """Return text centered within TERM_WIDTH."""
    if len(text) >= TERM_WIDTH:
        return text
    padding = (TERM_WIDTH - len(text)) // 2
    return " " * padding + text

# ---------------------------- ASCII Art ---------------------------
ASCII_ART = r"""                  ‚.,       '          ,. -  .,                   '        ,_,.‚                       ,. -,
              ;’   '·‚.,           ,' ,. -  .,  `' ·,               ,.·'´  ,. , ``;\            ,.·'´,    ,'\
            .´  .-‚   ";\         '; '·~;:::::'`,   ';          .´   ;´"::::\`'´ \'\      ,·'´ .·´'´-·'´::::\'
           /   /:\:';   ;:’\        ;   ,':\::;:´  .·´::\'       /   ,'::\::::::\::::\:’    ;    ';:::\::\::;:'
         ,'  ,'::::'\';   ;::';      ;  ·'-·'´,.-·'´:::::::';     ;   ;:;:-·’~^ª*’;\’´     \·.    `·;:'-·'´
     ,.-·'  '·~^*'´¨   ;::;`   ;´    ':,´:::::::::::·´'      ;  ,.-·:*'´¨’`*´\::\       \:`·.   '`·,  '
     ':,  ,·:²*´¨¯'`;  ;::';     ';  ,    `·:;:-·'´          ;   ;\:::::::::::::'\;’         `·:'`·,   \'
     ,'  / \:::::::::’;   ;::;     ; ,':\'`:·.,  ` ·.,         ;  ;'_\_:;::’-·^*’;\'         ,.'-:;'  ,·\
    ,' ,'::::\·²*'´¨¯':,'\·;'     \·-;::\:::::'`:·-.,';       ';    ‚  ‚.‚-·:*'´::\:'\    ,·'´     ,.·´:::'\
    \`¨\::/           \:·\'       \::\:;'` ·:;:::::\::\'      \`*´ ¯\::::::::::::\;'    \`*'´\::::::::;·'‘
     \'°\;'              \;'         '·-·'       `' · -':::''       \::::\;;::-·^*’´        \::::\:;:·´
      `¨''                '                                        `*´¯'                    '`*'´‘             """

# ---------------------------- ANSI Colors ---------------------------
class Color:
    HEADER = '\033[95m'      # Magenta
    BLUE = '\033[94m'        # Blue
    CYAN = '\033[96m'        # Cyan
    GREEN = '\033[92m'       # Green
    YELLOW = '\033[93m'      # Yellow
    RED = '\033[91m'         # Red
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_centered(text, color=Color.ENDC, bold=False):
    """Print a line centered, with optional color and bold."""
    if bold:
        text = Color.BOLD + text + Color.ENDC
    print(color + center(text) + Color.ENDC)

def print_header(text):
    print_centered('=' * 60, Color.HEADER, bold=True)
    print_centered(text, Color.HEADER, bold=True)
    print_centered('=' * 60, Color.HEADER, bold=True)

def print_step(step_num, total, text):
    print_centered(f"[{step_num}/{total}] {text}", Color.CYAN)

def print_success(text):
    print_centered(f"[✓] {text}", Color.GREEN)

def print_warning(text):
    print_centered(f"[!] {text}", Color.YELLOW)

def print_error(text):
    print_centered(f"[✗] {text}", Color.RED)

def print_banner():
    for line in ASCII_ART.splitlines():
        print_centered(line, Color.CYAN)

# ---------------------------- Constants ---------------------------
SPOTIFY_INSTALLER_URL_PRIMARY = "https://download.scdn.co/SpotifySetup.exe"
SPOTIFY_INSTALLER_URL_SECONDARY = "https://scdn.co/"  # redirect to SpotifySetup.exe
AD_DOMAINS = []  # not used here, but kept for potential reuse
DEFAULT_SPOTIFY_PATH = Path(os.getenv("APPDATA")) / "Spotify"

# --------------------------- Utility Functions ---------------------------
def is_admin() -> bool:
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False

def elevate_if_needed():
    if is_admin():
        return
    params = " ".join([f'"{arg}"' for arg in sys.argv])
    elevated_params = f'{params} --admin-tasks'
    try:
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, f'"{__file__}" {elevated_params}', None, 1
        )
    except Exception as e:
        print_error(f"Échec de l'élévation : {e}")
    sys.exit(0)

def ask_install_folder() -> Path:
    while True:
        raw = input(f"{Color.BOLD}Entrez le chemin complet du dossier où vous souhaitez installer Spotify "
                    f"(exemple : D:\\Logiciels\\Spotify) : {Color.ENDC}").strip()
        if not raw:
            print_warning("Chemin vide, veuillez réessayer.")
            continue
        path = Path(raw).expanduser().resolve()
        try:
            path.mkdir(parents=True, exist_ok=True)
            return path
        except Exception as e:
            print_error(f"Impossible d'utiliser ce chemin : {e}")
            print_warning("Veuillez entrer un autre chemin.")

def download_file(url: str, destination: Path) -> Path:
    urls_to_try = [url]
    if url == SPOTIFY_INSTALLER_URL_PRIMARY:
        urls_to_try.append(SPOTIFY_INSTALLER_URL_SECONDARY)
    elif url == SPOTIFY_INSTALLER_URL_SECONDARY:
        urls_to_try.append(SPOTIFY_INSTALLER_URL_PRIMARY)

    last_error = None
    for attempt_url in urls_to_try:
        try:
            print_step("Téléchargement", 1, f"Téléchargement de {attempt_url} …")
            with urllib.request.urlopen(attempt_url, timeout=30) as response, open(destination, "wb") as out_file:
                shutil.copyfileobj(response, out_file)
            print_success(f"Téléchargement terminé : {destination}")
            return destination
        except Exception as e:
            print_warning(f"Tentative échouée pour {attempt_url} : {e}")
            last_error = e
    print_error(f"Échec du téléchargement après plusieurs tentatives : {last_error}")
    sys.exit(1)

def run_silent_installer(installer_path: Path):
    print_step("Installation", 2, "Lancement de l'installation silencieuse de Spotify …")
    try:
        subprocess.run(
            [str(installer_path), "/Silent"],
            check=True,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        print_success("Installation terminée.")
    except subprocess.CalledProcessError as e:
        print_error(f"Erreur lors de l'exécution de l'installateur : {e}")
        sys.exit(1)

def kill_spotify_process():
    print_step("Processus", 3, "Vérification de la présence du processus Spotify.exe …")
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Spotify.exe"],
            capture_output=True,
            text=True,
            check=False,
        )
        if "Spotify.exe" in result.stdout:
            print_warning("Processus Spotify.exe trouvé, tentative d'arrêt …")
            subprocess.run(
                ["taskkill", "/F", "/IM", "Spotify.exe"],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            print_success("Processus arrêtés.")
        else:
            print_success("Aucun processus Spotify.exe en cours.")
    except Exception as e:
        print_warning(f"Erreur lors de la vérification/arrêt du processus : {e}")

def move_spotify_folder(source: Path, destination: Path):
    print_step("Déplacement", 4, f"Déplacement du dossier Spotify de {source} vers {destination} …")
    try:
        if not source.exists():
            print_warning(f"Le dossier source {source} n'existe pas. Peut‑être l'installation a échoué.")
            return
        destination.mkdir(parents=True, exist_ok=True)
        for item in source.iterdir():
            dest_item = destination / item.name
            if dest_item.exists():
                if dest_item.is_dir():
                    shutil.rmtree(dest_item)
                else:
                    dest_item.unlink()
            shutil.move(str(item), str(dest_item))
        source.rmdir()
        print_success("Déplacement terminé.")
    except Exception as e:
        print_error(f"Erreur lors du déplacement du dossier Spotify : {e}")
        sys.exit(1)

def create_symlink(link_path: Path, target_path: Path):
    print_step("Lien", 5, f"Création d'un lien symbolique (junction) :\n  {link_path}  -->  {target_path}")
    try:
        if link_path.exists():
            if link_path.is_symlink():
                link_path.unlink()
            else:
                shutil.rmtree(link_path)
        subprocess.run(
            ["cmd", "/c", "mklink", "/D", str(link_path), str(target_path)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        print_success("Lien symbolique créé avec succès.")
    except subprocess.CalledProcessError as e:
        print_error(f"Erreur lors de la création du lien symbolique : {e}")
        sys.exit(1)
    except Exception as e:
        print_error(f"Erreur inattendue lors de la création du lien : {e}")
        sys.exit(1)

# --------------------------- Main ---------------------------
def main():
    print_banner()
    print_centered(f"{Color.YELLOW}If you like this script, please consider giving a star on the GitHub repo where you found it.{Color.ENDC}")
    print()

    print_header("Script d'installation personnalisée de Spotify")
    # Detect admin mode flag
    admin_mode = "--admin-tasks" in sys.argv
    if admin_mode:
        sys.argv = [arg for arg in sys.argv if arg != "--admin-tasks"]
    # Ask folder (needed in both modes)
    install_dir = ask_install_folder()
    print_centered(f"{Color.BOLD}→ Dossier d'installation choisi : {install_dir}{Color.ENDC}")
    print()
    if admin_mode:
        # Already elevated: perform only admin‑required steps
        move_spotify_folder(DEFAULT_SPOTIFY_PATH, install_dir)
        create_symlink(DEFAULT_SPOTIFY_PATH, install_dir)
        print_header("Installation terminée (mode admin)")
        print_success("Vous pouvez maintenant lancer Spotify depuis le menu Démarrer.")
        print_success(f"L'installation réelle se trouve dans : {install_dir}")
        print_success(f"Un lien symbolique pointe depuis : {DEFAULT_SPOTIFY_PATH} vers ce dossier.")
    else:
        # User mode: download + install, then elevate for admin tasks
        temp_dir = Path(tempfile.gettempdir())
        installer_path = temp_dir / "SpotifySetup.exe"
        download_file(SPOTIFY_INSTALLER_URL_PRIMARY, installer_path)
        run_silent_installer(installer_path)
        time.sleep(3)  # allow Spotify to possibly launch
        kill_spotify_process()
        print_header("Étapes utilisateur terminées")
        print_warning("Les étapes suivantes nécessitent des privilèges administrateur :")
        print_warning("  • Déplacement du dossier depuis %APPDATA%\\Spotify")
        print_warning("  • Création du lien symbolique (junction)")
        print_warning("Le script va maintenant se relancer en mode admin …\n")
        elevate_if_needed()  # does not return

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print_error("\nOpération interrompue par l'utilisateur.")
        sys.exit(1)
    except Exception as unexpected_err:
        print_error(f"\nERREUR INATTENDUE : {unexpected_err}")
        sys.exit(1)