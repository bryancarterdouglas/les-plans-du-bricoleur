# Les plans du bricoleur, pour Umbrel

Magasin d'applications communautaire pour Umbrel : il ajoute l'appli « Les plans du bricoleur ».
Le site marche hors ligne (appli installable) et reçoit, si l'utilisateur le veut, les plans créés.

## Installer
1. Crée un dépôt GitHub public (par exemple `plans-bricoleur-umbrel`) et envoie-y tout le contenu de ce dossier
   (`umbrel-app-store.yml`, le dossier `bricoleur-plans`, ce README).
2. Sur Umbrel : App Store, menu « ⋯ » en haut à droite, « Community App Stores », « Add », colle l'adresse du dépôt.
3. Le magasin « Les plans du bricoleur » apparaît : installe l'appli. Elle s'ouvre sur `http://umbrel.local:8088`.

## Voir les plans reçus
Ouvre `http://umbrel.local:8088/admin`. Le mot de passe est créé au premier démarrage ; pour le lire (SSH ou terminal d'Umbrel) :

    sudo cat ~/umbrel/app-data/bricoleur-plans/data/admin_token.txt

Les plans sont gardés dans `~/umbrel/app-data/bricoleur-plans/data/plans.jsonl`.

## Adresse HTTPS (obligatoire pour l'installation sur téléphone et le hors ligne)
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
Remplace `bricoleur-plans/www/index.html` dans le dépôt, change `lpb-v2` en `lpb-v3` dans `www/sw.js`,
monte `version` dans `umbrel-app.yml` et mets le même numéro dans `index.html` (`<span id="appVer">`, en bas de la page). Umbrel propose alors la mise à jour.
Pour mettre aussi à jour le site HTTPS (GitHub Pages), depuis le dossier du dépôt :

    git push origin $(git subtree split --prefix bricoleur-plans/www main):refs/heads/gh-pages --force
