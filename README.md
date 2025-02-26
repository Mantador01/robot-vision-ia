Projet Innovant 
===
*2024-2025*

je vous laisse faire l'appel, faite un commit en mettant votre nom au README:

> Alexandre Cottier, Anthony Venet, Émilie Vernay, Pierre Manoel, Théo Labrosse


# Objectif du projet

Le projet innovant, effectuer à Lyon 1 en équipe de 5 dans le contexte de l'UE "Projet Innovant" organiser par Erwan Guillou, consiste à construire 2 robots fait en légos et de les controller de manière automatiser en analysant un flux vidéo, puis en communiquant les ordres aux robots.

Ce projet demande donc de coordonnées plusieurs systèmes:
- la mécanique du robot
- les clients des robots
- le système d'analyse d'image 
- le traitement de décisions
- le transfert de données entre robots et ordinateur
- un client web permettant de visualiser les flux vidéos et de debugger l'analyse et le traitement 
- une api web permettant de communiquer avec les robots et de les debugger
- un réseaux wifi dans lequel les appareils peuvent communiquer

![plan de coordination des systèmes](.images/plan.jpg "Plan de coordination des systèmes")

# Travail à effectuer

## semaine du 03:

- on a vraiment besoin des flux vidéos pour commencer une vrais analyse et le traitement
- premiers client robots
- test et installation d'une pince pour Hunter
- au moins 1 test fonctionnel de Thief, sinon il vas falloir changer d'idée
- tester la chaine complète d'échange:
  - système de traitement envois à l'api de controle, puis le robot fetch sont prochain ordre
- commecner le serveur web de debbug de la raspberry
  - page des flux vidéo post analyse
  - page des logs (errors + infos)

(rappel que oui, les robots fetch leurs ordres, c'est le plus optimisés)

# Organisation des dossiers

Ce repository git contient des sous dossiers, comme controllerAPI, qui sont leurs propre application distinctes. Mais toute fonctionne de manière coordonnées.

Chaqu'une devrait posséder un README.md, en expliquant l'installation et un résumé simple de l'application.

Merci d'inclure tout ce qui doit l'être dans le gitignore