# Unit 04bis - codes de statut HTTP - version SIMPLE

Comprendre l'exercice 1 en le **jouant** : une mini-API de 3 routes produit réellement les codes 200, 201, 422, 401,
409, 403 et 405 ; une fonction `gateway()` de 8 lignes explique d'où viennent 429, 502 et 504.

```bash
bash scripts/run_in_docker.sh      # affiche le tableau des 10 situations puis lance les 11 tests (Docker seulement)
```

À retenir : le premier chiffre dit **qui doit agir** (4xx = le client, 5xx = le serveur) ; 401 = « qui es-tu ? »,
403 = « je te connais, mais non » ; 400 = « illisible », 422 = « lu, mais les valeurs sont fausses » ;
502/504 sont renvoyés par la passerelle : on cherche le problème dans le service **derrière** elle.

La version complète (réponses écrites des trois exercices, scripts curl/requests, serveur local) est dans `../enonce/`.
