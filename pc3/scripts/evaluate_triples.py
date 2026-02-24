#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import json
import os
import re
import unicodedata
from typing import Dict, List, Tuple, Any, Iterable

Triple = Tuple[str, str, str]



# normalizare


STOPWORDS_EN = {
    "the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "with", "by", "from", "at", "as"
}
STOPWORDS_RO = {
    "un", "o", "una", "unei", "unui", "niste", "niște",
    "cel", "cea", "cei", "cele",
    "al", "a", "ai", "ale",
    "din", "de", "la", "cu", "si", "și", "sau", "pe", "pentru", "in", "în"
}

_PUNCT_RE = re.compile(r"[^\w\s-]", re.UNICODE)
_WS_RE = re.compile(r"\s+")


def strip_diacritics(s: str) -> str:
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def normalize_text(s: Any) -> str:
    if s is None:
        return ""
    s = str(s).strip().lower()
    s = s.replace("’", "'").replace("“", '"').replace("”", '"')
    s = strip_diacritics(s)
    s = _PUNCT_RE.sub(" ", s)
    s = _WS_RE.sub(" ", s).strip()
    return s


def tokenize(s: str) -> List[str]:
    s = normalize_text(s)
    toks = [t for t in s.split(" ") if t]
    toks = [t for t in toks if t not in STOPWORDS_EN and t not in STOPWORDS_RO]
    return toks


def token_jaccard(a: str, b: str) -> float:
    ta, tb = set(tokenize(a)), set(tokenize(b))
    if not ta and not tb:
        return 1.0
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def normalize_rel(rel: Any) -> str:
    return normalize_text(rel).replace(" ", "_")



# parsing input


DOC_ID_KEYS = ["doc_id", "id", "docid", "doc", "document_id", "uid"]
TRIPLES_KEYS = ["triples", "triplets", "relations", "edges", "pred", "pred_triples", "extractions"]

S_KEYS = ["s", "subj", "subject", "head"]
R_KEYS = ["r", "rel", "relation", "predicate"]
O_KEYS = ["o", "obj", "object", "tail"]


def _first_key(d: dict, keys: List[str]) -> str:
    for k in keys:
        if k in d:
            return k
    return ""


def _parse_triple_item(item: Any) -> List[Triple]:
    if item is None:
        return []
    if isinstance(item, (list, tuple)) and len(item) >= 3:
        return [(str(item[0]), str(item[1]), str(item[2]))]
    if isinstance(item, dict):
        ks = _first_key(item, S_KEYS)
        kr = _first_key(item, R_KEYS)
        ko = _first_key(item, O_KEYS)
        if ks and kr and ko:
            return [(str(item[ks]), str(item[kr]), str(item[ko]))]
    return []


def _parse_triples_field(val: Any) -> List[Triple]:
    if val is None:
        return []
    triples: List[Triple] = []
    if isinstance(val, list):
        for it in val:
            triples.extend(_parse_triple_item(it))
    elif isinstance(val, dict):
        return []
    else:
        return []
    return triples


def load_docs(path: str) -> Dict[str, List[Triple]]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Nu găsesc fișierul: {path}")

    ext = os.path.splitext(path)[1].lower()
    if ext == ".tsv":
        return _load_tsv(path)
    if ext == ".jsonl":
        return _load_jsonl(path)
    if ext == ".json":
        return _load_json(path)

    try:
        return _load_jsonl(path)
    except Exception:
        return _load_json(path)


def _load_tsv(path: str) -> Dict[str, List[Triple]]:
    docs: Dict[str, List[Triple]] = {}
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) < 4:
                parts = line.split(",")
            if len(parts) < 4:
                raise ValueError(f"TSV invalid la linia {line_no}: aștept 4 coloane (doc_id, s, r, o)")
            doc_id, s, r, o = parts[0], parts[1], parts[2], parts[3]
            docs.setdefault(doc_id, []).append((s, r, o))
    return docs


def _load_jsonl(path: str) -> Dict[str, List[Triple]]:
    docs: Dict[str, List[Triple]] = {}
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict):
                raise ValueError(f"JSONL: linia {line_no} nu e obiect JSON.")
            kid = _first_key(obj, DOC_ID_KEYS)
            ktr = _first_key(obj, TRIPLES_KEYS)
            if not kid or not ktr:
                raise ValueError(
                    f"JSONL: linia {line_no} nu are doc_id și triples. Chei găsite: {list(obj.keys())[:20]}"
                )
            doc_id = str(obj[kid])
            triples = _parse_triples_field(obj[ktr])
            docs[doc_id] = triples
    return docs


def _load_json(path: str) -> Dict[str, List[Triple]]:
    with open(path, "r", encoding="utf-8") as f:
        obj = json.load(f)

    docs: Dict[str, List[Triple]] = {}

    if isinstance(obj, dict):
        if any(k in obj for k in DOC_ID_KEYS) and any(k in obj for k in TRIPLES_KEYS):
            kid = _first_key(obj, DOC_ID_KEYS)
            ktr = _first_key(obj, TRIPLES_KEYS)
            docs[str(obj[kid])] = _parse_triples_field(obj[ktr])
            return docs

        ok = True
        for k, v in obj.items():
            if not isinstance(k, str):
                ok = False
                break
            if not isinstance(v, list):
                ok = False
                break
        if ok:
            for doc_id, triples_field in obj.items():
                docs[doc_id] = _parse_triples_field(triples_field)
            return docs

        for k in ["docs", "documents", "data", "items"]:
            if k in obj and isinstance(obj[k], list):
                obj = obj[k]
                break

    if isinstance(obj, list):
        for i, item in enumerate(obj):
            if not isinstance(item, dict):
                continue
            kid = _first_key(item, DOC_ID_KEYS)
            ktr = _first_key(item, TRIPLES_KEYS)
            if not kid or not ktr:
                doc_id = str(item.get("doc_id", item.get("id", i)))
                triples = _parse_triples_field(item.get("triples", item.get("triplets")))
            else:
                doc_id = str(item[kid])
                triples = _parse_triples_field(item[ktr])
            docs[doc_id] = triples
        if docs:
            return docs

    raise ValueError(f"JSON: format necunoscut în {path}")



# matching & metrics


def prf(tp: int, fp: int, fn: int) -> Tuple[float, float, float]:
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * p * r) / (p + r) if (p + r) else 0.0
    return p, r, f1


def strict_sets(triples: List[Triple]) -> set:
    return set((str(s), str(r), str(o)) for s, r, o in triples)


def normalized_set(triples: List[Triple]) -> set:
    return set((normalize_text(s), normalize_rel(r), normalize_text(o)) for s, r, o in triples)


def relation_set(triples: List[Triple], normalized: bool = True) -> set:
    if normalized:
        return set(normalize_rel(r) for _, r, _ in triples)
    return set(str(r) for _, r, _ in triples)


def match_triples_normalized_strict(pred: List[Triple], gold: List[Triple]) -> Tuple[int, int, int]:
    P = normalized_set(pred)
    G = normalized_set(gold)
    tp = len(P & G)
    fp = len(P - G)
    fn = len(G - P)
    return tp, fp, fn


def match_triples_relaxed(pred: List[Triple], gold: List[Triple], ent_threshold: float = 0.80) -> Tuple[int, int, int]:
    P = [(normalize_text(s), normalize_rel(r), normalize_text(o)) for s, r, o in pred]
    G = [(normalize_text(s), normalize_rel(r), normalize_text(o)) for s, r, o in gold]

    used_g = [False] * len(G)
    tp = 0

    for ps, pr, po in P:
        best_i = -1
        best_score = 0.0
        for i, (gs, gr, go) in enumerate(G):
            if used_g[i]:
                continue
            if pr != gr:
                continue
            s_sim = token_jaccard(ps, gs)
            o_sim = token_jaccard(po, go)

            score = (s_sim + o_sim) / 2.0
            if score > best_score:
                best_score = score
                best_i = i

        if best_i >= 0:
            gs, gr, go = G[best_i]
            if token_jaccard(ps, gs) >= ent_threshold and token_jaccard(po, go) >= ent_threshold:
                used_g[best_i] = True
                tp += 1

    fp = len(P) - tp
    fn = len(G) - tp
    return tp, fp, fn


def topk(triples: List[Triple], k: int) -> List[Triple]:
    if k <= 0:
        return triples
    return triples[:k]


def mean(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    u = a | b
    return (len(a & b) / len(u)) if u else 0.0



# main


def evaluate_gold(
    gold_docs: Dict[str, List[Triple]],
    pred_docs: Dict[str, List[Triple]],
    pilot_n: int = 20,
    relaxed_threshold: float = 0.80,
    cap_k: int = 0,
    seed_sort: bool = True,
) -> None:
    common = sorted(set(gold_docs.keys()) & set(pred_docs.keys()))
    if seed_sort:
        pass

    if not common:
        print("Nu există doc-uri comune între GOLD și pred.")
        return

    pilot = common[:pilot_n] if pilot_n > 0 else common


    tp_s = fp_s = fn_s = 0
    tp_n = fp_n = fn_n = 0
    tp_r = fp_r = fn_r = 0

    for doc_id in pilot:
        gold = gold_docs[doc_id]
        pred = pred_docs[doc_id]
        if cap_k > 0:
            pred = topk(pred, cap_k)

        P0 = strict_sets(pred)
        G0 = strict_sets(gold)
        tp = len(P0 & G0)
        fp = len(P0 - G0)
        fn = len(G0 - P0)
        tp_s += tp
        fp_s += fp
        fn_s += fn

        tp, fp, fn = match_triples_normalized_strict(pred, gold)
        tp_n += tp
        fp_n += fp
        fn_n += fn

        tp, fp, fn = match_triples_relaxed(pred, gold, ent_threshold=relaxed_threshold)
        tp_r += tp
        fp_r += fp
        fn_r += fn

    print(f"\n=== F1 pe GOLD (pilot {len(pilot)}) ===")
    if cap_k > 0:
        print(f"(Notă: evaluare cu cap @K={cap_k} predicții/doc)")

    p, r, f1 = prf(tp_s, fp_s, fn_s)
    print(f"STRICT          P={p:.3f} R={r:.3f} F1={f1:.3f}  (TP,FP,FN)=({tp_s}, {fp_s}, {fn_s})")

    p, r, f1 = prf(tp_n, fp_n, fn_n)
    print(f"NORMALIZED      P={p:.3f} R={r:.3f} F1={f1:.3f}  (TP,FP,FN)=({tp_n}, {fp_n}, {fn_n})")

    p, r, f1 = prf(tp_r, fp_r, fn_r)
    print(f"RELAXED@{relaxed_threshold:.2f}   P={p:.3f} R={r:.3f} F1={f1:.3f}  (TP,FP,FN)=({tp_r}, {fp_r}, {fn_r})")


def agreement_large(pred1_docs: Dict[str, List[Triple]], pred2_docs: Dict[str, List[Triple]], limit: int = 0) -> None:
    common = sorted(set(pred1_docs.keys()) & set(pred2_docs.keys()))
    if not common:
        print("\n=== AGREEMENT pe set mare ===")
        print("Nu există doc-uri comune între pred1 și pred2.")
        return

    if limit > 0:
        common = common[:limit]

    jac_triples = []
    jac_rels = []
    n1 = []
    n2 = []

    for doc_id in common:
        t1 = pred1_docs[doc_id]
        t2 = pred2_docs[doc_id]

        A = normalized_set(t1)
        B = normalized_set(t2)
        jac_triples.append(jaccard(A, B))

        R1 = relation_set(t1, normalized=True)
        R2 = relation_set(t2, normalized=True)
        jac_rels.append(jaccard(R1, R2))

        n1.append(len(t1))
        n2.append(len(t2))

    print("\n=== AGREEMENT pe set mare ===")
    print(f"Docs comparate: {len(common)}")
    print(f"Mean Jaccard (triples):   {mean(jac_triples):.3f}")
    print(f"Mean Jaccard (relations): {mean(jac_rels):.3f}")
    print(f"Avg #triples pred1/doc:   {mean([float(x) for x in n1]):.2f}")
    print(f"Avg #triples pred2/doc:   {mean([float(x) for x in n2]):.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", type=str, default="", help="Fișier GOLD (jsonl/json/tsv). Opțional.")
    ap.add_argument("--pred1", type=str, required=True, help="Fișier pred1 (jsonl/json/tsv).")
    ap.add_argument("--pred2", type=str, default="", help="Fișier pred2 (jsonl/json/tsv). Opțional.")
    ap.add_argument("--pilot_n", type=int, default=20, help="Câte doc-uri din GOLD să evaluezi (pilot). 0=toate.")
    ap.add_argument("--relaxed_threshold", type=float, default=0.80, help="Prag token-Jaccard pentru RELAXED.")
    ap.add_argument("--cap_k", type=int, default=0, help="Cap @K predicții/doc (0=off).")
    ap.add_argument("--agreement_limit", type=int, default=0, help="Limitează docs pentru agreement (0=toate).")
    args = ap.parse_args()

    pred1_docs = load_docs(args.pred1)
    pred2_docs = load_docs(args.pred2) if args.pred2 else {}

    if args.gold:
        gold_docs = load_docs(args.gold)
        evaluate_gold(
            gold_docs=gold_docs,
            pred_docs=pred1_docs,
            pilot_n=args.pilot_n,
            relaxed_threshold=args.relaxed_threshold,
            cap_k=args.cap_k,
        )
        if pred2_docs:
            evaluate_gold(
                gold_docs=gold_docs,
                pred_docs=pred2_docs,
                pilot_n=args.pilot_n,
                relaxed_threshold=args.relaxed_threshold,
                cap_k=args.cap_k,
            )

    if pred2_docs:
        agreement_large(pred1_docs, pred2_docs, limit=args.agreement_limit)


if __name__ == "__main__":
    main()