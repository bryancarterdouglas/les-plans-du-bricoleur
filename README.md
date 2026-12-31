# Les plans du bricoleur, pour Umbrel

Créateur : **Bryan-Carter Douglas**, chaudronnier soudeur.

Magasin d'applications communautaire pour Umbrel : il ajoute l'appli « Les plans du bricoleur ».
Le site marche hors ligne (appli installable) et reçoit, si l'utilisateur le veut, les plans créés.

Toutes les mises à jour depuis le début : [historique du travail réalisé](HISTORIQUE.md).

## Installer
1. Crée un dépôt GitHub public (par exemple `plans-bricoleur-umbrel`) et envoie-y tout le contenu de ce dossier
   (`umbrel-app-store.yml`, le dossier `bricoleur-plans`, ce README).
2. Sur Umbrel : App Store, menu « ⋯ » en haut à droite, « Community App Stores », « Add », colle l'adresse du dépôt.
3. Le magasin « Les plans du bricoleur » apparaît : installe l'appli. Elle s'ouvre sur `http://umbrel.local:8088`.

## Voir les plans reçus
Ouvre `http://umbrel.local:8088/admin`. Le mot de passe est créé au premier démarrage ; pour le lire (SSH ou terminal d'Umbrel) :

    sudo cat ~/umbrel/app-data/bricoleur-plans/data/admin_token.txt

Les plans sont gardés dans `~/umbrel/app-data/bricoleur-plans/data/plans.jsonl`.

## Adresse HTTPS (obligatoire pour l'installation sur téléphone, le hors ligne et « Voir en vrai »)
En `http://umbrel.local:8088`, le navigateur ne peut pas garder l'appli pour le hors ligne.
Pour l'installer sur un PC ou un téléphone et s'en servir sans internet, ouvre l'adresse HTTPS du site :

**https://bryancarterdouglas.github.io/les-plans-du-bricoleur/**

Chrome (PC Ubuntu, Android) : icône « Installer » dans la barre d'adresse, ou menu ⋮ puis « Installer l'appli ».
iPhone : Partager puis « Sur l'écran d'accueil ». Ouvre-la une fois avec internet : ensuite, elle marche sans.
Ce site est publié par GitHub Pages depuis la branche `gh-pages` (copie du dossier `bricoleur-plans/www`).
L'envoi des plans vers Umbrel ne marche que depuis l'adresse Umbrel.

Autre solution, sur le Raspberry : Tailscale Funnel. En SSH :

    curl -fsSL https://tailscale.com/install.sh | sh
    sudo tailscale up
    sudo tailscale funnel --bg 8088

Tailscale affiche une adresse `https://…ts.net` : c'est l'adresse publique du site, à ouvrir sur ton téléphone
(Android : « Installer l'appli » ; iPhone : Partager puis « Sur l'écran d'accueil »).
Il faut activer « HTTPS » et « Funnel » dans la console Tailscale (le message te l'indique).

## Mettre à jour le site
L'appli Umbrel est une image Docker (`ghcr.io/bryancarterdouglas/les-plans-du-bricoleur`), construite par GitHub à chaque changement.
Umbrel ne recopie pas les fichiers `www/` et `server.py` lors d'une mise à jour : c'est pour ça qu'ils sont dans l'image.

1. Modifie les fichiers, monte le numéro dans `index.html` (`<span id="appVer">`, en bas de la page) et le `lpb-vN` de `www/sw.js`, puis envoie sur `main`.
2. Attends que la construction « Image Umbrel » soit verte (onglet Actions de GitHub).
3. Mets ce même numéro dans `docker-compose.yml` (l'image) et dans `umbrel-app.yml` (`version`), puis envoie sur `main`. Umbrel propose alors la mise à jour.
Pour mettre aussi à jour le site HTTPS (GitHub Pages), depuis le dossier du dépôt :

    git push origin $(git subtree split --prefix bricoleur-plans/www main):refs/heads/gh-pages --force

## Licence
© 2026 Bryan-Carter Douglas, chaudronnier soudeur.

Code : GNU GPL version 3 (fichier `LICENSE`). Lecture des DWG : GNU LibreDWG, par libredwg-web (voir `bricoleur-plans/www/dwg/SOURCE.txt`).
Les vidéos, les images et les textes restent à leur auteur.
