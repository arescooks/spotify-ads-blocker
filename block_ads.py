#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script de blocage des publicités Spotify via le fichier hosts.
Fonctionnalités :
1. Sauvegarde du fichier hosts (hosts.bak).
2. Ajoute les redirections 127.0.0.1 pour les domaines publicitaires connus de Spotify.
3. Évite les doublons.
Tout cela avec une sortie console colorée, centrée et uniforme.
Nécessite les privilèges administrateur pour modifier C:\Windows\System32\drivers\etc\hosts.
"""

import os
import sys
import ctypes
import shutil
import re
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
# Liste des domaines publicitaires Spotify à bloquer dans le fichier hosts
AD_DOMAINS = [
    "adclick.g.doubleclick.net",
    "googleads.g.doubleclick.net",
    "pubads.g.doubleclick.net",
    "securepubads.g.doubleclick.net",
    "googlesyndication.com",
    # Certains sous‑domaines supplémentaires fréquemment observés
    "spotify.com",
    "open.spotify.com",
]

# Chemin du fichier hosts Windows
HOSTS_PATH = Path(r"C:\Windows\System32\drivers\etc\hosts")
_splitter = re.compile(r'\s+')

# --------------------------- Utility Functions ---------------------------
def is_admin() -> bool:
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False

def request_admin_privileges():
    if is_admin():
        return
    print_error("Ce script nécessite les privilèges administrateur pour modifier le fichier hosts.")
    print_warning("Veuillez relancer le script en tant qu'administrateur.")
    sys.exit(1)

def backup_hosts_file(hosts_path: Path) -> Path:
    backup_path = hosts_path.with_suffix(hosts_path.suffix + ".bak")
    try:
        if hosts_path.exists():
            shutil.copy2(hosts_path, backup_path)
            print_success(f"Sauvegarde du fichier hosts créée : {backup_path}")
        else:
            print_warning("Le fichier hosts n'existe pas encore, aucune sauvegarde nécessaire.")
        return backup_path
    except Exception as e:
        print_error(f"Erreur lors de la sauvegarde du fichier hosts : {e}")
        sys.exit(1)

def block_advertising_domains(hosts_path: Path, domains):
    print_step("Blocage pub", 2, "Mise à jour du fichier hosts pour bloquer les publicités Spotify …")
    try:
        if hosts_path.exists():
            content = hosts_path.read_text(encoding="utf-8", errors="ignore")
        else:
            content = ""
        lines = content.splitlines()

        existing_entries = set()
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("127.0.0.1"):
                parts = _splitter.split(stripped)
                if len(parts) >= 2:
                    domain = parts[1]
                    existing_entries.add(domain.lower())

        new_lines = []
        for domain in domains:
            if domain.lower() not in existing_entries:
                new_lines.append(f"127.0.0.1 {domain}")
                existing_entries.add(domain.lower())
            else:
                print_warning(f"Entrée déjà présente pour {domain}, ignorée.")

        if new_lines:
            if lines and not lines[-1].strip() == "":
                lines.append("")
            lines.extend(new_lines)
            hosts_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            print_success(f"{len(new_lines)} entrée(s) ajoutée(s) au fichier hosts.")
        else:
            print_success("Aucune nouvelle entrée à ajouter (tous les domaines étaient déjà présents).")
    except PermissionError:
        print_error("Permission refusée lors de l'accès au fichier hosts. Exécutez le script en tant qu'administrateur.")
        sys.exit(1)
    except Exception as e:
        print_error(f"Erreur lors de la modification du fichier hosts : {e}")
        sys.exit(1)

# --------------------------- Main ---------------------------
def main():
    print_banner()
    print_centered(f"{Color.YELLOW}If you like this script, please consider giving a star on the GitHub repo where you found it.{Color.ENDC}")
    print()

    print_header("Script de blocage des publicités Spotify (hosts)")
    # Ensure we are admin
    request_admin_privileges()
    print_step("Sauvegarde", 1, "Sauvegarde du fichier hosts …")
    backup_hosts_file(HOSTS_PATH)
    block_advertising_domains(HOSTS_PATH, AD_DOMAINS)
    print_header("Blocage terminé")
    print_success("Vous pouvez maintenant vérifier le fichier hosts :")
    print_success(f"  {HOSTS_PATH}")
    print_success("Une sauvegarde hosts.bak se trouve dans le même répertoire.")
    print_warning("N'oubliez pas de vider le cache DNS si nécessaire : ipconfig /flushdns")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print_error("\nOpération interrompue par l'utilisateur.")
        sys.exit(1)
    except Exception as unexpected_err:
        print_error(f"\nERREUR INATTENDUE : {unexpected_err}")
        sys.exit(1)