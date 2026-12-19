"""Build a document-ordered inverted index for a collection, with random docid order.

Documents are shuffled once with a fixed seed, so that the prefix {0,...,d-1} of the
docid space is a uniformly random subset of size d and subsets are nested.  This
mirrors the subsampling design of Gallagher, Mackenzie & Moffat (SIGIR-AP 2025).

Output (data/processed/<name>/):
  index.bin   : header + CSR postings, read by src/engine.c
  vocab.txt   : one term per line (term id = line number)
  meta.json   : statistics
Binary layout (little endian):
  int64 N, int64 V, int64 P ; int32 doclen[N] ; int64 offs[V+1] ;
  int32 docid[P] ; int32 tf[P]
"""
import csv, json, os, re, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
csv.field_size_limit(10 ** 8)
TOK = re.compile(r"[a-z0-9]+")
# A fixed, small English stopword list (the 127-word NLTK-style list, written out here
# so that no download is needed).
STOP = set("""i me my myself we our ours ourselves you your yours yourself yourselves he him his
himself she her hers herself it its itself they them their theirs themselves what which who
whom this that these those am is are was were be been being have has had having do does did
doing a an the and but if or because as until while of at by for with about against between
into through during before after above below to from up down in out on off over under again
further then once here there when where why how all any both each few more most other some
such no nor not only own same so than too very s t can will just don should now quot amp
39 lt gt""".split())


def read_docs(name):
    raw = os.path.join(ROOT, "data", "raw")
    if name == "agnews":
        files = [os.path.join(raw, "agnews_train.csv"), os.path.join(raw, "agnews_test.csv")]
    elif name == "dbpedia":
        files = [os.path.join(raw, "dbpedia_csv", "train.csv"), os.path.join(raw, "dbpedia_csv", "test.csv")]
    else:
        raise ValueError(name)
    for fn in files:
        with open(fn, encoding="utf-8", errors="replace", newline="") as f:
            for row in csv.reader(f):
                yield " ".join(row[1:])


def main(name, seed=20261217, order_mode="random"):
    tag = name if order_mode == "random" else f"{name}_{order_mode}"
    out = os.path.join(ROOT, "data", "processed", tag)
    os.makedirs(out, exist_ok=True)
    docs = []
    vocab = {}
    for text in read_docs(name):
        toks = [t for t in TOK.findall(text.lower().replace("\\n", " ")) if t not in STOP]
        ids = [vocab.setdefault(t, len(vocab)) for t in toks]
        docs.append(np.asarray(ids, dtype=np.int32))
    N, V = len(docs), len(vocab)
    rng = np.random.default_rng(seed)
    if order_mode == "random":            # document placed at new docid i is docs[order[i]]
        order = rng.permutation(N)
    elif order_mode == "orig":            # file order (DBpedia/AG News files are grouped by class)
        order = np.arange(N)
    elif order_mode == "length":          # longest documents first (a deliberately adversarial order)
        order = np.argsort(-np.array([len(x) for x in docs]), kind="stable")
    else:
        raise ValueError(order_mode)
    doclen = np.array([len(docs[j]) for j in order], dtype=np.int32)
    # term-document pairs with tf
    tids, dids, tfs = [], [], []
    for newid, j in enumerate(order):
        u, c = np.unique(docs[j], return_counts=True)
        tids.append(u); dids.append(np.full(len(u), newid, np.int32)); tfs.append(c.astype(np.int32))
    tids = np.concatenate(tids); dids = np.concatenate(dids); tfs = np.concatenate(tfs)
    o = np.lexsort((dids, tids))           # by term, then docid
    tids, dids, tfs = tids[o], dids[o], tfs[o]
    df = np.bincount(tids, minlength=V).astype(np.int64)
    offs = np.zeros(V + 1, np.int64); offs[1:] = np.cumsum(df)
    with open(os.path.join(out, "index.bin"), "wb") as f:
        np.array([N, V, len(dids)], np.int64).tofile(f)
        doclen.tofile(f); offs.tofile(f); dids.astype(np.int32).tofile(f); tfs.astype(np.int32).tofile(f)
    inv = {i: t for t, i in vocab.items()}
    with open(os.path.join(out, "vocab.txt"), "w") as f:
        for i in range(V):
            f.write(inv[i] + "\n")
    np.save(os.path.join(out, "df.npy"), df)
    # keep, for each of the first 20000 new docids, its distinct term ids (query sources)
    first = {}
    for newid in range(min(20000, N)):
        first[newid] = np.unique(docs[order[newid]]).tolist()
    with open(os.path.join(out, "query_sources.json"), "w") as f:
        json.dump(first, f)
    meta = {"name": tag, "order": order_mode, "N": int(N), "V": int(V), "postings": int(len(dids)),
            "avg_doclen": float(doclen.mean()), "seed": seed}
    json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
    print(json.dumps(meta))


if __name__ == "__main__":
    main(sys.argv[1], order_mode=sys.argv[2] if len(sys.argv) > 2 else "random")
