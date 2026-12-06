# Manhwa Reader FR — version préparée pour iPhone

## Ce que contient cette version
- Interface de lecture verticale adaptée au téléphone.
- Manifest PWA, icônes PNG iPhone/Android et service worker.
- Modèle de déploiement Docker pour Render.
- API Python : récupération de pages publiques, OCR et traduction.

## Installation sur iPhone
1. Déploie le dossier `manhwa_reader_fr` sur un hébergeur compatible Docker avec HTTPS (le fichier `render.yaml` prépare un déploiement Render).
2. Attends que le service soit prêt et ouvre son URL HTTPS dans **Safari** sur l’iPhone.
3. Touche **Partager** (carré avec flèche vers le haut).
4. Choisis **Sur l’écran d’accueil** puis **Ajouter**.
5. Ouvre l’icône **Manhwa FR** depuis l’écran d’accueil.

Le ZIP ne peut pas s'installer directement comme une app iOS : Apple exige une adresse web HTTPS pour une PWA. Je ne peux pas publier le service dans ton compte d'hébergement à ta place.

## Déploiement Render
- Crée un nouveau dépôt Git avec le contenu du dossier `manhwa_reader_fr`.
- Dans Render, choisis **New > Blueprint** et connecte le dépôt.
- Render détecte `render.yaml`. Lance le déploiement et récupère l'URL HTTPS.
- Le plan `starter` est indiqué car Chromium + EasyOCR demandent nettement plus de mémoire qu'un petit hébergement gratuit. Vérifie le prix actuel avant de valider.

## Utilisation
Colle l'URL d'un chapitre public, choisis la langue source et touche « Traduire et lire ».

## Limites honnêtes
- La récupération dépend du site, de son lecteur et de ses protections. Certains sites ne fonctionneront pas.
- Le serveur ne contourne pas les connexions, paywalls, CAPTCHA ou protections anti-bot.
- La traduction dépend de LibreTranslate (service externe, disponibilité et limites variables).
- L'OCR et le masquage du texte sont approximatifs : les bulles complexes ou fonds illustrés peuvent donner un rendu imparfait.
- L'application doit rester hébergée et le serveur doit être actif pour traduire. Le cache PWA garde l'interface, pas les chapitres déjà traités.
- N'utilise que des contenus auxquels tu as légalement accès.

## Lancement local
Voir les commandes du prototype d'origine dans le README précédent si tu développes sur ordinateur.
