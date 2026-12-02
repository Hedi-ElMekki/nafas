# Questions probables du jury — éléments de réponse

Réponses courtes à adapter avec vos mots. Les fichiers cités permettent de montrer le code si on vous le demande.

## Choix techniques

**Pourquoi Django et pas React, Flask ou Laravel ?**
Django est « batteries incluses » : authentification, sessions, hachage des mots de passe, ORM, migrations, administration
et protections CSRF/XSS sont fournis et activés par défaut. Pour des données de santé et un délai court, c'est le choix le
plus sûr. React + API aurait demandé deux applications, des jetons JWT et la gestion du CORS. Flask aurait demandé
d'assembler ces briques nous-mêmes. Laravel : PHP non maîtrisé par l'équipe.

**Quelles sont les limites de Django ?**
Plus lourd que Flask pour un petit projet ; interface moins dynamique qu'une application React (compensé par HTMX) ;
le rendu côté serveur demande un aller-retour par action. SQLite ne convient pas à une forte charge simultanée.

**Expliquez l'architecture MVT.**
Le **Modèle** décrit les données (une classe = une table), la **Vue** contient la logique (reçoit la requête, appelle les
services, choisit le gabarit), le **Template** produit le HTML. Les routes (`urls.py`) relient une adresse à une vue.
On a ajouté une couche **services** pour les règles métier (voir `docs/GUIDE_PROJET.md` §3).

**Pourquoi HTMX ?**
Pour le chat : envoyer un message sans recharger la page, avec une seule bibliothèque légère et sans écrire d'application
JavaScript. Le serveur renvoie directement le HTML des nouvelles bulles. Sans JavaScript, le formulaire marche quand même.

**Pourquoi SQLite ? Et en production ?**
Un seul fichier, rien à installer, parfait pour une démo. Grâce à l'ORM, passer à PostgreSQL ne demande que de modifier
le bloc `DATABASES` de `settings.py` : aucune requête n'est écrite en SQL.

**Comment avez-vous modélisé la base ? Où est le CRUD ?**
7 tables (schéma `docs/schemas/modele_donnees.png`). CRUD complet sur les cours et examens (créer, lire, modifier,
supprimer), et sur les créneaux et rendez-vous côté psychiatre. Contraintes en base : pas deux créneaux à la même heure,
pas deux rendez-vous actifs sur un créneau, heure de fin après l'heure de début.

## Sécurité et données de santé

**Comment protégez-vous les données sensibles ?**
Mots de passe hachés (PBKDF2), messages du chat et notes du psychiatre **chiffrés** dans la base (Fernet : AES-128 + HMAC),
accès par rôle, aucune donnée d'un autre utilisateur accessible (404), secrets dans `.env`, HTTPS en ligne. On peut le
prouver : dans `db.sqlite3`, un message est une suite illisible `gAAAAA…`.

**Où est la clé de chiffrement ? Que se passe-t-il si on la perd ?**
Dans `.env`, jamais dans le code ni sur GitHub. Si elle est perdue, les messages et notes deviennent illisibles :
c'est le prix de la sécurité. En production, on la conserverait dans un coffre de secrets avec une sauvegarde.

**Comment validez-vous les entrées ?**
Côté serveur, dans les formulaires Django (`forms.py`), même si le navigateur est contourné. Exemples : créneau réellement
disponible, cours sans chevauchement, examen pas dans le passé, message de 1 000 caractères maximum. 84 tests le vérifient.

**Et les attaques classiques (injection SQL, XSS, CSRF) ?**
Injection SQL : l'ORM utilise des requêtes paramétrées. XSS : les templates échappent tout (testé avec `<script>`).
CSRF : jeton dans chaque formulaire et chaque requête HTMX. Force brute : blocage 15 min après 5 échecs.

**Comment être sûrs qu'aucune page n'est oubliée ?**
Un test parcourt automatiquement **toutes les routes** et vérifie qu'aucune page privée n'est accessible sans connexion
ou avec le mauvais rôle. On l'a vérifié en retirant volontairement une protection : le test a échoué.

**Respectez-vous la protection des données (RGPD / loi tunisienne) ?**
Principes appliqués : minimisation (aucun motif de RDV), consentement daté à l'inscription, droit à l'effacement,
page Confidentialité, données de démo fictives. Pour un déploiement réel, il faudrait une déclaration auprès de l'INPDP
(loi organique n° 2004-63 — *à vérifier*) et un hébergement adapté aux données de santé.

## Chatbot, IA et éthique

**Le chatbot peut-il remplacer le psychiatre ?**
Non, et c'est affiché en permanence. Galet ne pose aucun diagnostic, ne cite aucun médicament, et oriente vers le
psychiatre (bouton « Prendre rendez-vous » toujours visible, mis en avant quand l'IA le juge utile).

**Que se passe-t-il si un étudiant exprime des idées suicidaires ?**
Une détection **par règles** (français, anglais, derja, arabe) s'exécute **avant** l'IA. Si elle se déclenche, un message
fixe affiche 5 numéros d'urgence vérifiés, cliquables, et le bouton de rendez-vous. L'IA n'est jamais appelée : la réponse
est prévisible et testée. On préfère un faux positif à une détresse manquée.

**Et si la détection rate une formulation ?**
C'est une limite réelle : une liste de mots-clés ne couvre pas tout. Deux filets : la consigne de l'IA lui demande
d'orienter vers le 190 et le psychiatre en cas de danger, et la liste est enrichissable (`chatbot/crise.py`).
Une amélioration serait une classification par un modèle spécialisé, en plus des règles.

**Quelles données envoyez-vous à l'IA ? Est-ce éthique ?**
La date, le planning et les 10 derniers messages. **Jamais le nom ni l'e-mail** (test automatique). L'interface rappelle
de ne pas écrire d'informations personnelles. Limite : les paliers gratuits des fournisseurs peuvent utiliser les données ;
pour un usage réel, il faudrait un contrat adapté ou un modèle hébergé localement.

**Que se passe-t-il sans Internet ?**
Groq, puis Gemini, puis le moteur à règles hors ligne : la bascule est automatique et invisible. Le moteur à règles utilise
aussi le vrai planning.

**Pourquoi deux fournisseurs d'IA ?**
Résilience : pendant nos tests, certains modèles Gemini ont renvoyé des erreurs de surcharge (503). Les deux utilisent
le format de l'API OpenAI, donc un seul code ; le fournisseur se change dans `.env`.

## Gestion de projet

**Comment avez-vous travaillé avec Git ?**
Un commit par étape fonctionnelle (spécification, comptes, rendez-vous, planning, chatbot, IA, sécurité, finitions),
messages explicites, dépôt GitHub privé. `git log --oneline` le montre.

**Comment vous êtes-vous répartis le travail ?**
*À compléter avec votre répartition réelle (voir la diapositive « Bilan »).*

**Quelles difficultés avez-vous rencontrées ?**
Le délai (2 jours) ; la configuration des API d'IA (un pare-feu bloquait une requête sans en-tête, des modèles surchargés) ;
des bugs trouvés grâce aux tests : dates affichées en anglais selon la langue du navigateur, créneaux libres déjà passés
proposés pour aujourd'hui, prénom qui partait vers l'IA dans l'historique — tous corrigés.

**Que feriez-vous avec plus de temps ?**
Traductions anglais et arabe (le code est prêt), mise en ligne, import de l'emploi du temps par photo (IA de vision),
rappels par e-mail, PostgreSQL, tableau de bord anonymisé pour l'institut, audit d'accessibilité complet.
