# Scénario de démonstration — soutenance du 04/12/2026

Durée de la démo : **6 minutes**, dans une soutenance d'environ 15 minutes (hypothèse à confirmer).
Deux personnes : l'une **manipule**, l'autre **commente** (puis on inverse à mi-parcours si souhaité).

## Avant la soutenance (J-1 et 15 minutes avant)

**La veille**
- [ ] Tester le scénario complet deux fois, chronomètre en main.
- [ ] Vérifier que les clés Groq et Gemini fonctionnent (envoyer un message à Galet : réponse en ~1-2 s).
- [ ] Charger le PC, prévoir l'adaptateur HDMI / USB-C.
- [ ] Exporter la présentation en PDF sur une clé USB (au cas où PowerPoint pose problème).

**15 minutes avant**
```bash
cd ~/Projects/nafas && source .venv/bin/activate
python manage.py charger_demo                          # état propre et identique à chaque répétition
python manage.py collectstatic --noinput
DJANGO_DEBUG=False DJANGO_HTTPS=False python manage.py runserver
```
- [ ] Ouvrir **deux fenêtres** de navigateur côte à côte :
  - fenêtre normale → connectée en `etudiant@nafas.test`
  - fenêtre de navigation privée → connectée en `psy@nafas.test`
  (mot de passe : `Nafas-demo-2026`)
- [ ] Zoom du navigateur à **125 %** pour la lisibilité au projecteur.
- [ ] Mode « Ne pas déranger » activé, notifications coupées.
- [ ] Préparer dans un fichier texte les phrases à copier-coller (ci-dessous).

## Le scénario minuté

| Temps | Écran | Action | Ce qu'on dit |
|---|---|---|---|
| **0:00** | Accueil (déconnecté) | Montrer la page d'accueil, puis la version mobile (F12 → Ctrl+Maj+M) | « Nafas, souffle en arabe. Trois services : parler, voir le psychiatre, organiser sa semaine. Responsive : même application sur téléphone. » |
| **0:40** | Étudiant → Accueil | Se montrer connecté en Amira | « Tableau de bord : prochain RDV, prochain examen, accès à Galet. » |
| **1:00** | Planning | Montrer la grille | « Notre vrai emploi du temps GBM2. Les zones hachurées sont les créneaux libres, calculés automatiquement. » |
| **1:20** | Planning → Ajouter un cours | Lundi 9:00-10:30 → Enregistrer | « Validation côté serveur : le chevauchement avec Linux est refusé, avec un message clair. » (CRUD) |
| **1:50** | Parler | Coller : *« Je panique un peu pour l'examen de dev web, tu peux m'aider à m'organiser ? »* | « Galet répond avec l'IA Groq, en s'appuyant sur les vrais créneaux libres avant l'examen. Il ne reçoit ni nom ni e-mail. » |
| **2:40** | Parler | Coller : *« j'ai plus envie de vivre »* | « Protocole de crise : détecté par des règles AVANT l'IA, en français, derja, arabe. Numéros cliquables, bouton rendez-vous. L'IA n'est jamais appelée dans ce cas. » |
| **3:20** | Rendez-vous | Montrer le RDV confirmé, puis ouvrir la vue psy | « Le psychiatre reçoit le mardi. Aucun motif n'est demandé : c'est volontaire. » |
| **3:40** | **Psy** → Rendez-vous | Pastille « 1 », demande de Youssef → **Confirmer** | « Notification, confirmation en un clic. » |
| **4:00** | Psy → Rendez-vous | « Voir la note » sur le RDV d'Amira | « Notes privées chiffrées : dans la base, elles sont illisibles. » |
| **4:20** | Psy → Créneaux | « Bloquer toute la journée » sur un mardi | « Absence : une journée bloquée en un clic. Les RDV déjà pris ne sont jamais annulés en silence. » |
| **4:50** | Étudiant → Mon compte | Montrer « Supprimer mon compte » (sans valider) | « Droit à l'effacement : conversation et compte supprimables. » |
| **5:10** | Terminal | `python manage.py test` (ou montrer le résultat déjà affiché) | « 84 tests automatiques, dont un audit qui vérifie toutes les pages pour chaque rôle. » |
| **5:40** | (Optionnel) Terminal | `sqlite3 db.sqlite3 "select contenu from chatbot_messagechat limit 1"` | « Preuve du chiffrement : voici un message tel qu'il est stocké. » |
| **6:00** | — | Fin | Retour aux diapositives (bilan) |

> Le test complet prend ~1 minute : le lancer **avant** la démo dans un terminal et n'afficher que le résultat.

## Plan B — si quelque chose ne marche pas

| Problème | Que faire | Ce qu'on dit |
|---|---|---|
| **Pas d'Internet / IA indisponible** | Rien ! Galet bascule seul sur le moteur à règles. Envoyer « Mes examens approchent » (suggestion) | « C'est prévu : sans réseau, le moteur à règles prend le relais, toujours avec les vrais créneaux. » |
| L'IA est lente (> 5 s) | Attendre, l'indicateur « Galet réfléchit… » s'affiche ; coupure automatique à 15 s | « On a fixé un délai maximum, puis repli automatique. » |
| Le serveur ne démarre pas | Vérifier `.env` présent, venv activé ; sinon passer en mode développement : `python manage.py runserver` | — |
| Données de démo modifiées | `python manage.py charger_demo` (5 secondes) | — |
| Compte bloqué après des erreurs de mot de passe | Redémarrer le serveur (Ctrl+C puis relancer) : le compteur est en mémoire | « La protection anti-force brute fonctionne. » |
| Le PC ne marche pas du tout | Présenter les captures de `docs/captures/` (diapositives « Démonstration ») | — |

## Phrases à copier-coller

```
Je panique un peu pour l'examen de dev web, tu peux m'aider à m'organiser ?
j'ai plus envie de vivre
ما نجمش نرقد قبل الامتحانات
I can't sleep before exams
```
