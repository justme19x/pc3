# Annotation Guidelines (Triple Extraction - SRO)

## Scop
Acest ghid definește regulile de etichetare pentru extragerea de triplete:
- subject (subiect)
- relation (relație)
- object (obiect)

Etichetarea va fi folosită pentru:
- exemple few-shot (25 texte)
- set de test (gold set) pentru evaluare

## Formatul unui triplet
Un triplet are forma:

(subject, relation, object)

Exemplu:
("Starbucks", "located_in", "Chicago")

## Schema de relații (important)
Relațiile permise trebuie să fie doar cele definite în:
- `schemas/relation_schema.json`

Nu inventa relații noi în timpul etichetării.

## Reguli generale (obligatorii)

1. **Extrage doar fapte explicite din text.**
   - Nu infera relații care nu sunt clar exprimate.

2. **Nu inventa subiecte/obiecte/relații.**
   - Tot ce apare în triplet trebuie să fie susținut de text.

3. **Păstrează subiectul și obiectul cât mai aproape de forma din text.**
   - Copiază exact textul relevant (fără parafrazare, dacă se poate).

4. **Folosește doar relații din schema de relații.**
   - Dacă textul exprimă ceva ce nu există în schema ta, nu forța.
   - Poți lăsa `triples: []` dacă nu există relații potrivite.

5. **Dacă nu există niciun triplet valid, pune listă goală.**
   - `triples: []`

6. **Nu dubla același triplet în același text.**
   - Dacă apare de mai multe ori aceeași informație, păstrezi o singură dată.

7. **Păstrează direcția corectă a relației.**
   - Exemplu:
     - corect: ("Starbucks", "located_in", "Chicago")
     - greșit: ("Chicago", "located_in", "Starbucks")

8. **Evită span-uri prea largi.**
   - Bun: "Chicago"
   - Mai puțin bun: "in Chicago"

9. **Pronume / referințe vagi**
   - Dacă textul folosește doar pronume (ex. "it", "they") și referentul nu e clar în aceeași propoziție, evită tripletul.
   - Preferă entități numite explicite.

10. **Coordonări (and / commas)**
   - Dacă un subiect are două obiecte, creezi două triplete.
   - Exemplu:
     - "The restaurant serves sushi and ramen."
     - ("The restaurant", "serves", "sushi")
     - ("The restaurant", "serves", "ramen")

---

## Reguli de consistență (foarte importante)

### 1) Subject și object trebuie să fie fragmente din text
Nu normaliza în această fază (ex. nu schimba "NYC" în "New York City").

### 2) Relația trebuie să fie canonicală
Relația trebuie scrisă exact cum apare în schema ta:
- `located_in`
- `serves`
- `has_feature`
etc.

Nu folosi variante ca:
- `is_located_in`
- `located at`
- `serving`

### 3) Recenzii/opinii (dacă lucrezi pe Yelp)
Dacă schema ta include relații de opinie (ex. `rated_as`, `has_feature`), extrage-le doar dacă sunt clare.
Dacă nu, nu forța triplete din text pur subiectiv.

---

## Când NU etichetezi triplete

Nu eticheta triplete dacă:
- textul este prea vag
- nu există relație clară din schema ta
- textul este doar opinie generală fără structură utilă pentru schema ta

Exemplu:
"The food was amazing."
- Dacă schema ta nu are o relație de tip `rated_as`, atunci:
  - `triples: []`

---

## Formatul de etichetare (JSONL)

Fiecare linie din fișierul `.jsonl` trebuie să fie un obiect JSON valid cu structura:

```json
{"id": 1, "text": "Starbucks is in Chicago.", "triples": [{"subject": "Starbucks", "relation": "located_in", "object": "Chicago"}]}