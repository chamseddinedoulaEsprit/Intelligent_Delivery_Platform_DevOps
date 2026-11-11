# Validation finale

| Élément | Emplacement |
|---|---|
| Exigences de l'évaluation et suivi des livrables | [exigences-evaluation.md](exigences-evaluation.md) |
| Présentation de soutenance (React + Vite) | [presentation/](presentation/) |

## Présentation

### Lancer en mode développement

Dans PowerShell :

```powershell
cd "validation final\presentation"
npm install          # une seule fois
npm run dev          # ouvre http://localhost:5173
```

Les modifications des fichiers `src/` s'affichent immédiatement dans le navigateur.

### Version pour le jour J (hors ligne)

```powershell
npm run build
```

La commande produit **un seul fichier**, `presentation\dist\index.html`, qui contient le code, les styles et la police. On l'ouvre par double-clic, **sans Internet ni serveur**. Copie-le aussi sur une clé USB.

### Pendant la soutenance

| Touche | Action |
|---|---|
| → · Espace · Entrée | suivant (étape de la diapositive, puis diapositive suivante) |
| ← | précédent |
| F · bouton « Full screen » (barre du bas) · bouton « Start in full screen » (diapositive de titre) | plein écran ; Échap ou « Exit full screen » pour en sortir |
| L | pointeur laser (point rouge qui suit la souris ; Échap pour l'enlever) |
| O | vue d'ensemble des diapositives |
| Clic sur un chapitre (barre du haut) | aller directement à cette partie |
| T | thème clair / sombre (clair conseillé pour un projecteur dans une salle éclairée) |
| N | notes de l'orateur |
| C · R | chronomètre de 15 min : pause · remise à zéro (il démarre à la première avancée) |
| ? | aide |

### Poster

Le poster (A2 portrait, une seule page) est généré par un script :

```powershell
cd "validation final\presentation"
node poster\build-poster.mjs
```

La commande produit :
- `poster\IDP-poster-A2.pdf`, à imprimer ;
- `poster\IDP-poster-A2.png` ;
- `public\poster.png`, utilisé par la diapositive Marketing, où un clic l'agrandit en plein écran.

Après une modification du poster, relancer `npm run build` pour mettre à jour la présentation.

### Ajouter la vidéo de démo, la vidéo commerciale et le poster

1. Copier les fichiers dans `presentation/public/`, par exemple `demo.mp4`, `promo.mp4` et `poster.png`.
2. Mettre leurs noms dans `presentation/src/config.js` : `demoVideo: 'demo.mp4'`, `promoVideo: 'promo.mp4'`, `poster: 'poster.png'`.
3. Lancer `npm run build`. Les fichiers sont copiés à côté de `dist/index.html`, et il faut garder tout le dossier `dist/` ensemble sur la clé USB.

Tant qu'un nom reste vide, la diapositive affiche un cadre de remplacement à la place.

### Modifier le contenu

- Noms de l'équipe et de l'encadrant : `presentation/src/config.js`.
- Texte des diapositives : `presentation/src/slides.jsx`. Une diapositive = un objet `{ title, steps, notes, render }`.
- Blocs interactifs (architecture, Agent, garde-fous, chemin critique) : `presentation/src/components.jsx`.
- Couleurs et tailles : `presentation/src/styles.css`. Les variables sont au début du fichier.

### Choix de lisibilité pour le projecteur

- Police **Atkinson Hyperlegible**, conçue pour la lisibilité. Elle est incluse dans le fichier, donc aucune connexion n'est nécessaire.
- Texte de **28 px minimum** sur une scène de 1600 × 900 qui s'adapte à toute résolution, avec des titres de 60 px.
- **Contraste élevé :** environ 18:1 pour le texte et 9:1 pour le texte secondaire. Aucune graisse fine et aucun texte sur une image.
- Un état n'est jamais indiqué par la seule couleur : il y a toujours une icône et un mot (✓ / ✕).
- Les animations sont désactivées si le système demande moins d'animations.
